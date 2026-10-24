"""Extend independent native science checks with solver closure and real rewards.

RewardManager payouts are private training signals. Their qualification does not
assert a trained policy, safe general manipulation or empirically valid science.
The original contact, lineage, trace-energy and reset checks remain mandatory.
"""
import hashlib
import json
import math
from pathlib import Path

from .furnished_workflow_audit_v2 import audit as previous_audit
from labenv.native_spatial_profile_v1 import load_qualified_profile, require_qualified_jobs
from labenv.native_reward_contract_v1 import WEIGHTS, terminal_assessment
from labenv.native_control_prerequisites_v1 import verify_control_prerequisites


def reward_stream_checks(record, network, stream):
    """Recompute every payout/cost from event prefixes and explicit native resets.

    Uses a separate arithmetic ledger, not the online RewardLedger or its paid
    flags. The terminal oracle is the declared private utility contract; physical
    and scientific acceptance are additionally checked by the independent audit.
    """
    checks = {}
    def check(name, value):
        checks[name] = checks.get(name, True) and bool(value)
    try:
        n = record['num_envs']
        catalog = {(e['id'], e['epoch']): e for e in record['completed_episodes']}
        for row in record['worlds']:
            key = (row['id'], row['epoch'])
            if key not in catalog:
                catalog[key] = row
        resets = record['resets']
        lineage = record['reset_scientific_lineage']
        check('reward_stream_reset_proofs_are_complete', len(resets) == len(lineage) and bool(resets))
        proofs = []
        for reset, scientific in zip(resets, lineage):
            check('reward_stream_reset_worlds_and_physics_steps_match',
                reset['worlds'] == scientific['worlds']
                and scientific['physics_step_before'] == scientific['physics_step_after'])
            proofs.append(dict(worlds=reset['worlds'], epochs=reset['epochs'], step=scientific['physics_step_before']))
        previous, totals, sparse = {}, [0.] * n, []
        last_step = None
        check('nonempty_authoritative_actual_reward_stream', bool(stream))
        for entry in stream:
            step, before = entry['step'], entry['step_before']
            check('one_normal_native_step_per_reward_line',
                type(step) is int and type(before) is int and step - before == 8
                and (last_step is None or before == last_step)
                and entry['compute_count_delta'] == 1 and entry['integrity_errors'] == [])
            last_step = step
            check('one_actual_reward_row_for_each_world', len(entry['rows']) == len(entry['actual_rewards']) == len(entry['active_before']) == n
                and [r['world'] for r in entry['rows']] == list(range(n))
                and all(type(value) is bool for value in entry['active_before']))
            for world, row in enumerate(entry['rows']):
                epoch = row['epoch']
                episode = catalog[(world, epoch)]
                events = [event for event in episode['events'] if event['step'] < step]
                done = type(episode.get('completed_step')) is int and episode['completed_step'] < step
                state = dict(epoch=epoch, done=done,
                    unresolved=episode.get('terminal_evaluation', {}).get('status') == 'unresolved')
                truth = episode.get('terminal_evaluation', {}).get('true_body_mass_kg') if done else None
                assessment = terminal_assessment(state, events, truth, network, world)
                check('every_terminal_component_recomputed_from_actual_event_prefix', row['terminal_assessment'] == assessment)
                attempts = len({e['job_id'] for e in events if e.get('outcome') == 'assay_submitted'})
                old = previous.get(world)
                if old is None or epoch != old['epoch']:
                    expected_reset_step = before if old is None else old['step']
                    check('reward_epoch_changes_bound_to_actual_selected_reset',
                        type(epoch) is int and epoch >= 1 and (old is None or epoch == old['epoch'] + 1)
                        and any(world in proof['worlds'] and proof['epochs'][world] == epoch
                            and proof['step'] == expected_reset_step for proof in proofs))
                    old = dict(attempts=0, terminal=None)
                else:
                    check('resource_and_terminal_counters_do_not_rollback', attempts >= old['attempts']
                        and (old['terminal'] is None or old['terminal'] == assessment['reward_class']))
                payout = WEIGHTS[assessment['reward_class']] if assessment['reward_class'] is not None and old['terminal'] is None else 0.
                active = entry['active_before'][world]
                expected = dict(terminal=payout,
                    assay_cost=-WEIGHTS['assay_attempt_cost'] * (attempts - old['attempts']) if active else 0.,
                    time_cost=-WEIGHTS['physical_second_cost'] * (8 / 240) if active else 0., duplicate=False)
                total = expected['terminal'] + expected['assay_cost'] + expected['time_cost']
                check('all_step_costs_and_one_shot_payouts_independently_recomputed',
                    row['components'] == {**expected, 'total': total})
                actual = row['actual_returned_reward']
                check('every_actual_dt_scaled_sdk_return_matches_independent_utility',
                    type(actual) in (int, float) and math.isfinite(actual)
                    and actual == entry['actual_rewards'][world]
                    and row['step'] == step and row['dt_s'] == 8 / 240
                    and math.isclose(row['expected_reward'], total, rel_tol=1e-12, abs_tol=1e-12)
                    and math.isclose(actual, total, rel_tol=1e-6, abs_tol=1e-9))
                totals[world] += actual
                if payout or expected['assay_cost']:
                    sparse.append(dict(world=world, epoch=epoch, step=step,
                        actual_returned_reward=actual, expected_reward=total))
                previous[world] = dict(epoch=epoch, step=step, attempts=attempts, terminal=assessment['reward_class'])
        sdk = record['training_reward_sdk_audit']
        check('all_step_reward_count_matches_actual_manager_compute_count', len(stream) == sdk['steps'] == record['training_reward_compute_count'])
        check('all_sparse_returns_exactly_project_from_authoritative_stream', sparse == sdk['event_returns'])
        check('actual_reward_totals_recomputed_from_every_return', len(sdk['world_totals']) == n
            and all(math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12) for a, b in zip(totals, sdk['world_totals'])))
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        checks['well_formed_complete_authoritative_reward_stream'] = False
    return checks


