"""Audit initial planning, the agent's rehearsal decision and physical execution.

Successful integration and scientific success are separate. No particular
rehearsal decision or scientific command sequence is required by this auditor.
"""
from collections import Counter
from datetime import datetime
import hashlib
import json
from pathlib import Path

from .native_control_audit import contains_private_fields, source_snapshots_intact
from .native_experiment_audit import audit as audit_physics
from .native_scientific_plan import compile_plan


def check_planner_reply(planning):
    """Every declared review is model-authored; only container wrapping is allowed."""
    calls = planning['calls']
    decision = planning['decision']
    for call in calls:
        raw = json.loads(call['inference']['text'])
        if set(raw) != {'rationale', 'request_rehearsal', 'plan'}:
            return False
        if type(raw['request_rehearsal']) is not bool:
            return False
        plan = raw['plan']
        if isinstance(plan, list):
            plan = dict(schema_version='native-scientific-plan-1', commands=plan)
        compile_plan(plan)
    raw['plan'] = plan
    return raw == decision and len(calls) == planning.get('review_rounds', 0) + 1


def audit_campaign(folder):
    folder = Path(folder)
    consumed = set()
    checks = []

    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))

    def read(path, *, lines=False):
        consumed.add(str(path))
        raw = (folder / path).read_text()
        return [json.loads(v) for v in raw.splitlines() if v.strip()] if lines else json.loads(raw)

    def snapshots(path, hashes):
        consumed.update(str(Path(path) / name) for name in hashes)
        return source_snapshots_intact(folder / path, hashes)

    result = {}
    try:
        campaign = read('campaign.json')
        final = read('final-execution/qualification.json')
        result = audit_physics(final)
        checks.extend(result['checks'])
        phases = {p['name']: p for p in campaign['phases']}
        check('normal_owned_campaign_completion', campaign['status'] == 'completed'
              and len(phases) == len(campaign['phases'])
              and all(p.get('returncode') == 0 and not p.get('interrupted') for p in phases.values()))
        check('coordinator_source_snapshot', snapshots('.', {'run_native_rehearsal.py': campaign['harness_sha256']}))
        check('final_physical_sources_intact', snapshots('final-execution', final['source_sha256']))
        frozen = read('frozen-final-cases.json')
        check('frozen_final_cases_actually_executed', frozen == final.get('physical_cases')
              and hashlib.sha256((folder / 'frozen-final-cases.json').read_bytes()).hexdigest() == campaign['final_cases_sha256'])

        def planning_phase(name, public=None):
            planning = read(f'{name}/planning.json')
            runtime = read(f'{name}-model/runtime.json')
            served = read(f'{name}-model/calls.jsonl', lines=True)
            messages = read(f'{name}/messages.json')
            check(name + '_exact_model_authorship', check_planner_reply(planning))
            check(name + '_sources_intact', snapshots(name, planning['source_sha256']))
            check(name + '_actual_owned_checkpoint_stopped',
                  runtime['status'] == 'stopped' and runtime['model'] == planning['model']
                  and runtime['revision'] == planning['model_revision']
                  and snapshots(name + '-model', {'source.py': runtime['source_sha256'],
                      'gpu_lease.py': runtime['gpu_lease_source_sha256'],
                      'choice_reasoning.py': runtime['reasoning_helper_sha256']}))
            actual = Counter((r['response'], r['usage'].get('prompt_tokens'), r['usage'].get('completion_tokens')) for r in served)
            received = Counter((r['inference']['text'], r['inference'].get('input_tokens'), r['inference'].get('output_tokens')) for r in planning['calls'])
            check(name + '_service_responses_and_costs_match', bool(served) and actual == received
                  and runtime['calls'] == len(served) and planning['calls'][0]['messages'] == messages)
            private = False
            rehearsals = []
            for call in planning['calls']:
                for message in call['messages']:
                    if message['role'] != 'user':
                        continue
                    try:
                        content = json.loads(message['content'])
                    except ValueError:
                        continue
                    private |= contains_private_fields(content)
                    if 'public_rehearsal_observations' in content:
                        rehearsals.append(content['public_rehearsal_observations'])
            check(name + '_public_context_only', not private and
                  (not rehearsals if public is None else bool(rehearsals) and all(r == public for r in rehearsals)))
            return planning['decision']

        supplied = campaign.get('proposal_origin') == 'supplied protocol; not model authored'
        if supplied:
            initial = read('initial-plan.json')
            request = True
            check('supplied_origin_explicit', 'initial-planning' not in phases)
        else:
            initial_decision = planning_phase('initial-planning')
            initial = initial_decision['plan']
            request = initial_decision['request_rehearsal']
            check('initial_proposal_model_authored', campaign.get('proposal_origin') == 'model authored'
                  and read('initial-planning/plan.json') == initial)
        check('rehearsal_spend_is_agent_decision_or_explicit_supply', campaign.get('rehearsal_requested') is request)
        chosen = initial
        if request:
            public = read('development-rehearsal/public-observations.json')
            development = read('development-rehearsal/qualification.json')
            check('independent_physical_rehearsal', phases['development-rehearsal']['owned_pid'] != phases['final-execution']['owned_pid']
                  and development.get('operations_completed') is True
                  and public.get('physics_steps') == development.get('steps'))
            check('development_sources_intact', snapshots('development-rehearsal', development['source_sha256']))
            revised = planning_phase('revised-planning', public)
            check('single_rehearsal_budget_respected', revised['request_rehearsal'] is False)
            chosen = revised['plan']
            check('saved_revised_plan_is_model_output', read('revised-planning/plan.json') == chosen)
        expected = (['initial-planning'] if not supplied else []) + (['development-rehearsal', 'revised-planning'] if request else []) + ['final-execution']
        check('only_declared_phases_in_order', [p['name'] for p in campaign['phases']] == expected)
        check('sequential_phase_timestamps', all(datetime.fromisoformat(a['finished_utc']) <= datetime.fromisoformat(b['started_utc'])
              for a, b in zip(campaign['phases'], campaign['phases'][1:])))
        check('final_executed_commands_are_model_choice', final['scientific_plan'] == chosen)
        shutdowns = campaign.get('owned_model_shutdowns', [])
        check('all_owned_model_processes_stopped', bool(shutdowns) and all(r.get('stopped') is True for r in shutdowns)
              and Counter(campaign.get('owned_model_pids', [])) == Counter(r['pid'] for r in shutdowns))
        integrity = all(c['passed'] for c in checks)
        success = integrity and result['scientific_invalid_worlds'] == 0 and result['scientific_unscored_worlds'] == 0
        result.update(status='passed' if success else 'invalid_science' if integrity else 'failed',
                      operation_integrity_passed=integrity, checks=checks,
                      initial_proposal_model_authored=not supplied, rehearsal_requested=request,
                      procedure_changed=initial != chosen, scope=__doc__)
        result['input_sha256'] = {name: hashlib.sha256((folder / name).read_bytes()).hexdigest() for name in sorted(consumed)}
    except (OSError, ValueError, KeyError, TypeError, IndexError) as exc:
        result.update(status='failed', operation_integrity_passed=False, error=repr(exc),
                      checks=checks + [dict(name='readable_complete_campaign_evidence', passed=False)], scope=__doc__)
    return result
