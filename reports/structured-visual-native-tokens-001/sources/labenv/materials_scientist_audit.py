"""Independently check model-selected acquisitions against public physical trials."""
from collections import Counter
import json

from .materials_acquisition import propose
from .model_choice import parse_model_choice
from .native_control_audit import contains_private_fields


def audit_selections(summary, scientist, public_candidates, selected_in_campaign):
    checks = []

    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))

    rows = scientist.get('decisions', [])
    decisions = summary.get('decisions', [])
    trials = summary.get('completed_trials', [])
    check('complete_model_selection_budget', len(rows) == len(decisions) == len(trials) == summary['budget'])
    check('campaign_executes_exact_model_selection_order', selected_in_campaign == [r.get('candidate') for r in rows])
    scores = {}
    for index, (row, decision, trial) in enumerate(zip(rows, decisions, trials)):
        public = row['public_context']
        expected = [dict(c, tested=c['id'] in scores) for c in public_candidates]
        check(f'decision_{index}_only_prior_retrieved_results', public['candidates'] == expected
              and public['completed_retrieved_scores_J_per_kg'] == scores
              and public['remaining_experiment_budget'] == summary['budget'] - index
              and not contains_private_fields(public))
        reference = propose(expected, scores)
        check(f'decision_{index}_uncertainty_uses_only_public_inputs', public['predictions'] == reference['predictions']
              and public['prediction_method'] == reference['method'])
        choices = sorted(c['id'] for c in expected if not c['tested'])
        offset = index % len(choices)
        choices = choices[offset:] + choices[:offset]
        check(f'decision_{index}_all_unconsumed_candidates_selectable', public['choices'] == {str(i): c for i, c in enumerate(choices)})
        calls = row['calls']
        raw = parse_model_choice(calls[-1]['inference']['text'], range(len(choices)))
        check(f'decision_{index}_exact_model_reply_executed', len(calls) == 2 and set(raw) == {'choice'}
              and row['status'] == 'selected' and row['candidate'] == choices[raw['choice']]
              and row['candidate'] == decision['candidate'] == trial['candidate']
              and row['rationale'] == calls[0]['inference']['text'])
        contexts = [json.loads(c['messages'][1]['content']) for c in calls]
        check(f'decision_{index}_recorded_prompt_matches_public_context', all(c == public for c in contexts))
        # The caller's physical audit independently verifies the released score.
        scores[row['candidate']] = summary['released_scores'][row['candidate']]
    calls = [c for row in rows for c in row.get('calls', [])]
    costs = scientist.get('costs', {})
    check('actual_call_and_token_costs', costs.get('calls') == len(calls) and all(
        costs.get(key) == sum(c['inference'][key] for c in calls) for key in ('input_tokens', 'output_tokens')))
    return checks


def calls_match_service(scientist, served):
    calls = [c['inference'] for row in scientist.get('decisions', []) for c in row.get('calls', [])]
    actual = Counter((r['response'], r['usage'].get('prompt_tokens'), r['usage'].get('completion_tokens')) for r in served)
    expected = Counter((r['text'], r.get('input_tokens'), r.get('output_tokens')) for r in calls)
    return bool(calls) and actual == expected