def reward_return_checks(record):
    checks = {}
    try:
        episodes = record['completed_episodes']
        identities = {(e['id'], e['epoch']): e for e in episodes}
        audit = record['training_reward_sdk_audit']
        receipts = record['training_reward_events']
        actual = audit['event_returns']
        checks['actual_upstream_reward_computations_and_returns'] = (
            type(audit['steps']) is int and audit['steps'] > 0
            and audit['steps'] == record['training_reward_compute_count']
            and audit['all_actual_returns_match'] is True
            and not record.get('training_reward_integrity_error'))
        checks['explicit_training_only_reward_units'] = record['training_reward_weights'] == WEIGHTS
        checks['finite_actual_reward_totals_for_every_world'] = (
            len(audit['world_totals']) == record['num_envs']
            and all(type(v) in (int, float) and math.isfinite(v) for v in audit['world_totals']))
        checks['every_sparse_return_has_exact_actual_sdk_receipt'] = len(receipts) == len(actual) and all(
            row['world'] == sdk['world'] and row['epoch'] == sdk['epoch'] and row['step'] == sdk['step']
            and row['expected_sdk_reward'] == sdk['expected_reward']
            and math.isclose(row['expected_sdk_reward'], sdk['actual_returned_reward'], rel_tol=1e-6, abs_tol=1e-9)
            for row, sdk in zip(receipts, actual))
        checks['every_reward_event_has_a_real_episode'] = all((r['world'], r['epoch']) in identities for r in receipts)
        checks['one_terminal_plus_one_fresh_assay_cost_per_episode'] = len(receipts) == 2 * len(episodes)
        for key, episode in identities.items():
            rows = [r for r in receipts if (r['world'], r['epoch']) == key]
            terminal = [r for r in rows if r['components']['terminal'] != 0]
            assays = [r for r in rows if r['components']['assay_cost'] != 0]
            submits = [e for e in episode['events'] if e.get('outcome') == 'assay_submitted']
            prefix = f'world-{key[0]}-epoch-{key[1]}:'
            checks[prefix + 'terminal_reward_once_after_actual_completion'] = (
                len(terminal) == 1 and terminal[0]['components']['terminal'] == WEIGHTS['valid']
                and episode['completed_step'] < terminal[0]['step'] <= episode['completed_step'] + 8)
            checks[prefix + 'fresh_resource_cost_once_after_actual_submission'] = (
                len(assays) == len(submits) == 1
                and assays[0]['components']['assay_cost'] == -WEIGHTS['assay_attempt_cost']
                and submits[0]['step'] < assays[0]['step'] <= submits[0]['step'] + 8)
            checks[prefix + 'finite_dt_scaled_sparse_return_components'] = bool(rows) and all(
                r['components']['duplicate'] is False
                and r['dt_s'] == 8 / 240
                and math.isclose(r['components']['time_cost'], -WEIGHTS['physical_second_cost'] * r['dt_s'], rel_tol=1e-12)
                and math.isclose(sum(r['components'][name] for name in ('terminal', 'assay_cost', 'time_cost')), r['expected_sdk_reward'], rel_tol=1e-12)
                and math.isclose(r['raw_rate'] * r['dt_s'], r['expected_sdk_reward'], rel_tol=1e-12)
                for r in rows)
    except (KeyError, TypeError, ValueError, IndexError, OverflowError):
        checks['well_formed_actual_native_reward_evidence'] = False
    return checks


