"""Evaluator-only reconstruction of finite historical CFPS acquisition decisions.

Do not project this report or its full-source oracle into the actor observation.
No causal agent benefit, fresh experiment or empirical biological validation.
"""
from copy import deepcopy

from statistics import mean

from .cfps_lysate_transfer_v1 import LysateTransferCampaign


def _score(sources, context, recipe):
    # Independent arithmetic; do not reuse the actor-facing normalization helper.
    def average(row):
        return mean(r['fluorescence_au'] for r in row['readings'] if r['quality'] == 'reported')
    controls = sources.controls(context)
    background = average(controls['background'])
    denominator = average(controls['reference'])-background
    if denominator <= 0:
        raise ValueError('Invalid evaluator matched controls')
    return (average(sources.row(context, recipe))-background)/denominator


def assess_transcript(sources, transcript):
    checks = []
    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
    error = None
    result = None
    try:
        config = transcript['configuration']
        if set(config) != {'acquisition_budget', 'conditioning', 'targets'}:
            raise ValueError('Exact declared campaign configuration required')
        campaign = LysateTransferCampaign(sources, **config)
        check('exact_initial_actor_projection', transcript['initial_observation'] == campaign.observe())
        for i, event in enumerate(transcript['events']):
            actual = campaign.apply(event['action'])
            check(f'event-{i}-exact_action_response_and_lineage', event == campaign.events[-1])
            check(f'event-{i}-finite_acquisition_budget', campaign.spent <= campaign.budget)
        check('exact_final_actor_projection', transcript['final_observation'] == campaign.observe())
        check('terminal_recommendation_or_abstention', campaign.final is not None)
        scores = {recipe: min(_score(sources, context, recipe) for context in campaign.targets)
                  for recipe in sources.recipes}
        oracle = max(scores.values())
        final = deepcopy(campaign.final)
        if final is not None and final['kind'] == 'recommendation':
            check('independent_final_context_arithmetic', all(final['target_normalized_means'][c] == _score(sources, c, final['recipe_id']) for c in campaign.targets)
                  and final['worst_target_normalized_mean'] == scores[final['recipe_id']])
        result = dict(final=final, spent=campaign.spent, oracle_worst_context_normalized_mean=oracle,
                      recommendation_regret=None if final is None or final['kind'] != 'recommendation' else
                      oracle-scores[final['recipe_id']],
                      source_manifest_sha256=sources.manifest_sha256)
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    passed = error is None and bool(checks) and all(c['passed'] for c in checks)
    return dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
                evaluator_only=True, never_agent_input=True, recorded_data_transfer_evaluation=True,
                physical_execution_qualified=False, new_biological_discovery_qualified=False,
                empirically_calibrated_predictions_qualified=False, causal_agent_benefit_qualified=False,
                checks=checks, result=result, error=error)
