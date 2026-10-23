"""Independent v2 assessment: ready-state abstention, qualified physics, rewards.

Completion is not assumed. Idle, refused and unresolved choices are retained;
an invalid archived measurement is an operational outcome, not scientific
success. The assay is a synthetic elastic device bridge with a rigid handling
proxy, not empirical material validation or coupled deformable manipulation.
This assessor verifies the terminal owned worker, not its still-running parent.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from labenv.native_control_audit import contains_private_fields
from labenv.native_scientist_actor_v1 import SYSTEM, TASK
from labenv.native_skill_protocol import SKILLS, decode_skill, refusal
from labenv.native_token_assessment import assess_text
from labenv.quantized_cpu_inference import audit_wire
from labenv.spatial_fem import elastic_evidence


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                     ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def finite(value, *, positive=False):
    return type(value) in (int, float) and math.isfinite(value) and (value > 0 if positive else True)


def checks_pass(rows):
    return bool(rows) and all(row['passed'] is True for row in rows)


def private(value):
    if isinstance(value, dict):
        return bool(set(value) & {'true_body_mass_kg', 'scientific_valid', 'evaluation', 'reward'}) or any(private(v) for v in value.values())
    return isinstance(value, list) and any(private(v) for v in value)


def _public_receipt(row):
    return {k: row[k] for k in ('world', 'epoch', 'step', 'code', 'action', 'status', 'reason') if k in row}


def reconstructed_state(events, prior_deliveries, network, epoch):
    """Reconstruct only information available before an exact event-count boundary.

    Receipt ordering also matters: wrong-state refusals and idles can add no
    physical event, so equal event counts are allowed. Hidden scoring is absent.
    """
    state = dict(epoch=epoch, ready=True, awaiting_action=False, running=False, done=False,
                 loaded_station=network['transfer']['source'], support_revision=0,
                 mass=None, assay=None, last_action_result=None, last_physical_completion=None)
    for event in events:
        kind = event.get('outcome')
        if kind == 'workflow_requested':
            state.update(ready=False, running=True, awaiting_action=False)
        elif kind == 'scientific_skill_enqueued':
            state['awaiting_action'] = False
        elif kind == 'awaiting_scientific_action':
            state['awaiting_action'] = True
        elif kind in ('workflow_complete', 'stopped_unresolved'):
            state.update(ready=False, done=True, running=False, awaiting_action=False)
        elif kind == 'bilateral_grasp':
            state['loaded_station'] = None
        elif kind == 'verified_deposit':
            state['loaded_station'] = event['station']
        elif kind == 'support_withdrawal_started':
            state.update(mass=None, assay=None, support_revision=event['revision'])
        elif event.get('action') == 'weigh':
            state['mass'] = None
        elif kind == 'mass':
            state['mass'] = dict(kg=event['mass_kg'], revision=event['revision'])
        elif kind == 'spatial_loading_observation':
            state['assay'] = None
        elif kind == 'assay':
            state['assay'] = event['result']
    for delivery in prior_deliveries:
        receipt = delivery['receipt']
        if receipt['code'] == 0:
            continue  # Native idle does not acknowledge or erase a completion.
        latest = _public_receipt(receipt)
        if receipt['status'] in ('delivery_started', 'skill_enqueued'):
            later = events[receipt['event_count'] + 1:]
            boundary = next((e for e in later if e.get('outcome') in ('awaiting_scientific_action', 'workflow_complete')), None)
            if boundary is not None:
                latest = {**latest, 'status': 'physical_skill_completed', 'step': boundary['step']}
                state['last_physical_completion'] = dict(latest)
        state['last_action_result'] = latest
    return state


def public_projection(state, events, network):
    """Independent public projection; evaluator fields never participate."""
    mass, assay = state['mass'], state['assay']
    support_index = next((i for i in reversed(range(len(events))) if events[i].get('outcome') == 'support_observation'), None)
    support = events[support_index] if support_index is not None else None
    # Event order, rather than rounded equal-step timestamps, defines custody.
    moved = support is not None and any(e.get('outcome') in ('bilateral_grasp', 'verified_deposit') for e in events[support_index + 1:])
    port = state['loaded_station']
    return dict(schema_version='native-scientific-skill-observation-1', epoch=state['epoch'],
        ready_to_start=state['ready'], awaiting_action=state['awaiting_action'], running=state['running'], terminal=state['done'],
        physically_verified_station=port if any(e.get('outcome') == 'verified_deposit' and e.get('station') == port for e in events) else None,
        configured_start_station=network['transfer']['source'], support_revision=state['support_revision'],
        mass=None if mass is None else dict(value_kg=mass['kg'], current=mass['revision'] == state['support_revision'], revision=mass['revision']),
        external_support_sensor=None if support is None else dict(value_N=support['external_support_force_N'],
            current=support['revision'] == state['support_revision'] and not moved, revision=support['revision'], observed_step=support['step'],
            currentness_basis='Support revision and no subsequent custody transition'),
        assay=None if assay is None else dict(energy_J=assay['elastic_strain_energy_J'], provider=assay['provider'], scope=assay['validity']),
        latest_action_result=deepcopy(state['last_action_result']), last_physical_completion=deepcopy(state['last_physical_completion']),
        actions=[dict(id=i, name=name) for i, (name, _) in enumerate(SKILLS)],
        scope='Public operation evidence. Currentness is not accuracy. Hidden mass, scientific reward and future evaluation are excluded.')


def actor_checks(actor, events, actions, network, *, execution_status):
    """No reference sequence: bind every actual selected choice and receipt."""
    checks = []
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    try:
        decisions, deliveries, calls = (actor[k] for k in ('decisions', 'deliveries', 'calls'))
        check('exact_bounded_task_clock_and_finished_actor', actor['schema_version'] == 'native-scientist-actor-1'
              and actor['task'] == TASK and actor['clock_policy'] == 'decision_boundary_hold' and actor['status'] == execution_status)
        check('every_idle_refusal_and_choice_consumes_one_of_fourteen_credits', 0 < len(decisions) <= 14
              and (execution_status != 'unresolved_budget' or len(decisions) == 14))
        check('one_completed_native_call_per_decision_no_hidden_retries', len(calls) == len(decisions)
              and all(c.get('status') == 'completed' for c in calls))
        check('selected_decisions_delivered_once_without_inserted_finalization',
              [d.get('decision_index') for d in deliveries] == [i for i, d in enumerate(decisions) if d.get('status') == 'selected'])
        check('all_and_only_nonidle_receipts_are_actual_native_requests',
              [d['receipt'] for d in deliveries if d['code'] != 0] == actions)
        prior = []
        for i, row in enumerate(decisions):
            prefix = f'decision-{i}:'
            count = row['event_count']; epoch = row['epoch']
            check(prefix+'exact_world_epoch_index_and_nondecreasing_boundary', row['index'] == i
                  and type(row['world']) is int and row['world'] == 0 and type(epoch) is int and epoch >= 1
                  and type(count) is int and 0 <= count <= len(events)
                  and (i == 0 or count >= decisions[i-1]['event_count'])
                  and all(e.get('world') == 0 and e.get('epoch') == epoch for e in events))
            if not (type(count) is int and 0 <= count <= len(events)):
                continue
            observed = row['observation']; state = reconstructed_state(events[:count], prior, network, epoch)
            check(prefix+'full_public_evidence_reconstructed_from_exact_prior_events',
                  not contains_private_fields(observed) and not private(observed)
                  and observed == public_projection(state, events[:count], network)
                  and not observed['terminal'] and (observed['ready_to_start'] or observed['awaiting_action']))
            context = dict(world=0, event_count=count, step=row['step_before'], observation=observed)
            check(prefix+'physics_and_context_held_during_inference', type(row['step_before']) is int and row['step_before'] >= 0
                  and row.get('step_after') == row['step_before'] and row['observation_sha256'] == digest(observed)
                  and row['context_sha256'] == row.get('context_after_sha256') == digest(context)
                  and (not count or events[count-1]['step'] <= row['step_before'])
                  and finite(row.get('wall_seconds'), positive=True))
            history = [dict(request_id=r['request_id'], choice=r.get('choice'), status=r['status']) for r in decisions[:i]]
            request_id = f'native-world-0-epoch-{epoch}-request-{i}'
            payload = dict(task=TASK, request=dict(id=request_id, world=0, epoch=epoch, event_count=count), public_observation=observed, prior_choices=history)
            messages = [dict(role='system', content=SYSTEM), dict(role='user', content=json.dumps(payload, sort_keys=True, allow_nan=False))]
            check(prefix+'exact_messages_no_hidden_evaluator_or_recovery_instruction', row['request_id'] == request_id and row['messages'] == messages)
            if i >= len(calls):
                check(prefix+'actual_call_present', False); continue
            call = calls[i]
            settings = dict(max_tokens=64, allowed_outputs=[json.dumps({'choice': j}, sort_keys=True) for j in range(10)])
            check(prefix+'full_ten_skill_menu_and_exact_native_call', call['index'] == i and call['messages'] == messages
                  and call['settings'] == settings and call['inference'] == row.get('inference')
                  and call['inference']['record'] == f'call-{i:03d}/record.json')
            selected = json.loads(row['inference']['text'])
            valid_choice = isinstance(selected, dict) and set(selected) == {'choice'} and type(selected['choice']) is int and 0 <= selected['choice'] < 10
            check(prefix+'actual_reply_selects_exact_registered_skill', row.get('status') == 'selected'
                  and valid_choice and row.get('choice') == selected['choice'])
            found = [d for d in deliveries if d.get('decision_index') == i]
            if len(found) != 1:
                check(prefix+'single_actual_native_delivery', False); continue
            delivery = found[0]; receipt = delivery['receipt']; code = row['choice']
            check(prefix+'delivery_bound_to_reply_world_epoch_and_boundary', all(delivery.get(k) == receipt.get(k) for k in ('world', 'epoch', 'code', 'step', 'event_count'))
                  and all(type(receipt.get(k)) is int for k in ('world','epoch','code','step','event_count'))
                  and delivery['request_id'] == request_id and receipt['world'] == 0 and receipt['epoch'] == epoch
                  and receipt['code'] == code and receipt['event_count'] == count
                  and receipt['step'] == row['step_before'] + (8 if code == 0 else 0))
            if code == 0:
                check(prefix+'idle_is_actual_zero_action_without_public_ack_or_event', receipt['status'] == 'idle' and receipt.get('native_action_buffer') == [[0.]])
            else:
                name, command = decode_skill(code, network)
                check(prefix+'receipt_preserves_exact_preaction_observation', receipt['observation'] == observed and receipt['action'] == name)
                expected_reason = None
                if code == 1:
                    if not state['ready']: expected_reason = 'laboratory_not_ready_to_start'
                    expected_marker, expected_status = 'workflow_requested', 'delivery_started'
                elif code == 9 and ((state['ready'] and not state['running']) or state['awaiting_action']):
                    expected_marker, expected_status = 'stopped_unresolved', 'stopped_unresolved'
                elif not state['awaiting_action'] or not state['running']:
                    expected_reason = 'another_physical_skill_is_active_or_episode_is_terminal'
                    expected_marker, expected_status = None, 'refused'
                else:
                    expected_reason = refusal(command, state, network)
                    expected_marker = 'scientific_action_refused' if expected_reason else 'stopped_unresolved' if code == 9 else 'scientific_skill_enqueued'
                    expected_status = 'refused' if expected_reason else 'stopped_unresolved' if code == 9 else 'skill_enqueued'
                if expected_reason is not None:
                    expected_status = 'refused'
                    if code == 1: expected_marker = None
                marker_ok = True
                if expected_marker is not None:
                    marker_ok = count < len(events) and events[count].get('outcome') == expected_marker
                    if marker_ok:
                        marker = events[count]
                        marker_ok = all(marker.get(k) == receipt[k] for k in ('world', 'epoch', 'step'))
                        if expected_marker in ('scientific_action_refused', 'scientific_skill_enqueued'):
                            marker_ok = marker_ok and marker.get('action') == name
                        if expected_marker == 'scientific_skill_enqueued': marker_ok = marker_ok and marker['command'] == command
                        if expected_marker == 'scientific_action_refused': marker_ok = marker_ok and marker.get('reason') == expected_reason
                check(prefix+'interlock_or_enqueued_physical_action_matches_exact_state', receipt['status'] == expected_status
                      and receipt.get('reason') == expected_reason and marker_ok)
            prior.append(delivery)
        markers = {'workflow_requested','scientific_skill_enqueued','scientific_action_refused','stopped_unresolved'}
        requested_indices = {d['event_count'] for d in deliveries if d['code'] != 0 and d['receipt']['status'] in ('delivery_started','skill_enqueued','stopped_unresolved')}
        requested_indices.update(d['event_count'] for d in deliveries if d['receipt']['status'] == 'refused'
            and d['receipt'].get('reason') not in ('laboratory_not_ready_to_start','another_physical_skill_is_active_or_episode_is_terminal'))
        check('all_physical_scientific_request_markers_have_an_actual_model_delivery',
              {i for i,e in enumerate(events) if e.get('outcome') in markers} == requested_indices)
        scientific = {'bilateral_grasp','lift_verified','verified_deposit','mass','support_observation','support_withdrawal_started',
                      'support_withdrawal_no_effect','support_withdrawal_completed','assay_submitted','assay','result_accepted','workflow_complete','stopped_unresolved'}
        for i, row in enumerate(decisions):
            matches = [d for d in deliveries if d.get('decision_index') == i]
            if len(matches) != 1: continue
            receipt = matches[0]['receipt']; code = receipt['code']
            end = decisions[i+1]['event_count'] if i+1 < len(decisions) else len(events)
            segment = events[receipt['event_count']:end]
            kinds = [e.get('outcome') for e in segment]
            counts = {k:kinds.count(k) for k in scientific}
            expected = {k:0 for k in scientific}
            physical = receipt['status'] in ('delivery_started','skill_enqueued','stopped_unresolved')
            port = row['observation']['physically_verified_station']
            if physical:
                if code in (1,8) or (code in (5,6) and port != (network['transfer']['destination'] if code == 5 else network['spatial_instrument']['station'])):
                    expected.update(bilateral_grasp=1,lift_verified=1,verified_deposit=1)
                if code == 2: expected['mass'] = 1
                elif code == 3: expected['support_observation'] = 1
                elif code == 4:
                    moving = counts['support_withdrawal_started'] == 1
                    expected.update(support_withdrawal_started=int(moving),support_withdrawal_completed=int(moving),support_withdrawal_no_effect=int(not moving))
                elif code == 7: expected.update(assay_submitted=1,assay=1)
                elif code == 8: expected.update(result_accepted=1,workflow_complete=1)
                elif code == 9: expected['stopped_unresolved'] = 1
            check(f'decision-{i}:only_requested_physical_skill_executed_to_next_boundary', counts == expected
                  and (not physical or code in (8,9) or kinds.count('awaiting_scientific_action') == 1))
            if physical and code in (1,5,6,8):
                destination = network['transfer']['destination'] if code in (1,5) else network['spatial_instrument']['station'] if code == 6 else network['spatial_instrument']['archive_station']
                deposits = [e for e in segment if e.get('outcome') == 'verified_deposit']
                check(f'decision-{i}:transfer_reaches_only_its_requested_station',
                      all(e['station'] == destination for e in deposits)
                      and (code == 1 or [e['station'] for e in segment if e.get('outcome') == 'specimen_transfer_completed'] == [destination]))
    except (KeyError, IndexError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        checks.append(dict(name='complete_well_formed_actual_actor_evidence', passed=False, error=repr(exc)))
    return checks


def body_checks(record):
    checks = []
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    mass = None
    try:
        rows = record['body_readbacks']; before, after = rows['before'], rows['after']
        source = 'Actual PhysX root_view.get_masses/get_inertias'
        valid = set(rows) == {'before', 'after'} and all(r['source'] == source and type(r['step']) is int and r['step'] >= 0
            and len(r['mass_kg']) == len(r['inertia_kg_m2']) == 1 and finite(r['mass_kg'][0], positive=True)
            and len(r['inertia_kg_m2'][0]) == 9 and all(finite(v) for v in r['inertia_kg_m2'][0]) for r in (before, after))
        check('actual_before_after_native_body_mass_and_inertia_readbacks', valid)
        if valid:
            check('handling_proxy_mass_inertia_and_step_are_preserved', before['mass_kg'] == after['mass_kg']
                  and before['inertia_kg_m2'] == after['inertia_kg_m2'] and after['step'] >= before['step'])
            inertia = np.asarray(before['inertia_kg_m2'][0]).reshape(3, 3)
            check('actual_native_inertia_is_finite_symmetric_positive_definite', np.allclose(inertia, inertia.T, atol=1e-12) and np.linalg.eigvalsh(inertia).min() > 0)
            mass = before['mass_kg'][0]
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        checks.append(dict(name='complete_native_body_readbacks', passed=False, error=repr(exc)))
    return checks, mass


KNOWN_OUTCOMES = {'episode_started', 'workflow_requested', 'bilateral_grasp', 'lift_verified', 'verified_deposit',
    'docked', 'waypoint', 'tcp_reached', 'mass', 'support_observation', 'support_withdrawal_started', 'support_withdrawal_no_effect',
    'support_withdrawal_completed', 'specimen_transfer_completed', 'result_accepted', 'workflow_complete',
    'awaiting_scientific_action', 'scientific_action_refused', 'scientific_skill_enqueued', 'stopped_unresolved',
    'spatial_loading_observation', 'assay_submitted', 'compression_guard_closed', 'compression_guard_opened',
    'spatial_process_started', 'spatial_mesh_applied', 'assay', 'instrument_display_phase'}


def physical_checks(events, network, actual_mass, episode=None):
    """Check every executed transfer/device; do not require a particular count."""
    checks = []; outcome = 'unresolved'; accepted = None
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    try:
        check('known_single_epoch_native_events_in_monotonic_physics_order', bool(events)
              and type(events[0]['epoch']) is int and events[0]['epoch'] >= 1
              and all(e.get('world') == 0 and e.get('epoch') == events[0]['epoch'] and type(e['step']) is int and e['step'] >= 0
                      and (e.get('outcome') in KNOWN_OUTCOMES or ('outcome' not in e and isinstance(e.get('command'), dict))) for e in events)
              and all(b['step'] >= a['step'] for a, b in zip(events, events[1:])))
        check('one_episode_start_and_no_injected_terminal_or_restart', sum(e.get('outcome') == 'episode_started' for e in events) == 1
              and sum(e.get('outcome') == 'workflow_requested' for e in events) <= 1
              and sum(e.get('outcome') in ('workflow_complete', 'stopped_unresolved') for e in events) <= 1)
        port = network['transfer']['source']; pending = None; revision = 0; mass = assay = None; support = None
        station_positions = {s['id']: s['sample_position_m'] for s in network['stations']}
        for i, event in enumerate(events):
            kind = event.get('outcome'); name = f'event-{i}:'
            if kind == 'bilateral_grasp':
                check(name+'actual_bilateral_contact_starts_one_transfer', pending is None and len(event['finger_forces_N']) == 2 and all(finite(v) and v >= .01 for v in event['finger_forces_N']))
                pending = dict(grasp=i, lift=False); port = None
            elif kind == 'lift_verified':
                check(name+'actual_lift_follows_grasp', pending is not None and not pending['lift'] and finite(event['measured_lift_m']) and event['measured_lift_m'] >= .07)
                if pending is not None: pending['lift'] = True
            elif kind == 'verified_deposit':
                check(name+'released_contact_and_pose_verified_at_destination', pending is not None and pending['lift']
                      and event['station'] in station_positions and finite(event['error_m']) and 0 <= event['error_m'] <= .01
                      and finite(event['support_force_N']) and event['support_force_N'] >= .04
                      and finite(event['finger_contact_N']) and 0 <= event['finger_contact_N'] <= .001
                      and math.dist(event['sample_position_m'], station_positions[event['station']]) <= .01)
                pending = None; port = event['station']
            elif kind == 'support_withdrawal_started' or kind == 'support_withdrawal_no_effect':
                initial = event['episode_initial_pose_m_xyzw']; start = event['start_pose_m_xyzw']; target = event['target_pose_m_xyzw']
                poses = all(isinstance(p, list) and len(p) == 7 and all(finite(v) for v in p) and abs(sum(v*v for v in p[3:])-1) < 1e-4 for p in (initial, start, target))
                effect = kind == 'support_withdrawal_started'
                if effect: revision += 1; mass = assay = None
                check(name+'declared_absolute_support_motion_and_revision', poses and support is None and event['contract'] == 'native-support-absolute-1'
                      and event['travel_m'] == .03 and math.dist(initial[:2], target[:2]) <= 1e-5
                      and math.isclose(initial[2] - target[2], .03, abs_tol=1e-7)
                      and target[3:] == initial[3:] and math.dist(start[:2], initial[:2]) <= 1e-5
                      and event['revision'] == revision and event['invalidates_measurements'] is effect
                      and ((effect and target[2]+1e-5 < start[2] <= initial[2]+1e-5) or (not effect and math.dist(start[:3], target[:3]) <= 1e-5)))
                if effect: support = event
            elif kind == 'support_withdrawal_completed':
                check(name+'absolute_support_endpoint_physically_settled', support is not None and event['revision'] == revision
                      and event['step'] - support['step'] >= 720
                      and math.dist(event['observed_pose_m_xyzw'][:3], support['target_pose_m_xyzw'][:3]) <= 1e-5
                      and finite(event['external_support_force_N']) and event['external_support_force_N'] >= 0)
                support = None
            elif event.get('action') == 'weigh':
                mass = None
            elif kind == 'mass':
                q = event['quality']; mass = event
                check(name+'actual_stable_released_balance_acquisition_at_balance', port == network['transfer']['destination'] and pending is None and support is None
                      and event['revision'] == revision and finite(event['mass_kg'], positive=True)
                      and q['robot_clear'] is True and finite(q['finger_force_N']) and 0 <= q['finger_force_N'] < .001
                      and q['sampling_hz'] == 30 and q['required_stable_samples'] == q['stable_samples'] == 15
                      and q['max_force_span_fraction'] == .02 and finite(q['force_span_fraction']) and 0 <= q['force_span_fraction'] <= .02
                      and q['motion_speed_limit_m_s'] == .001 and finite(q['observed_linear_speed_m_s']) and 0 <= q['observed_linear_speed_m_s'] <= .001
                      and math.dist(q['sample_position_m'], station_positions[port]) <= .01)
            elif kind == 'support_observation':
                check(name+'actual_support_sensor_has_current_revision', event['revision'] == revision and finite(event['external_support_force_N']) and event['external_support_force_N'] >= 0)
            elif kind == 'spatial_loading_observation':
                assay = None
                check(name+'assay_load_is_released_at_physical_instrument_and_actual_body_mass', port == network['spatial_instrument']['station'] and pending is None
                      and event['station'] == port and event['robot_clear'] is True and 0 <= event['position_error_m'] <= .01
                      and 0 <= event['finger_contact_N'] <= .001 and event['pad_contact_N'] > .005
                      and event['body_mass_kg'] == actual_mass and math.dist(event['sample_position_m'], station_positions[port]) <= .01)
            elif kind == 'assay':
                assay = event
            elif kind == 'result_accepted':
                check(name+'acceptance_uses_exact_latest_current_mass_and_actual_assay', accepted is None and mass is not None and assay is not None and pending is None
                      and mass['revision'] == event['revision'] == revision and event['mass_kg'] == mass['mass_kg']
                      and event['energy_J'] == assay['result']['elastic_strain_energy_J'])
                accepted = dict(mass=mass, assay=assay, event=event)
            elif kind == 'workflow_complete':
                check(name+'archive_contact_and_terminal_position_follow_acceptance', accepted is not None and pending is None and port == network['spatial_instrument']['archive_station']
                      and event['archive_station'] == port and episode is not None and episode['completed_step'] == event['step']
                      and episode['operational_success'] is True and math.dist(episode['final_sample_position_m'], station_positions[port]) <= .01)
                ev = episode['terminal_evaluation']; rel = abs(accepted['mass']['mass_kg']/actual_mass-1)
                valid = rel <= .05 and accepted['assay']['result']['within_declared_domain'] is True
                check(name+'scientific_validity_is_recomputed_not_assumed', ev['scientifically_valid'] is valid
                      and ev['true_body_mass_kg'] == actual_mass and ev['measured_mass_kg'] == accepted['mass']['mass_kg']
                      and ev['revision'] == accepted['event']['revision'] and ev['job_id'] == accepted['assay']['job_id']
                      and ev['elastic_energy_J'] == accepted['event']['energy_J']
                      and math.isclose(ev['relative_mass_error'], rel, rel_tol=1e-12, abs_tol=1e-15))
                outcome = 'valid_archive' if valid else 'invalid_science'
            elif kind == 'stopped_unresolved':
                check(name+'explicit_unresolved_preserves_no_scientific_conclusion', accepted is None and episode is not None
                      and episode['operational_success'] is False and episode['terminal_evaluation'] == dict(status='unresolved', scientifically_valid=None))
                outcome = 'unresolved_agent'
        check('no_unexplained_incomplete_transfer_or_support_motion_at_decision_end', pending is None and support is None)
    except (KeyError, IndexError, TypeError, ValueError, OverflowError, ZeroDivisionError) as exc:
        checks.append(dict(name='complete_well_formed_physical_evidence', passed=False, error=repr(exc)))
    return checks, outcome


def token_checks(folder, root, token_folder, actor, read):
    """Bind all terminal calls to actual independent same-generation decoding."""
    checks = []
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    token_folder = Path(token_folder).resolve(); runtime = read(folder/'model-wire/runtime.json'); proof = read(folder/'model-wire/ready-proof.json')
    lifetime = read(folder/'token-command/owner.json')
    command = lifetime['command']
    check('independent_token_worker_exact_unsignalled_owned_lifetime', lifetime.get('status') == 'exited' and lifetime.get('returncode') == 0
          and lifetime.get('stopped') is True and not lifetime.get('termination_signal') and not lifetime.get('interruption_signal') and not lifetime.get('forced_kill')
          and len(command) == 9 and command[:3] == [str(root/'vendor/IsaacLab/.venv/bin/python'),'-u',str(root/'scripts/qualify_native_token_integrity.py')]
          and command[3:6] == ['--output',str(token_folder),'--service'] and command[7:] == ['--wire',str(folder/'model-wire')]
          and Path(command[6]).resolve().is_relative_to(root/'reports'))
    result = read(token_folder/'qualification.json')
    for name, expected in result['input_sha256'].items():
        path = (token_folder/name).resolve()
        if not path.is_relative_to(token_folder): raise ValueError('Token evidence escaped review folder')
        check('token_artifact:'+name, hashlib.sha256(path.read_bytes()).hexdigest() == expected)
    check('independent_token_only_review_no_generation_or_scientific_promotion', result['token_text_integrity_passed'] is True
          and result['inference_started'] is False and result['physics_started'] is False and result['scientific_success_qualified'] is False
          and result['generation_authentication_qualified'] is False)
    identity = dict(pid=proof['pid'], start_ticks=proof['start_ticks'], command=runtime['native_command'], model_mapped=True, cpu_only=True, owns_loopback=True)
    check('token_review_exact_mapped_model_and_generation', result['model'] == runtime['model'] and result['revision'] == runtime['revision']
          and result['model_sha256'] == runtime['model_sha256'] and result['final_identity'] == identity)
    requests = read(token_folder/'tokenizer-requests.json')
    check('token_routes_are_only_actual_same_generation_metadata_and_decoding', bool(requests) and all(
        r['route'] in ('/props', '/v1/models', '/tokenize', '/detokenize') and r['before'] == r['after'] == identity for r in requests))
    props = [r for r in requests if r['method'] == 'GET' and r['route'] == '/props']
    models = [r for r in requests if r['method'] == 'GET' and r['route'] == '/v1/models']
    if len(props) != 1 or len(models) != 1: raise ValueError('One actual tokenizer metadata exchange required')
    props = props[0]['response']; models = [r for r in models[0]['response']['data'] if r['id'] == runtime['model']]
    check('actual_vocabulary_model_path_and_EOS_metadata', len(models) == 1 and models[0]['meta']['n_vocab'] == result['vocabulary_size']
          and props['model_alias'] == runtime['model'] and props['model_path'] == runtime['native_command'][runtime['native_command'].index('-m')+1]
          and props['eos_token'] == result['eos_text'])
    eos = [r for r in requests if r['route'] == '/tokenize' and r['payload'] == dict(content=props['eos_token'], add_special=False, parse_special=True)]
    check('actual_EOS_ID_bound', len(eos) == 1 and eos[0]['response']['tokens'] == [result['eos_id']])
    prefixes = result['original_prefixes']; paths = sorted((folder/'model-wire').glob('call-*/record.json'))
    check('all_terminal_calls_not_just_successful_prefix', len(prefixes) == 1 and prefixes[0]['source'] == str((folder/'model-wire').relative_to(root))
          and len(paths) == len(actor['calls']) == len(actor['decisions']) == len(prefixes[0]['completed_call_prefix']) == len(result['assessments']) and bool(paths))
    prefix = prefixes[0]
    for name, expected in prefix['metadata_sha256'].items():
        raw = (folder/'model-wire'/name).read_bytes(); copied = (token_folder/'prefixes/prefix-000'/name).read_bytes()
        check('exact_token_prefix_metadata:'+name, hashlib.sha256(raw).hexdigest() == expected and raw == copied)
    for i, path in enumerate(paths):
        source = read(path); entry = prefix['completed_call_prefix'][i]; copied_path = (token_folder/entry['path']).resolve()
        if not copied_path.is_relative_to(token_folder): raise ValueError('Copied token call escaped review')
        raw = copied_path.read_bytes(); copied = read(copied_path)
        check(f'token-call-{i}:exact_complete_actor_and_wire_record', source == copied == actor['calls'][i]
              and source['index'] == i and source['status'] == 'completed' and entry['source'] == str(path.relative_to(root))
              and entry['sha256'] == hashlib.sha256(raw).hexdigest())
        decoded = [r for r in requests if r['route'] == '/detokenize' and r['payload'] == dict(tokens=source['native_response']['tokens'])]
        if not decoded: raise ValueError('Actual generated IDs were not independently decoded')
        independent = assess_text(source, decoded[0]['response']['content'], vocabulary_size=result['vocabulary_size'], eos_id=result['eos_id'], eos_text=result['eos_text'])
        check(f'token-call-{i}:decoded_exact_reply_and_EOS', independent['token_text_integrity_passed'] and result['assessments'][i] == dict(record=entry['path'], assessment=independent))
    check('retained_valid_ID_and_wrong_text_adversaries_rejected', {r['name'] for r in result['retained_mutations']} == {
        'out_of_vocabulary_token', 'substituted_valid_vocabulary_token', 'changed_native_and_agent_text'}
        and all(r['rejected'] is True for r in result['retained_mutations']))
    return checks


def sdk_checks(admission, record):
    """Pins the actual imported Arena dependency, not another installed copy."""
    rows = record.get('actual_sdk_sources', {})
    required = {'isaaclab_arena.environments.isaaclab_arena_manager_based_env',
                'isaaclab_arena.environments.arena_env_builder',
                'isaaclab_arena.evaluation.policy_runner', 'isaaclab.envs.manager_based_rl_env'}
    pins = admission.get('sdk_sha256', {})
    manager = 'vendor/IsaacLab-Arena/submodules/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py'
    valid = (set(rows) == required and len({r.get('path') for r in rows.values()}) == 4
             and {r.get('path') for r in rows.values()} == set(pins)
             and all(r.get('sha256') == pins.get(r.get('path')) for r in rows.values())
             and rows.get('isaaclab.envs.manager_based_rl_env', {}).get('path') == manager)
    return [dict(name='actual_imported_sdk_modules_paths_and_bytes_match_admission_not_other_installation',passed=bool(valid))]


PROFILE_SEQUENCE = ((8,12),(16,12),(16,48),(16,96),(32,48),(32,96),(64,96))
PHYSICAL_PARAMETERS = ('dimensions_m','mass_kg','young_pa','poisson','max_strain','cells')
RUNTIME = {'newton':'1.5.2','warp-lang':'1.16.0'}
REWARD_WEIGHTS = dict(valid=1.,invalid=-1.,unresolved=0.,assay_attempt_cost=.01,physical_second_cost=.0001)
GRAPH_REPLAY_TOLERANCES=dict(node_abs_m=2e-7,energy_rtol=1e-4,energy_atol_J=1e-9,
    work_rtol=.005,work_atol_J=1e-7,force_rtol=.005,force_atol_N=.02)


def graph_replay_evidence(original,current):
    """Independent raw trajectory comparison; never infers material validity."""
    checks={}
    try:
        checks['exact_specimen_material_rest_topology']=all(original[k]==current[k]for k in(
            'specimen_id','material','rest_positions_m','tetrahedra','surface_triangles'))
        first,second=original['frames'],current['frames']
        checks['all_sixty_one_frame_identities_and_times']=len(first)==len(second)==61 and all(
            a['frame']==b['frame']and a['time_s']==b['time_s']for a,b in zip(first,second))
        checks['exact_actual_kinematic_platen_trajectory']=all(a['upper_platen_center_m']==b['upper_platen_center_m']for a,b in zip(first,second))
        checks['actual_nodes_within_predeclared_tolerance']=bool(np.allclose(
            [f['positions_m']for f in first],[f['positions_m']for f in second],rtol=0,atol=2e-7))
        energy=[]
        for index,trace in enumerate((original,current)):
            values=[elastic_evidence(trace['rest_positions_m'],f['positions_m'],trace['tetrahedra'],
                trace['material']['young_pa'],trace['material']['poisson'])['energy_J']for f in trace['frames']]
            checks['independently_recomputed_energy:'+str(index)]=bool(np.allclose(values,[f['energy_J']for f in trace['frames']],rtol=1e-6,atol=1e-12))
            energy.append(values)
        checks['independent_elastic_energies_equivalent']=bool(np.allclose(energy[0],energy[1],rtol=1e-4,atol=1e-9))
        checks['all_cumulative_work_including_first_contact_equivalent']=bool(np.allclose(
            [f['external_platen_work_J']for f in first],[f['external_platen_work_J']for f in second],rtol=.005,atol=1e-7))
        checks['both_actual_platen_force_histories_equivalent']=all(np.allclose(
            [f[key]for f in first],[f[key]for f in second],rtol=.005,atol=.02)for key in('upper_reaction_N','lower_reaction_N'))
        checks['unchanged_numerical_physics_except_graph_grouping']=all(original['numerics'][k]==current['numerics'][k]for k in(
            'dt_s','iterations','substeps_per_frame','self_contact','per_vertex_contact_stiffness_N_per_m'))
        checks['bounded_graph_capture_declared']=current['numerics'].get('graph_capture_substeps')==2
    except (KeyError,TypeError,ValueError,IndexError):checks['well_formed_actual_replay_evidence']=False
    return dict(status='passed'if checks and all(checks.values())else'failed_checks',checks=checks,
        tolerances=dict(GRAPH_REPLAY_TOLERANCES),scientific_validity_inferred=False)


def trace_evidence(trace, parameters, substeps, iterations):
    """Independent nodal evidence and exact numerical/material configuration."""
    numerics = dict(dt_s=1/(60*substeps),iterations=iterations,substeps_per_frame=substeps,
                    self_contact=False,per_vertex_contact_stiffness_N_per_m=1e6,graph_capture_substeps=2)
    volume = math.prod(parameters['dimensions_m'])
    material = dict(young_pa=parameters['young_pa'],poisson=parameters['poisson'],density_kg_m3=parameters['mass_kg']/volume)
    if trace.get('numerics') != numerics or trace.get('material') != material or trace.get('specimen_id') != parameters['specimen_id']:
        raise ValueError('Trace numerical profile/material/specimen differs from its actual loaded job')
    rest=np.asarray(trace['rest_positions_m'],dtype=float);tets=np.asarray(trace['tetrahedra']);cells=parameters['cells']
    # The pinned Newton1.5.2 builder uses a parity-alternating five-tet cell.
    if rest.shape!=((cells+1)**3,3)or tets.shape!=(5*cells**3,4)or not np.isfinite(rest).all():
        raise ValueError('Actual solid mesh does not have the declared native grid resolution')
    if not np.allclose(np.ptp(rest,axis=0),parameters['dimensions_m'],rtol=1e-5,atol=1e-7):
        raise ValueError('Actual rest bounding dimensions differ from the loaded specimen')
    for axis,size in enumerate(parameters['dimensions_m']):
        levels=np.unique(rest[:,axis])
        if len(levels)!=cells+1 or not np.allclose(np.diff(levels),size/cells,rtol=1e-5,atol=1e-7):
            raise ValueError('Actual nodal coordinate levels differ from the declared structured grid')
    frames = trace['frames']
    if not isinstance(frames,list) or not frames or any(not finite(f.get('time_s')) for f in frames):
        raise ValueError('Actual finite nodal frames are required')
    if any(b['time_s'] <= a['time_s'] for a,b in zip(frames,frames[1:])):
        raise ValueError('Numerical trace time is not strictly ordered')
    evidence = [elastic_evidence(trace['rest_positions_m'],f['positions_m'],trace['tetrahedra'],parameters['young_pa'],parameters['poisson']) for f in frames]
    if not math.isclose(evidence[0]['rest_volume_m3'],volume,rel_tol=1e-5):
        raise ValueError('Actual rest tetrahedra do not occupy the declared loaded solid')
    for frame,value in zip(frames,evidence):
        if any(not math.isclose(frame[k],value[k],rel_tol=1e-10,abs_tol=1e-12)
               for k in ('energy_J','min_volume_ratio','max_volume_ratio','rest_volume_m3')):
            raise ValueError('Stored frame evidence differs from independently recomputed nodal physics')
    hold = [(f,e) for f,e in zip(frames,evidence) if .85 <= f['time_s'] <= 1.05]
    if not hold: raise ValueError('Actual trace has no declared hold window')
    result = dict(energy_J=float(np.mean([e['energy_J'] for _,e in hold])),
        reaction_N=float(np.mean([f['upper_reaction_N'][2] for f,_ in hold])),
        work_J=hold[-1][0]['external_platen_work_J'],minimum_J=min(e['min_volume_ratio'] for e in evidence),
        force_imbalance=max(abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/max(abs(f['upper_reaction_N'][2]),1e-12) for f,_ in hold))
    if any(not finite(v) for v in result.values()) or result['energy_J'] <= 0 or result['reaction_N'] <= 0:
        raise ValueError('Numerical evidence is nonfinite or lacks positive energy/reaction')
    result['work_energy_ratio'] = result['work_J']/result['energy_J']
    result['accepted'] = bool(.8 < result['work_energy_ratio'] < 1.2 and result['minimum_J'] > .1 and result['force_imbalance'] <= .05)
    return result


def profile_checks(profile, admission, record, network, events, root, folder, read, external_read):
    """Reopen every declared refinement, including failed coarse results."""
    checks = []
    def check(name,value): checks.append(dict(name=name,passed=bool(value)))
    expected_profile = dict(substeps=64,solver_iterations=96,contact_penalty=1e6)
    check('frozen_finest_profile_and_actual_factory_record_agree', all(profile.get(k)==v for k,v in expected_profile.items())
          and profile.get('runtime')==RUNTIME and record.get('qualified_numerical_profile')==profile)
    parameters = profile['physical_parameters']
    check('frozen_solid_material_discretization_and_physical_units', set(parameters)==set(PHYSICAL_PARAMETERS)
          and len(parameters['dimensions_m'])==3 and all(finite(v,positive=True) and .02<=v<=.08 for v in parameters['dimensions_m'])
          and finite(parameters['mass_kg'],positive=True) and .001<=parameters['mass_kg']<=.1
          and parameters['young_pa']==50000. and parameters['poisson']==.3 and parameters['max_strain']==.08
          and type(parameters['cells'])is int and parameters['cells']==5)
    material = network['spatial_instrument']['material']
    check('frozen_network_material_is_exact_qualified_material', material=={k:parameters[k] for k in ('young_pa','poisson','cells')}
          and admission['frozen_input_sha256'].get('numerical-profile.json')==hashlib.sha256((folder/'numerical-profile.json').read_bytes()).hexdigest())
    probe = (root/profile['probe']).resolve()
    if not probe.is_relative_to(root/'reports'): raise ValueError('Qualified numerical probe escaped reports')
    qualification = external_read(probe/'qualification.json'); numerical = external_read(probe/'admission.json')
    loaded = external_read(probe/'loaded-inputs.json'); jobs=loaded['inputs']
    check('probe_qualification_admission_and_original_loaded_input_bytes_pinned',
          hashlib.sha256((probe/'qualification.json').read_bytes()).hexdigest()==profile['qualification_sha256']
          and hashlib.sha256((probe/'admission.json').read_bytes()).hexdigest()==profile['admission_sha256']
          and hashlib.sha256((probe/'loaded-inputs.json').read_bytes()).hexdigest()==profile['input_batch_sha256']==numerical['input_batch_sha256'])
    acceptance=dict(provider_work_energy_ratio=[.8,1.2],max_hold_force_imbalance=.05,min_deformation_determinant=.1,
        finest_two_energy_relative_change_lt=.02,finest_two_reaction_relative_change_lt=.02,finest_two_work_relative_change_lt=.02)
    check('complete_seven_profile_sequence_and_unchanged_acceptance', numerical['profiles']==[dict(substeps=s,iterations=i)for s,i in PROFILE_SEQUENCE]
          and numerical['acceptance']==acceptance and numerical['fixed_contact_stiffness_N_per_m']==1e6
          and numerical['runtime']==loaded['runtime']==RUNTIME and qualification['status']=='passed'
          and qualification['sources_unchanged']is True and qualification['original_inputs_unchanged']is True
          and qualification['physical_model_changed']is False
          and [(r['substeps'],r['iterations'])for r in qualification['profiles']]==list(PROFILE_SEQUENCE))
    check('two_distinct_source_specimens_share_exact_frozen_physical_profile', len(jobs)==2
          and len({j['specimen_id']for j in jobs})==2
          and all(set(j)=={'specimen_id',*PHYSICAL_PARAMETERS}and{k:j[k]for k in PHYSICAL_PARAMETERS}==parameters for j in jobs))
    sources = numerical['source_sha256']
    expected_sources={'scripts/probe_native_solid_numerics_v3.py','labenv/owned_lease_command_v1.py',
        'labenv/spatial_process_refined_v2.py','labenv/spatial_process_kernels.py','labenv/spatial_fem.py','labenv/graph_replay_equivalence_v1.py',
        'labenv/gpu_lease.py','labenv/owned_command.py','labenv/owned_job_dependency.py'}
    check('probe_execution_sources_were_also_admitted_for_actual_model_run', set(sources)==expected_sources
          and qualification['source_sha256']==sources and all(admission['source_sha256'].get(k)==v for k,v in sources.items()))
    for name,sha in sources.items():
        current=(root/name).resolve(); copied=(probe/'sources'/name).resolve()
        if not current.is_relative_to(root)or not copied.is_relative_to(probe/'sources'):raise ValueError('Numerical source escaped its captured boundary')
        external_read(copied,raw=True)
        check('independent_probe_source:'+name, hashlib.sha256(current.read_bytes()).hexdigest()==hashlib.sha256(copied.read_bytes()).hexdigest()==sha)
    check('numerical_profiles_use_predeclared_isolated_owned_workers',numerical.get('execution_mode')==qualification.get('execution_mode')=='isolated_owned_worker_per_profile')
    check('bounded_graph_grouping_and_original_replay_tolerances_are_predeclared',numerical.get('graph_capture_substeps')==2
        and numerical.get('baseline_replay_tolerances')==GRAPH_REPLAY_TOLERANCES)
    lease_path=probe/'gpu-lease.json';lease=external_read(lease_path)
    expected_raw={str(lease_path.relative_to(root)):hashlib.sha256(lease_path.read_bytes()).hexdigest()}
    check('numerical_coordinator_lease_uses_actual_lab_gpu_lock',lease.get('path')==str(root/'reports/.lab-gpu-owner.lock')
          and type(lease.get('holder_pid'))is int and lease['holder_pid']>0)
    fine=[]
    for index,(substeps,iterations) in enumerate(PROFILE_SEQUENCE):
        directory=probe/f'substeps-{substeps:02d}-iterations-{iterations:02d}'; batch_path=directory/'batch.json'; batch=external_read(batch_path)
        row=qualification['profiles'][index];owner_path=probe/'owned-workers'/directory.name/'owner.json';owner=external_read(owner_path)
        owner_sha=hashlib.sha256(owner_path.read_bytes()).hexdigest();expected_raw[str(owner_path.relative_to(root))]=owner_sha
        command=[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',
            str(root/'scripts/probe_native_solid_numerics_v3.py'),'--worker','--output',str(probe),
            '--substeps',str(substeps),'--iterations',str(iterations)]
        check(f'profile-{index}:actual_clean_owned_worker_and_inherited_coordinator_lease',
            row.get('worker_clean_exit')is True and row.get('worker_receipt')==str(owner_path.relative_to(probe))
            and row.get('worker_sha256')==owner_sha and owner.get('command')==command
            and owner.get('status')=='exited'and owner.get('returncode')==0 and owner.get('stopped')is True
            and not owner.get('termination_signal')and not owner.get('interruption_signal')
            and type(owner.get('owned_pid'))is int and owner['owned_pid']>0
            and type(owner.get('owned_start_ticks'))is int and owner['owned_start_ticks']>0
            and owner.get('coordinator_pid')==lease['holder_pid']and owner.get('gpu_lease')==lease)
        expected_raw[str(batch_path.relative_to(root))]=hashlib.sha256(batch_path.read_bytes()).hexdigest()
        check(f'profile-{index}:actual_two_world_batch_inputs_runtime_numerics', batch.get('inputs')==jobs and batch.get('runtime')==RUNTIME
              and batch.get('world_count')==batch.get('newton_world_count')==2 and set(batch.get('world_ids',[]))=={0,1}
              and len(batch.get('results',[]))==2 and batch.get('numerical_profile')==dict(substeps_per_frame=substeps,solver_iterations=iterations,contact_penalty=1e6,physical_model_unchanged=True,graph_capture_substeps=2))
        batch_sources={Path(n).name:sources[n]for n in ('labenv/spatial_process_refined_v2.py','labenv/spatial_process_kernels.py','labenv/spatial_fem.py')}
        check(f'profile-{index}:actual_solver_kernel_FEM_source_inventory',batch.get('source_sha256')==batch_sources)
        for name,sha in batch_sources.items():
            path=directory/name;external_read(path,raw=True);expected_raw[str(path.relative_to(root))]=hashlib.sha256(path.read_bytes()).hexdigest()
            check(f'profile-{index}:source-'+name,expected_raw[str(path.relative_to(root))]==sha)
        rows=qualification['profiles'][index]['worlds'];actual_worlds=[]
        if len(rows)!=2:raise ValueError('Every refinement must retain both actual worlds')
        for world in range(2):
            result=batch['results'][world];path=directory/f'job-{world}/spatial-trace.json';trace=external_read(path)
            sha=hashlib.sha256(path.read_bytes()).hexdigest();expected_raw[str(path.relative_to(root))]=sha
            values=trace_evidence(trace,jobs[world],substeps,iterations);actual_worlds.append(values)
            check(f'profile-{index}-world-{world}:actual_trace_identity_and_independent_numerical_summary',
                  sha==result['trace_sha256']==rows[world]['trace_sha256'] and rows[world]['specimen_id']==result['specimen_id']==jobs[world]['specimen_id']
                  and all(math.isclose(values[k],rows[world][k],rel_tol=1e-10,abs_tol=1e-12)for k in values if k!='accepted')
                  and rows[world]['accepted']is values['accepted']
                  and math.isclose(result['elastic_strain_energy_J'],values['energy_J'],rel_tol=1e-10,abs_tol=1e-12)
                  and math.isclose(result['hold_reaction_N'],values['reaction_N'],rel_tol=1e-10,abs_tol=1e-12)
                  and result['external_platen_work_J']==values['work_J']
                  and result['provider']=='newton_spatial_neo_hookean_v1'and result['device']=='cuda:0'
                  and result['dimensions_m']==jobs[world]['dimensions_m']and result['max_strain']==jobs[world]['max_strain']
                  and result['particle_count']==len(trace['rest_positions_m'])and result['tetrahedron_count']==len(trace['tetrahedra']))
        if index>=5:fine.append(actual_worlds)
    baselines=numerical.get('baseline_traces',[]);replays=[]
    check('both_original_actual103_baseline_specimens_are_required',len(baselines)==2)
    for world,item in enumerate(baselines):
        expected_original=f'reports/native-furnished-solid-refinement-002/substeps-08-iterations-12/job-{world}/spatial-trace.json'
        expected_copy=f'baseline-traces/job-{world}.json'
        check(f'graph-baseline-{world}:original103_and_owned_copy_identity',item['original_path']==expected_original and item['copied_path']==expected_copy)
        original=(root/item['original_path']).resolve();copied=(probe/item['copied_path']).resolve()
        if not original.is_relative_to(root/'reports')or not copied.is_relative_to(probe/'baseline-traces'):raise ValueError('Baseline trace escaped its boundary')
        for path in(original,copied):
            raw=external_read(path,raw=True);sha=hashlib.sha256(raw).hexdigest();expected_raw[str(path.relative_to(root))]=sha
            check(f'graph-baseline-{world}:sha-'+str(path.relative_to(root)),sha==item['sha256'])
        check(f'graph-baseline-{world}:exact_original_and_owned_bytes',original.read_bytes()==copied.read_bytes())
        replay=graph_replay_evidence(json.loads(copied.read_bytes()),external_read(probe/'substeps-08-iterations-12'/f'job-{world}/spatial-trace.json'))
        replays.append(replay)
        check(f'graph-baseline-{world}:all_actual_trajectories_equivalent',replay['status']=='passed')
    check('complete_original_graph_replay_receipts_independently_recomputed',qualification.get('baseline_replay')==replays and len(replays)==2)
    check('all_raw_probe_artifacts_are_exactly_frozen_in_profile',profile['raw_artifact_sha256']==expected_raw and len(expected_raw)==54)
    check('both_finest_worlds_pass_and_all_three_observables_converge_within_two_percent', len(fine)==2 and all(
        fine[0][w]['accepted']and fine[1][w]['accepted']and all(abs(fine[0][w][k]/fine[1][w][k]-1)<.02 for k in ('energy_J','reaction_N','work_J'))for w in range(2)))
    submits=[e for e in events if e.get('outcome')=='assay_submitted']
    for index,job in enumerate(submits):
        actual=job['parameters'];check(f'fresh-job-{index}:exact_loaded_qualified_physical_profile',set(actual)=={'specimen_id',*PHYSICAL_PARAMETERS}
            and {k:actual[k]for k in PHYSICAL_PARAMETERS}==parameters)
    batches=[]
    for path in sorted((folder/'spatial-batches').glob('batch-*/batch.json')):
        batch=read(path);batches.append(batch)
        check('fresh_batch_runtime_and_selected_finest_numerics:'+str(path.relative_to(folder)),batch.get('runtime')==RUNTIME and batch.get('status')=='passed'
              and batch.get('numerical_profile')==dict(substeps_per_frame=64,solver_iterations=96,contact_penalty=1e6,physical_model_unchanged=True,graph_capture_substeps=2)
              and batch.get('world_count')==batch.get('newton_world_count')==1 and set(batch.get('world_ids',[]))=={0}
              and batch.get('source_sha256')=={Path(n).name:sources[n]for n in ('labenv/spatial_process_refined_v2.py','labenv/spatial_process_kernels.py','labenv/spatial_fem.py')})
        for name,sha in batch['source_sha256'].items():
            raw=read(path.parent/name,raw=True);check('fresh_batch_source:'+str(path.parent.name+'/'+name),hashlib.sha256(raw).hexdigest()==sha)
        for actual,result in zip(batch['inputs'],batch.get('results',[])):
            trace=read(Path(result['trace_artifact']));trace_evidence(trace,actual,64,96)
        check('fresh_batch_result_cardinality:'+path.parent.name,len(batch.get('inputs',[]))==len(batch.get('results',[]))==1)
    check('all_and_only_actual_submitted_jobs_have_fresh_profiled_batches',[j for b in batches for j in b['inputs']]==[e['parameters']for e in submits])
    return checks


def reward_assessment(events, network, actual_mass, epoch):
    """Independent terminal training utility; never used as the science score."""
    result=dict(reward_class=None,measurement_valid=None,archive_custody_qualified=None)
    terminal=[e for e in events if e.get('outcome')in('workflow_complete','stopped_unresolved')]
    if not terminal:return result
    accepts=[(i,e)for i,e in enumerate(events)if e.get('outcome')=='result_accepted']
    if terminal[-1]['outcome']=='stopped_unresolved'and not accepts:
        return {**result,'reward_class':'unresolved'}
    result.update(reward_class='invalid',measurement_valid=False,archive_custody_qualified=False)
    if len(accepts)!=1 or not finite(actual_mass,positive=True):return result
    ai,accept=accepts[0]
    masses=[(i,e)for i,e in enumerate(events[:ai])if e.get('outcome')=='mass']
    assays=[(i,e)for i,e in enumerate(events[:ai])if e.get('outcome')=='assay']
    measurement=False
    if masses and assays:
        mi,mass=masses[-1];ji,assay=assays[-1];value=assay['result']
        revision=sum(e.get('outcome')=='support_withdrawal_started'for e in events[:ai+1])
        jobs=[e for e in events[:ji]if e.get('outcome')=='assay_submitted'and e.get('job_id')==assay.get('job_id')]
        measurement=(all(e.get('world')==0 and e.get('epoch')==epoch for e in events)
            and finite(mass.get('mass_kg'),positive=True)and mass['mass_kg']==accept['mass_kg']and mass['revision']==accept['revision']==revision
            and not any(e.get('outcome')=='support_withdrawal_started'or e.get('action')=='weigh'for e in events[mi+1:ai+1])
            and abs(mass['mass_kg']/actual_mass-1)<=.05 and finite(value.get('elastic_strain_energy_J'),positive=True)
            and accept['energy_J']==value['elastic_strain_energy_J']and value.get('within_declared_domain')is True
            and len(jobs)==1 and math.isclose(jobs[0]['parameters']['mass_kg'],actual_mass,rel_tol=1e-6)
            and assay['job_id'].startswith(f'world-0-epoch-{epoch}-job-')
            and jobs[0]['parameters']['specimen_id']==value.get('specimen_id')==f'world-0-epoch-{epoch}-specimen'
            and not any(e.get('outcome')in('support_withdrawal_started','assay_submitted','spatial_loading_observation','spatial_process_started')or e.get('action')=='assay'for e in events[ji+1:ai+1]))
    archive=network['spatial_instrument']['archive_station'];target=next(s['sample_position_m']for s in network['stations']if s['id']==archive)
    deposits=[(i,e)for i,e in enumerate(events)if i>ai and e.get('outcome')=='verified_deposit'and e.get('station')==archive]
    complete=[i for i,e in enumerate(events)if e.get('outcome')=='workflow_complete']
    custody=False
    if len(deposits)==len(complete)==1 and deposits[0][0]<complete[0]:
        deposit=deposits[0][1]
        custody=(all(finite(deposit.get(k))and deposit[k]>=0 for k in ('error_m','finger_contact_N','support_force_N'))
            and math.dist(deposit['sample_position_m'],target)<=.01 and deposit['error_m']<=.01 and deposit['finger_contact_N']<=.001
            and .9*actual_mass*9.81<=deposit['support_force_N']<=1.1*actual_mass*9.81)
    result.update(measurement_valid=bool(measurement),archive_custody_qualified=bool(custody),reward_class='valid'if measurement and custody else'invalid')
    return result


def reward_checks(record, events, network, actual_mass, folder, raw_read):
    """Reconstruct costs/payout and each unchanged SDK return from raw JSONL."""
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    audit=record.get('training_reward_sdk_audit',{});artifact=audit.get('step_returns_artifact',{})
    path=(folder/artifact['path']).resolve()
    if not path.is_relative_to(folder):raise ValueError('Raw SDK reward returns escaped the run')
    raw=raw_read(path);rows=[json.loads(line)for line in raw.splitlines()]
    check('actual_reward_return_artifact_hash_count_and_single_manager_computation',bool(rows)
          and hashlib.sha256(raw).hexdigest()==artifact['sha256']and artifact['rows']==audit['steps']==record['training_reward_compute_count']==len(rows)
          and audit['all_actual_returns_match']is True and not record.get('training_reward_integrity_error')
          and record.get('training_reward_weights')==REWARD_WEIGHTS)
    before,after=record['body_readbacks']['before']['step'],record['body_readbacks']['after']['step']
    decimation=record['actual_decimation'];dt=record['environment_dt_s'];epoch=events[0]['epoch']
    check('all_actual_env_steps_have_one_undilated_reward_return',after-before==len(rows)*decimation
          and [r.get('step')for r in rows]==list(range(before+decimation,after+1,decimation)))
    total=0.;expected_total=0.;seen_attempts=0;paid=False;event_rows=[];last=None
    for index,item in enumerate(rows):
        step=item['step'];prefix=events[:next((i for i,e in enumerate(events)if e['step']>=step),len(events))]
        if not prefix:raise ValueError('A reward return predates its actual episode events')
        check(f'reward-step-{index}:exact_native_clock_world_and_computation',item.get('step_before')==step-decimation
            and item.get('compute_count_delta')==1 and item.get('active_before')==[True]
            and item.get('integrity_errors')==[]and len(item.get('rows',[]))==len(item.get('actual_rewards',[]))==1)
        row=item['rows'][0]
        assessment=reward_assessment(prefix,network,actual_mass,epoch)
        observed={k:row['terminal_assessment'].get(k)for k in ('reward_class','measurement_valid','archive_custody_qualified')}
        attempts=len({e['job_id']for e in prefix if e.get('outcome')=='assay_submitted'})
        terminal=assessment['reward_class']
        payout=REWARD_WEIGHTS[terminal]if terminal is not None and not paid else 0.
        if terminal is not None:paid=True
        components=dict(total=payout-.01*(attempts-seen_attempts)-.0001*dt,
            terminal=payout,assay_cost=-.01*(attempts-seen_attempts),time_cost=-.0001*dt,duplicate=False)
        actual=row['actual_returned_reward'];expected=row['expected_reward']
        check(f'reward-step-{index}:science_custody_resource_and_time_components_recomputed',
            row['world']==0 and row['epoch']==epoch and row['step']==step and row['dt_s']==dt
            and observed==assessment and set(row['components'])==set(components)
            and row['components']['duplicate']is False
            and all(finite(row['components'][k])and math.isclose(row['components'][k],v,rel_tol=1e-10,abs_tol=1e-12)for k,v in components.items()if k!='duplicate')
            and finite(expected)and math.isclose(expected,components['total'],rel_tol=1e-10,abs_tol=1e-12)
            and finite(actual)and math.isclose(actual,expected,rel_tol=1e-6,abs_tol=1e-9)
            and item['actual_rewards']==[actual])
        total+=actual;expected_total+=components['total'];seen_attempts=attempts
        if payout or components['assay_cost']:
            event_rows.append(dict(world=0,epoch=epoch,step=step,actual_returned_reward=actual,expected_reward=expected))
        last=row
    check('all_actual_SDK_returns_and_sparse_event_aggregates_recomputed',audit.get('world_totals')==[total]
          and audit.get('event_returns')==event_rows and math.isclose(total,expected_total,rel_tol=1e-6,abs_tol=1e-7))
    recorded_events=record.get('training_reward_events',[])
    check('no_omitted_or_repeated_training_reward_event',len(recorded_events)==len(event_rows)
          and all(r['world']==e['world']and r['epoch']==e['epoch']and r['step']==e['step']and r['expected_sdk_reward']==e['expected_reward']for r,e in zip(recorded_events,event_rows)))
    latest=record.get('training_reward_last',[])
    check('final_online_reward_receipt_matches_actual_return',len(latest)==1 and last is not None
          and latest[0]['world']==last['world']and latest[0]['epoch']==last['epoch']and latest[0]['step']==last['step']
          and latest[0]['components']==last['components']and latest[0]['terminal_assessment']==last['terminal_assessment']
          and latest[0]['dt_s']==last['dt_s']and latest[0]['expected_sdk_reward']==last['expected_reward']
          and math.isclose(latest[0]['raw_rate']*dt,last['expected_reward'],rel_tol=1e-10,abs_tol=1e-12))
    return checks


def prerequisite_checks(admission, profile, root, folder, read, external_read):
    """Bind the exact passed reference interface, not an arbitrary passed JSON."""
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    records=admission.get('prerequisites',[])
    check('one_exact_qualified_interactive_prerequisite_is_required',len(records)==1)
    merged={}
    controls=('integrations/arena/furnished_workflow_core_v2.py','integrations/arena/furnished_workflow_scene_v4.py',
        'integrations/arena/native_reward_terms_v1.py','labenv/native_reward_contract_v1.py',
        'labenv/native_spatial_profile_v1.py','labenv/spatial_process_refined_v2.py',
        'labenv/native_stop_contract_v1.py','integrations/arena/furnished_interactive_workflow_v3.py')
    for i,item in enumerate(records):
        path=(root/item['qualification']).resolve()
        if not path.is_relative_to(root/'reports')or path.name!='qualification.json':raise ValueError('Exact owned prerequisite receipt required')
        parent=path.parent;result=external_read(path);prior=external_read(parent/'admission.json');execution=external_read(parent/'execution.json')
        check(f'prerequisite-{i}:specific_interface_full_workflow_and_reward_gates_passed',item.get('required_flag')=='native_interactive_skills_qualified'
            and item.get('configuration_entrypoint')=='integrations/arena/furnished_interactive_workflow_v3.py'
            and result.get('status')=='passed'and result.get('native_interactive_skills_qualified')is True
            and result.get('native_complete_bounded_workflow_qualified')is True
            and result.get('actual_native_training_reward_returns_qualified')is True
            and bool(result.get('checks'))and all(r.get('passed')is True for r in result['checks']))
        check(f'prerequisite-{i}:current_configuration_exact_profile_and_actual_repeated_execution',prior.get('configuration_entrypoint')==item['configuration_entrypoint']
            and prior.get('numerical_profile')==execution.get('qualified_numerical_profile')==profile
            and execution.get('status')=='completed'and prior.get('num_envs')==execution.get('num_envs')==2
            and prior.get('episodes_per_world')==2 and len(execution.get('completed_episodes',[]))==4
            and execution.get('metrics',{}).get('num_episodes')==4)
        copies=item['frozen_copy_sha256'];expected_copies={f'prerequisites/{i:02d}/{name}'for name in ('qualification.json','admission.json','execution.json','numerical-profile.json')}
        check(f'prerequisite-{i}:all_exact_owned_frozen_copies_declared',set(copies)==expected_copies
            and all(admission['frozen_input_sha256'].get(k)==v for k,v in copies.items()))
        for name,sha in copies.items():
            copied=(folder/name).resolve();original=parent/Path(name).name
            if not copied.is_relative_to(folder):raise ValueError('Copied prerequisite escaped the owned output')
            raw=read(copied,raw=True);source=external_read(original,raw=True)
            check('prerequisite_copy:'+name,raw==source and hashlib.sha256(raw).hexdigest()==sha)
        expected={str(path.relative_to(root)):hashlib.sha256(path.read_bytes()).hexdigest()}
        sources=prior.get('source_sha256',{})
        check(f'prerequisite-{i}:all_current_shared_control_and_stop_sources_match',all(k in sources and sources[k]==admission['source_sha256'].get(k)for k in controls))
        for name,sha in sources.items():
            current=(root/name).resolve();copied=(parent/'sources'/name).resolve()
            if not current.is_relative_to(root)or not copied.is_relative_to(parent/'sources'):raise ValueError('Prior source escaped its boundary')
            raw=external_read(copied,raw=True);current_raw=external_read(current,raw=True)
            check('prerequisite_source:'+name,hashlib.sha256(raw).hexdigest()==hashlib.sha256(current_raw).hexdigest()==sha)
            expected[str(current.relative_to(root))]=sha;expected[str(copied.relative_to(root))]=sha
        check(f'prerequisite-{i}:actual_imported_sdk_identity',checks_pass(sdk_checks(prior,execution))and prior['sdk_sha256']==admission['sdk_sha256'])
        for name,sha in prior['sdk_sha256'].items():
            current=(root/name).resolve();copied=(parent/'sdk'/name).resolve()
            if not current.is_relative_to(root)or not copied.is_relative_to(parent/'sdk'):raise ValueError('Prior SDK escaped its boundary')
            check('prerequisite_sdk:'+name,hashlib.sha256(external_read(current,raw=True)).hexdigest()==hashlib.sha256(external_read(copied,raw=True)).hexdigest()==sha)
            expected[str(current.relative_to(root))]=sha;expected[str(copied.relative_to(root))]=sha
        mandatory={'admission.json','execution.json','worker/owner.json','network.json','trajectories.json','numerical-profile.json'}
        check(f'prerequisite-{i}:actual_evidence_paths_are_not_optional',mandatory.issubset(result.get('input_sha256',{}))
            and 'numerical-profile.json'in prior.get('frozen_input_sha256',{}))
        for mapping in (result['input_sha256'],prior['frozen_input_sha256']):
            for name,sha in mapping.items():
                evidence=(parent/name).resolve()
                if not evidence.is_relative_to(parent):raise ValueError('Prior input escaped its owned output')
                raw=external_read(evidence,raw=True);expected[str(evidence.relative_to(root))]=sha
                check('prerequisite_input:'+str(evidence.relative_to(root)),hashlib.sha256(raw).hexdigest()==sha)
        for name,sha in prior.get('external_input_sha256',{}).items():
            evidence=(root/name).resolve();raw=external_read(evidence,raw=True);expected[name]=sha
            check('prerequisite_transitive:'+name,hashlib.sha256(raw).hexdigest()==sha)
        check(f'prerequisite-{i}:complete_transitive_external_evidence_manifest',item['external_input_sha256']==expected)
        for name,sha in expected.items():
            if name in merged and merged[name]!=sha:raise ValueError('Conflicting prerequisite evidence identity')
            merged[name]=sha
    check('admission_external_inputs_bind_exact_prerequisite_union',admission.get('external_input_sha256')==merged)
    return checks


def assay_checks(events, record, network, actual_mass, folder, read):
    checks = []
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    jobs = [e for e in events if e.get('outcome') == 'assay_submitted']; results = [e for e in events if e.get('outcome') == 'assay']
    check('all_actual_jobs_finish_once_without_cross_world_or_epoch_reuse', len(jobs) == len(results)
          and len({e['job_id'] for e in jobs}) == len(jobs) and {e['job_id'] for e in jobs} == {e['job_id'] for e in results})
    for index, job in enumerate(jobs):
        prefix = f'assay-{index}:'; result_event = next(e for e in results if e['job_id'] == job['job_id']); result = result_event['result']; parameters = job['parameters']
        before = events[:events.index(job)]; after = events[events.index(job)+1:events.index(result_event)+1]
        load = next(e for e in reversed(before) if e.get('outcome') == 'spatial_loading_observation')
        closed = next(e for e in reversed(before) if e.get('outcome') == 'compression_guard_closed')
        opened = next(e for e in after if e.get('outcome') == 'compression_guard_opened')
        check(prefix+'own_epoch_fresh_loaded_device_job', job['job_id'].startswith(f'world-0-epoch-{job["epoch"]}-job-')
              and parameters['specimen_id'] == result['specimen_id'] == f'world-0-epoch-{job["epoch"]}-specimen'
              and parameters['mass_kg'] == load['body_mass_kg'] == actual_mass and parameters['dimensions_m'] == load['dimensions_m'] == result['dimensions_m']
              and parameters['max_strain'] == result['max_strain'] == .08 and result['provider'] == 'newton_spatial_neo_hookean_v1' and result['device'] == 'cuda:0')
        check(prefix+'physical_guard_cycle_bound_to_loading_and_completion', load['step'] < closed['step'] < job['step'] < opened['step'] <= result_event['step']
              and abs(closed['guard_z_m']-network['compression_guard']['closed_z_m']) < .001
              and abs(opened['guard_z_m']-network['compression_guard']['open_z_m']) < .001)
        path = Path(result['trace_artifact']).resolve(); trace = read(path)
        check(prefix+'actual_owned_trace_bytes_match_device_result', path.is_relative_to(folder)
              and hashlib.sha256(path.read_bytes()).hexdigest() == result['trace_sha256']
              and trace['specimen_id'] == parameters['specimen_id'] and trace['material']['young_pa'] == parameters['young_pa'] and trace['material']['poisson'] == parameters['poisson'])
        evidence = [elastic_evidence(trace['rest_positions_m'], f['positions_m'], trace['tetrahedra'], parameters['young_pa'], parameters['poisson']) for f in trace['frames']]
        hold = [(f, e) for f, e in zip(trace['frames'], evidence) if .85 <= f['time_s'] <= 1.05]
        energy = float(np.mean([e['energy_J'] for _, e in hold])) if hold else float('nan')
        work = hold[-1][0]['external_platen_work_J'] if hold else float('nan')
        balance = max((abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/max(abs(f['upper_reaction_N'][2]), 1e-12) for f, _ in hold), default=float('inf'))
        valid = bool(finite(energy, positive=True) and all(e['min_volume_ratio'] > .1 for e in evidence) and .8 < work/energy < 1.2 and balance <= .05)
        check(prefix+'independent_mesh_energy_volume_and_unchanged_work_balance_limits', valid and result['within_declared_domain'] is True
              and math.isclose(energy, result['elastic_strain_energy_J'], rel_tol=1e-6) and work == result['external_platen_work_J']
              and all(math.isclose(e['energy_J'], f['energy_J'], rel_tol=1e-6, abs_tol=1e-12)
                      and math.isclose(e['min_volume_ratio'], f['min_volume_ratio'], rel_tol=1e-6) for f, e in zip(trace['frames'], evidence)))
        readbacks = [r for r in record.get('material_readbacks', []) if r['world'] == 0 and r['job_id'] == job['job_id']]
        check(prefix+'six_unique_actual_native_mesh_and_actuator_readbacks', sorted(r['frame'] for r in readbacks) == [0,21,27,32,48,60])
        station = next(s for s in network['stations'] if s['id'] == network['spatial_instrument']['station']); cfg = network['spatial_instrument']
        for capture in readbacks:
            path = (folder/capture['path']).resolve(); data = read(path); frame = trace['frames'][capture['frame']]
            points = np.asarray(frame['positions_m']) + [station['sample_position_m'][0], station['sample_position_m'][1], cfg['lower_surface_z_m']]
            markers = [e for e in events if e.get('outcome') == 'spatial_mesh_applied' and e['job_id'] == job['job_id'] and e['frame'] == capture['frame']]
            check(prefix+f'frame-{capture["frame"]}:actual_nodes_and_actuator_applied', hashlib.sha256(path.read_bytes()).hexdigest() == capture['sha256']
                  and data['world'] == 0 and data['job_id'] == job['job_id'] and data['frame'] == capture['frame']
                  and len(markers) == 1 and markers[0]['trace_sha256'] == result['trace_sha256']
                  and capture['observed_step'] == data['observed_step'] and data['observed_step'] >= markers[0]['step']
                  and np.allclose(points, data['points_m'], atol=1e-6, rtol=0)
                  and abs(data['crosshead_pose_m_xyzw'][2]-(cfg['lower_surface_z_m']+frame['upper_platen_center_m'][2]-cfg['upper_offset_z_m'])) < .001)
    check('no_readbacks_from_unrequested_jobs', all(r['job_id'] in {e['job_id'] for e in jobs} and r['world'] == 0 for r in record.get('material_readbacks', [])))
    return checks


def audit(folder, root, token_folder=None):
    folder, root = Path(folder).resolve(), Path(root).resolve()
    checks = []; inputs = {}; external_inputs = {}; error = None; outcome = 'unverified'; record = {}; actor = {}; categories = {}
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def read(path,raw=False):
        path = Path(path).resolve()
        if not path.is_relative_to(folder): raise ValueError('Native scientist evidence escaped its owned report')
        data = path.read_bytes(); inputs[str(path.relative_to(folder))] = hashlib.sha256(data).hexdigest(); return data if raw else json.loads(data)
    def raw_read(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Native scientist evidence escaped its report')
        raw=path.read_bytes();inputs[str(path.relative_to(folder))]=hashlib.sha256(raw).hexdigest();return raw
    def external_read(path,raw=False):
        path=Path(path).resolve()
        if not path.is_relative_to(root/'reports'):raise ValueError('Qualified numerical evidence escaped reports')
        data=path.read_bytes();external_inputs[str(path.relative_to(root))]=hashlib.sha256(data).hexdigest()
        return data if raw else json.loads(data)
    try:
        admission, record, network, actor = (read(folder/name) for name in ('admission.json','execution.json','network.json','actor.json'))
        check('declared_one_world_one_episode_no_reference_scientific_sequence', admission['schema_version'] == 'native-model-scientific-workflow-2'
              and admission['num_envs'] == admission['episodes_per_world'] == record['num_envs'] == 1 and admission['model_actor'] is True
              and admission['reference_scientific_sequence_used'] is False and admission['max_decisions'] == 14 and admission['max_tokens_per_decision'] == 64
              and read(folder/'task.json') == TASK)
        worker_entry = admission.get('worker_entrypoint', 'integrations/arena/qualify_native_scientist_v2.py')
        policy_entry = admission.get('policy_entrypoint', 'integrations/arena/native_scientist_policy_v2.py')
        configuration_entry=admission.get('configuration_entrypoint')
        required = {'labenv/__init__.py','labenv/environment.py','labenv/scenario.py', 'labenv/native_scientist_actor_v1.py',
            policy_entry,'integrations/arena/native_scientist_audit_v2.py',worker_entry,
            'labenv/native_spatial_profile_v1.py','labenv/native_reward_contract_v1.py','integrations/arena/native_reward_terms_v1.py',
            'labenv/native_stop_contract_v1.py',configuration_entry}
        check('admission_fixed_inventory_contains_execution_assessor_package_initializers_and_native_registry', required.issubset(admission['source_sha256'])
              and set(admission['native_source_registry']).issubset(admission['source_sha256']))
        for group, copies in (('source_sha256','sources'),('sdk_sha256','sdk')):
            for name, sha in admission[group].items():
                path = (root/name).resolve(); copied = (folder/copies/name).resolve()
                if not path.is_relative_to(root) or not copied.is_relative_to(folder/copies): raise ValueError('Captured source path escaped its boundary')
                raw = copied.read_bytes(); inputs[str(copied.relative_to(folder))] = hashlib.sha256(raw).hexdigest()
                check('captured_and_current_'+name, hashlib.sha256(raw).hexdigest() == hashlib.sha256(path.read_bytes()).hexdigest() == sha)
        checks.extend(sdk_checks(admission, record))
        for name, sha in admission['frozen_input_sha256'].items():
            path = (folder/name).resolve()
            if not path.is_relative_to(folder): raise ValueError('Frozen input path escaped')
            raw = path.read_bytes(); inputs[str(path.relative_to(folder))] = hashlib.sha256(raw).hexdigest(); check('frozen_input_'+name, inputs[str(path.relative_to(folder))] == sha)
        worker = read(folder/'worker/owner.json')
        check('owned_native_worker_unsignalled_zero_exit', worker.get('status') == 'exited' and worker.get('returncode') == 0
              and worker.get('stopped') is True and not worker.get('termination_signal') and not worker.get('interruption_signal') and not worker.get('forced_kill'))
        command = worker['command']; entry = str(root/worker_entry)
        profile=read(folder/'numerical-profile.json')
        check('exact_native_worker_entrypoint_owned_output_and_service', len(command) == 12 and command[1:5] == ['-X','faulthandler','-u',entry]
              and command[5:8] == ['--worker','--output',str(folder)] and command[8] == '--model-service'
              and Path(command[9]).resolve().is_relative_to(root/'reports')
              and command[10:]==['--profile-probe',str((root/profile['probe']).resolve())])
        check('upstream_native_manager_actions_and_decision_held_clock', record.get('environment_class') == 'IsaacLabArenaManagerBasedRLEnv'
              and record.get('action_terms') == ['laboratory'] and record.get('physics_stepper') == 'upstream_ManagerBasedRLEnv.step_only'
              and record.get('clock_policy') == admission['clock_policy'] == 'decision_boundary_hold'
              and record.get('actual_decimation') == 8 and record.get('physics_dt_s') == 1/240
              and record.get('environment_dt_s') == 8/240
              and record.get('cached_result_replay_used') is False and record.get('status') in ('completed','unresolved_budget','unresolved_stale_reply','model_error'))
        bodies, mass = body_checks(record); checks.extend(bodies)
        episodes = record.get('completed_episodes', [])
        check('at_most_one_actual_terminal_episode', len(episodes) <= 1)
        episode = episodes[0] if episodes else None
        world = episode if episode else record['worlds'][0]; events = world['events']
        check('actual_single_world_event_evidence', world['id'] == 0 and len(record['worlds']) == 1)
        extra = actor_checks(actor, events, record.get('scientific_actions', []), network, execution_status=record['status']); checks.extend(extra); categories['actor'] = checks_pass(extra)
        physical, outcome = physical_checks(events, network, mass, episode); checks.extend(physical); categories['physical'] = checks_pass(physical)
        extra = assay_checks(events, record, network, mass, folder, read); checks.extend(extra); categories['assay'] = checks_pass(extra)
        check('declared_profile_reward_and_explicit_configuration_are_frozen', admission.get('numerical_profile')==profile
              and admission.get('training_reward_enabled')is True and admission.get('expected_decimation')==8
              and admission.get('expected_physics_dt_s')==1/240
              and configuration_entry=='integrations/arena/furnished_interactive_workflow_v3.py')
        extra=profile_checks(profile,admission,record,network,events,root,folder,read,external_read)
        checks.extend(extra);categories['profile']=checks_pass(extra)
        extra=prerequisite_checks(admission,profile,root,folder,read,external_read)
        checks.extend(extra);categories['prerequisites']=checks_pass(extra)
        import importlib.metadata
        check('actual_assessor_Newton_and_Warp_runtime_match_qualified_profile',
              {name:importlib.metadata.version(name)for name in ('newton','warp-lang')}==RUNTIME)
        reward_present=any(key.startswith('training_reward')for key in record)
        check('declared_training_reward_integration_has_actual_return_evidence',reward_present)
        if reward_present:
            extra=reward_checks(record,events,network,mass,folder,raw_read)
            checks.extend(extra);categories['rewards']=checks_pass(extra)
        complete = outcome in ('valid_archive','invalid_science','unresolved_agent')
        check('terminal_status_metrics_and_physical_episode_agree', (record['status'] == 'completed') == complete
              and (len(episodes) == 1) == complete and (not complete or record.get('metrics',{}).get('num_episodes') == 1)
              and (complete or record.get('metrics') == {}))
        if complete:
            check('native_success_metric_separate_from_operational_completion', record['metrics'].get('success_rate') == (1. if outcome == 'valid_archive' else 0.))
        elif record['status'] in ('unresolved_budget','unresolved_stale_reply','model_error'):
            outcome = record['status']
        contacts = record.get('peak_workstation_contact_N', [])
        check('all_actual_robot_workstation_contacts_within_one_newton', len(contacts) == 1 and all(finite(v) and 0 <= v <= 1 for v in contacts))
        frames = read(folder/'trajectories.json')
        check('actual_pose_records_monotonic_grounded_when_physics_advanced', isinstance(frames,list)
              and all(type(f['step']) is int and len(f['robot_root_pose_m_xyzw']) == 1 and .12 < f['robot_root_pose_m_xyzw'][0][2] < .25 for f in frames)
              and all(b['step'] > a['step'] for a,b in zip(frames,frames[1:]))
              and (record.get('steps',0) < 240 or bool(frames)))
        registration = record.get('native_scene_registration', {})
        check('native_room_contacts_and_kinematic_actuators_registered',
              set(registration.get('monitored_body_sensor_names', [])) == {f'obstacle_contact_{i}' for i in range(19)}
              and len(registration.get('monitored_robot_bodies', [])) == 19 and registration.get('monitored_contact_partners') == network['contact_partners']
              and {(b['world'],b['entity']) for b in registration.get('actuator_bodies', [])} == {(0,'compression_crosshead'),(0,'compression_guard')}
              and all(b['kinematic_rigid_body'] is True for b in registration.get('actuator_bodies', [])))
        from pxr import Usd, UsdPhysics
        template = folder/'manager-room.usdc'; inputs['manager-room.usdc'] = hashlib.sha256(template.read_bytes()).hexdigest(); stage = Usd.Stage.Open(str(template))
        check('actual_derived_template_hash_joints_and_operational_actuators', inputs['manager-room.usdc'] == record['manager_room_sha256']
              and all(stage.GetPrimAtPath(target).IsValid() for prim in stage.Traverse() if prim.IsA(UsdPhysics.Joint)
                  for relation in (UsdPhysics.Joint(prim).GetBody0Rel(),UsdPhysics.Joint(prim).GetBody1Rel()) for target in relation.GetTargets())
              and all(stage.GetPrimAtPath('/World/'+name).HasAPI(UsdPhysics.RigidBodyAPI)
                  and UsdPhysics.RigidBodyAPI(stage.GetPrimAtPath('/World/'+name)).GetKinematicEnabledAttr().Get() is True for name in ('CompressionCrosshead','CompressionGuard')))
        check('actual_scene_adjustment_receipt_bound', read(folder/'scene-adjustments.json') == record['scene_adjustments'])
        for name in ('runtime.json','ready-proof.json','preparation.json'):
            check('same_admitted_model_metadata_'+name, (folder/'model-wire'/name).read_bytes() == (folder/'model-service'/name).read_bytes())
        runtime = read(folder/'model-wire/runtime.json')
        wire = audit_wire(folder/'model-wire', actor['calls'], model=runtime['model'], revision=runtime['revision'])
        check('actual_native_transport_complete_call_evidence', wire['execution_integrity_passed'])
        for name, sha in wire['input_sha256'].items():
            read(folder/'model-wire'/name); check('exact_wire_'+name, inputs['model-wire/'+name] == sha)
        for name, sha in {**runtime['source_sha256'], **runtime['libraries']}.items():
            path = (root/name).resolve()
            if not path.is_relative_to(root): raise ValueError('Native model source/library escaped root')
            check('actual_model_source_or_library_'+name, hashlib.sha256(path.read_bytes()).hexdigest() == sha)
        if token_folder is None:
            check('independent_all_call_actual_token_decoding_present', False)
        else:
            extra = token_checks(folder, root, token_folder, actor, read); checks.extend(extra); categories['tokens'] = checks_pass(extra)
    except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError, ZeroDivisionError, StopIteration, ImportError) as exc:
        error = repr(exc); check('complete_independent_actual_native_evidence', False)
    passed = checks_pass(checks)
    valid = passed and outcome == 'valid_archive'
    return dict(schema_version='native-scientist-independent-audit-2', status='passed' if passed else 'not_qualified', outcome=outcome,
        execution_integrity_passed=passed, native_actual_model_interface_qualified=passed,
        native_complete_bounded_workflow_qualified=valid, scientifically_valid_conclusion_qualified=valid,
        operational_archive_completed=passed and outcome in ('valid_archive','invalid_science'),
        scientifically_invalid_archive=passed and outcome == 'invalid_science',
        token_text_integrity_passed=passed and categories.get('tokens',False),
        qualified_refined_numerical_profile_bound=passed and categories.get('profile',False),
        qualified_reference_interface_prerequisite_bound=passed and categories.get('prerequisites',False),
        actual_reward_manager_returns_verified=passed and categories.get('rewards',False),
        worker_lifetime_qualified=passed, terminal_supervisor_qualified=False,
        learned_control=False, empirical_fidelity=False, general_manipulation_qualified=False,
        realtime_autonomy_qualified=False, comparative_agent_benefit_established=False, discovery_established=False,
        model_generation_authentication_qualified=False, checks=checks, input_sha256=inputs, error=error,
        actual_model_calls=len(actor.get('calls',[])), actual_decisions=len(actor.get('decisions',[])),
        physical_simulation_steps=record.get('steps'), wall_inference_seconds=sum(r.get('wall_seconds',0) for r in actor.get('decisions',[])),
        external_input_sha256=external_inputs,
        independent_assessor_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), scope=__doc__)