def audit(folder, root):
    folder, root = Path(folder).resolve(), Path(root).resolve()
    result = previous_audit(folder, root)
    record = json.loads((folder / 'execution.json').read_bytes())
    admission = json.loads((folder / 'admission.json').read_bytes())
    profile = json.loads((folder / 'numerical-profile.json').read_bytes())
    prerequisites = verify_control_prerequisites(root, folder)
    current = load_qualified_profile(root, root / profile['probe'],
        expected_qualification_sha256=profile['qualification_sha256'], runtime=profile['runtime'])
    extra = dict(
        actual_native_sdk_paths_and_bytes_match_frozen_imports=(
            len(record.get('actual_sdk_sources', {})) == len(admission['sdk_sha256'])
            and {row['path']: row['sha256'] for row in record.get('actual_sdk_sources', {}).values()} == admission['sdk_sha256']),
        complete_numerical_probe_and_finest_profile_bound=(profile == current == admission['numerical_profile']
            and record.get('qualified_numerical_profile') == current),
        private_training_reward_explicitly_enabled=admission.get('training_reward_enabled') is True)
    extra['typed_bounded_controls_and_isolation_prerequisites_bound'] = prerequisites == admission.get('control_prerequisites')
    for episode in record['completed_episodes']:
        submits = [e for e in episode['events'] if e.get('outcome') == 'assay_submitted']
        for event in submits:
            require_qualified_jobs([event['parameters']], profile)
        assays = [e for e in episode['events'] if e.get('outcome') == 'assay']
        for event in assays:
            trace_path = Path(event['result']['trace_artifact'])
            trace = json.loads(trace_path.read_bytes())
            batch = json.loads((trace_path.parent.parent / 'batch.json').read_bytes())
            extra[f"world-{episode['id']}-epoch-{episode['epoch']}:actual_fresh_trace_uses_qualified_profile"] = (
                batch.get('runtime') == profile['runtime']
                and
                trace['numerics']['substeps_per_frame'] == profile['substeps']
                and trace['numerics']['iterations'] == profile['solver_iterations']
                and trace['numerics']['per_vertex_contact_stiffness_N_per_m'] == profile['contact_penalty'])
    extra.update(reward_return_checks(record))
    artifact = record.get('training_reward_sdk_audit', {}).get('step_returns_artifact', {})
    reward_path = (folder / artifact.get('path', '')).resolve()
    if not reward_path.is_relative_to(folder) or reward_path.name != 'training-rewards.jsonl':
        raise ValueError('Authoritative reward stream left its owned native directory')
    reward_raw = reward_path.read_bytes()
    reward_sha = hashlib.sha256(reward_raw).hexdigest()
    stream = [json.loads(line) for line in reward_raw.splitlines()]
    extra['authoritative_reward_stream_hash_and_line_count_bound'] = (
        reward_sha == artifact.get('sha256') and len(stream) == artifact.get('rows'))
    stream_checks = reward_stream_checks(record, json.loads((folder / 'network.json').read_bytes()), stream)
    extra.update(stream_checks)
    result['checks'] += [dict(name=name, passed=bool(value)) for name, value in extra.items()]
    result['input_sha256']['numerical-profile.json'] = hashlib.sha256((folder / 'numerical-profile.json').read_bytes()).hexdigest()
    result['input_sha256']['training-rewards.jsonl'] = reward_sha
    result['input_sha256']['control-prerequisites.json'] = hashlib.sha256((folder / 'control-prerequisites.json').read_bytes()).hexdigest()
    for row in prerequisites['prerequisites'].values():
        for item in row['artifacts']:
            result['input_sha256'][item['copied_path']] = item['sha256']
    passed = all(c['passed'] for c in result['checks'])
    result.update(status='passed' if passed else 'failed_checks', native_complete_bounded_workflow_qualified=passed,
        actual_native_training_reward_returns_qualified=passed and all(reward_return_checks(record).values()) and all(stream_checks.values())
            and extra['authoritative_reward_stream_hash_and_line_count_bound'],
        numerical_refinement_qualified=passed, numerical_refinement_receipt_sha256=current['qualification_sha256'],
        assessor_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), scope=__doc__)
    if not passed:
        for key, value in list(result.items()):
            if type(value) is bool and key.endswith(('_qualified', '_passed')):
                result[key] = False
    return result
