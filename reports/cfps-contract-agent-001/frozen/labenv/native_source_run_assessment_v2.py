"""Independent single-world source prefixes and actual model skill delivery.

Scientific invalidity and deliberate abstention are outcomes, not fabricated
success. No online source evaluator or public-projection implementation is used.
Native/model execution is established only by the separate provenance wrapper.
"""
from copy import deepcopy
import hashlib
import json
import math
from .native_source_episode_assessment_v1 import (
    DOMAIN, KIND, require, finite, same, acquired_mass, source_observation, assess_episode)
from .scientific_skill_actor_v2 import SYSTEM, source_contract, source_skill_menu


def json_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def assess_prefix(world, network, specimen, folder, root, capture, *, completed_episode=None):
    """Validate actual completed skills without inventing acceptance or archive."""
    events = world['events']; identity, epoch = world['id'], world['epoch']
    require(identity == 0 and type(identity) is int and type(epoch) is int and epoch >= 1
        and isinstance(events, list) and events, 'One actual world/epoch event prefix required')
    require(all(e.get('world') == identity and e.get('epoch') == epoch and type(e.get('step')) is int and e['step'] >= 0 for e in events)
        and all(a['step'] <= b['step'] for a, b in zip(events, events[1:])), 'Prefix world/epoch/clock changed')
    positions = lambda kind: [i for i, e in enumerate(events) if e.get('outcome') == kind]
    grasps, lifts, deposits = [positions(k) for k in ('bilateral_grasp', 'lift_verified', 'verified_deposit')]
    require(len(grasps) == len(lifts) == len(deposits), 'Released decision prefix retained an incomplete custody skill')
    prior = -1
    for gi, li, di in zip(grasps, lifts, deposits):
        g, l, d = events[gi], events[li], events[di]
        require(prior < gi < li < di and len(g['finger_forces_N']) == 2
            and all(finite(v) and v >= .01 for v in g['finger_forces_N'])
            and finite(l.get('measured_lift_m')) and l['measured_lift_m'] >= .07
            and finite(d.get('error_m')) and 0 <= d['error_m'] <= .01
            and finite(d.get('support_force_N')) and d['support_force_N'] >= .005
            and finite(d.get('finger_contact_N')) and 0 <= d['finger_contact_N'] <= .001,
            'Prefix custody skill failed actual bilateral grasp/lift/released deposit')
        station = next(s for s in network['stations'] if s['id'] == d['station'])
        require(math.dist(d['sample_position_m'], station['sample_position_m']) <= .01, 'Prefix deposit missed its named workstation')
        prior = di
    def custody_before(index):
        previous = [i for i in deposits if i < index]
        return events[previous[-1]]['station'] if previous else None
    balance, compression = network['transfer']['destination'], network['spatial_instrument']['station']
    acquired = []
    for index in positions('mass'):
        event = events[index]; measured = acquired_mass(event)
        require(custody_before(index) == balance, 'Prefix balance observation lacks released balance custody')
        target = next(s['sample_position_m'] for s in network['stations'] if s['id'] == balance)
        require(all(math.dist(s['position_m'], target) <= .01 for s in event['acquisition_inputs'][-15:]), 'Prefix balance window left its station')
        acquired.append(dict(**measured, step=event['step'], revision=event['revision']))
    revision = 0
    for event in events:
        outcome = event.get('outcome')
        if outcome == 'support_withdrawal_started': revision += 1
        if outcome in ('mass', 'support_observation', 'support_withdrawal_started', 'support_withdrawal_completed', 'support_withdrawal_no_effect', 'result_accepted'):
            require(event.get('revision') == revision, 'Prefix support/currentness revision changed')
        if outcome in ('support_withdrawal_started', 'support_withdrawal_no_effect'):
            require(event.get('contract') == 'native-support-absolute-1' and event.get('travel_m') == .03, 'Prefix support actuator contract changed')
            initial, start, target = (event[k] for k in ('episode_initial_pose_m_xyzw', 'start_pose_m_xyzw', 'target_pose_m_xyzw'))
            require(all(isinstance(p, list) and len(p) == 7 and all(finite(v) for v in p) for p in (initial, start, target)), 'Actual support actuator poses required')
            expected = list(initial); expected[2] -= .03
            require(math.dist(target, expected) <= 1e-10 and math.dist(start[:2], initial[:2]) <= 1e-5
                and target[2]-1e-5 <= start[2] <= initial[2]+1e-5
                and abs(sum(v*v for v in initial[3:])-1.) <= 1e-4
                and min(math.dist(start[3:], initial[3:]), math.dist(start[3:], [-v for v in initial[3:]])) <= 1e-5,
                'Prefix support absolute target or calibrated axis changed')
            if outcome == 'support_withdrawal_no_effect':
                require(event.get('status') == 'no_effect' and event.get('invalidates_measurements') is False and abs(start[2]-target[2]) <= 1e-5, 'No-effect action fabricated freshness')
            else:
                endings = [e for e in events if e.get('outcome') == 'support_withdrawal_completed' and e.get('revision') == revision]
                require(event.get('status') == 'motion_required' and event.get('invalidates_measurements') is True
                    and abs(start[2]-target[2]) > 1e-5 and len(endings) == 1 and endings[0]['step'] >= event['step']+240,
                    'Prefix support intervention did not complete its actual motion')
                observed = endings[0]['observed_pose_m_xyzw']
                require(math.dist(observed[:3], target[:3]) <= 1e-5
                    and min(math.dist(observed[3:], target[3:]), math.dist(observed[3:], [-v for v in target[3:]])) <= 1e-5,
                    'Prefix support endpoint contradicts its absolute target')
    submissions, results = positions('assay_submitted'), positions('assay')
    require(len(submissions) == len(results), 'Prefix contains an unfinished source retrieval')
    retrieved = []; jobs = set()
    for index in results:
        event = events[index]; job = event['job_id']
        submitted = [i for i in submissions if events[i].get('job_id') == job]
        require(job not in jobs and len(submitted) == 1 and submitted[0] < index, 'Source retrieval namespace/submission changed')
        si = submitted[0]; request = events[si]
        require(custody_before(si) == custody_before(index) == compression
            and request.get('parameters') == event['result'].get('acquisition_parameters')
            and request.get('measurement_kind') == KIND and request.get('source_kind') == 'recorded_data', 'Prefix source retrieval lost actual loaded custody or domain')
        source = source_observation(event['result'], specimen, identity, epoch, job, folder, root, capture)
        closed = [i for i in positions('recorded_guard_closed') if si-2 <= i < si]
        opened = [i for i in positions('recorded_guard_opened') if si < i < index and events[i].get('job_id') == job]
        observed = [i for i in positions('recorded_source_result_observed') if si < i < index and events[i].get('job_id') == job]
        loads = [i for i in positions('recorded_loading_observation') if i < si and not any(e.get('outcome') == 'assay_submitted' for e in events[i:si])]
        require(len(closed) == len(opened) == len(observed) == 1 and loads, 'Prefix guard/result/open acquisition chronology incomplete')
        li, cl, op = loads[-1], events[closed[0]], events[opened[0]]
        require(li < closed[0] < si < observed[0] < opened[0] < index
            and cl['step'] >= events[li]['step']+480 and op['step'] >= events[observed[0]]['step']+480,
            'Prefix source guard timing changed')
        loading = events[li]
        require(loading.get('robot_clear') is True and finite(loading.get('pad_contact_N')) and loading['pad_contact_N'] >= .005
            and finite(loading.get('finger_contact_N')) and loading['finger_contact_N'] <= .001
            and finite(loading.get('position_error_m')) and loading['position_error_m'] <= .01,
            'Prefix source loading interlock failed')
        same(cl['guard_pose_m_xyzw'][2], network['compression_guard']['closed_z_m'], 'Prefix guard did not close', rtol=0, atol=.001)
        same(op['guard_pose_m_xyzw'][2], network['compression_guard']['open_z_m'], 'Prefix guard did not open', rtol=0, atol=.001)
        same(cl['crosshead_pose_m_xyzw'][2], network['spatial_instrument']['open_crosshead_z_m'], 'Prefix crosshead not retracted', rtol=0, atol=.001)
        require(cl.get('phase') == 'guard_closed' and op.get('phase') == 'guard_open' and op.get('job_id') == job, 'Prefix guard phase/job changed')
        jobs.add(job); retrieved.append(source)
    if positions('result_accepted'):
        require(completed_episode is not None and completed_episode == world, 'An accepted result requires its actual completed archive episode')
        value = assess_episode(world, network, specimen, folder, root, capture)
        return dict(**value, outcome='valid_archive' if value['scientifically_valid'] else 'invalid_science', archive_verified=True)
    require(not positions('workflow_complete'), 'Completion cannot be invented without actual scientific acceptance')
    stopped = positions('stopped_unresolved')
    if stopped:
        require(len(stopped) == 1 and stopped[0] == len(events)-1 and completed_episode == world
            and world.get('completed_step') == events[stopped[0]]['step'] and world.get('operational_success') is False
            and world.get('terminal_evaluation') == dict(status='unresolved', scientifically_valid=None), 'Explicit abstention terminal evidence changed')
    else:
        require(completed_episode is None, 'An open scientific prefix cannot count as a completed episode')
    return dict(world=identity, epoch=epoch, outcome='unresolved_agent' if stopped else 'open_prefix',
        scientifically_valid=None, operational_success=False, archive_verified=False,
        mass_acquisitions=acquired, source_retrievals=retrieved, custody_transfers=len(deposits), new_material_response=False)


def reconstructed_public(events, prior_deliveries, network, epoch):
    state = dict(ready=True, running=False, done=False, awaiting=False, port=network['transfer']['source'],
                 revision=0, mass=None, assay=None, latest=None, completed=None)
    for e in events:
        kind = e.get('outcome')
        if kind == 'workflow_requested': state.update(ready=False, running=True, awaiting=False)
        elif kind == 'scientific_skill_enqueued': state['awaiting'] = False
        elif kind == 'awaiting_scientific_action': state['awaiting'] = True
        elif kind in ('workflow_complete', 'stopped_unresolved'): state.update(ready=False, running=False, done=True, awaiting=False)
        elif kind == 'bilateral_grasp': state['port'] = None
        elif kind == 'verified_deposit': state['port'] = e['station']
        elif kind == 'support_withdrawal_started': state.update(revision=e['revision'], mass=None, assay=None)
        elif e.get('action') == 'weigh': state['mass'] = None
        elif kind == 'mass': state['mass'] = dict(value_kg=e['mass_kg'], revision=e['revision'])
        elif kind == 'recorded_loading_observation': state['assay'] = None
        elif kind == 'assay': state['assay'] = e['result']
    for delivery in prior_deliveries:
        receipt = delivery['receipt']
        if receipt['code'] == 0: continue
        latest = {k: receipt[k] for k in ('world', 'epoch', 'step', 'code', 'action', 'status', 'reason') if k in receipt}
        if receipt['status'] in ('delivery_started', 'skill_enqueued'):
            boundary = next((e for e in events[receipt['event_count']+1:] if e.get('outcome') in ('awaiting_scientific_action', 'workflow_complete')), None)
            if boundary is not None:
                latest.update(status='physical_skill_completed', step=boundary['step']); state['completed'] = deepcopy(latest)
        state['latest'] = latest
    port = state['port'] if any(e.get('outcome') == 'verified_deposit' and e.get('station') == state['port'] for e in events) else None
    support = next((e for e in reversed(events) if e.get('outcome') == 'support_observation'), None)
    sensor = None
    if support is not None:
        moved = any(e.get('outcome') in ('bilateral_grasp', 'verified_deposit') and e['step'] > support['step'] for e in events)
        station = network['transfer']['destination']; at_station = port == station
        sensor = dict(value_N=support['external_support_force_N'], current=support['revision'] == state['revision'] and not moved and at_station,
            revision=support['revision'], observed_step=support['step'], station=station, sample_at_sensor_station=at_station,
            currentness_basis='Support revision and no subsequent custody transition; applicability also requires verified current sample custody at this balance fixture')
    assay = state['assay']
    projected = None if assay is None else dict(energy_J=assay['author_reported_energy_J'], quantity='author-reported absorbed energy', unit='J',
        provider='BEAR published compression record', source_kind='recorded_data', measurement_domain=DOMAIN,
        job_id=assay['job_id'], specimen_id=assay['specimen_id'], curve_artifact={k: assay['curve_artifact'][k] for k in ('path', 'sha256')},
        scope='Published machine-coordinate curve after physical loading. No new compression, specimen-strain reconstruction or constitutive prediction.')
    return dict(schema_version='native-source-scientific-observation-1', epoch=epoch, ready_to_start=state['ready'],
        awaiting_action=state['awaiting'], running=state['running'], terminal=state['done'], physically_verified_station=port,
        configured_start_station=network['transfer']['source'], support_revision=state['revision'],
        mass=None if state['mass'] is None else {**state['mass'], 'current': state['mass']['revision'] == state['revision']},
        external_support_sensor=sensor, assay=projected, latest_action_result=state['latest'], last_physical_completion=state['completed'],
        actions=source_skill_menu(), measurement_domain=source_contract()['measurement_domain'],
        scope='Public operation evidence. Currentness is not accuracy. Hidden mass, scientific reward and future evaluation are excluded.')


def request_expectation(code, observed, network):
    """Independent public interlocks and exact command semantics."""
    commands = (None, None, {'kind': 'weigh'}, {'kind': 'inspect'}, {'kind': 'withdraw'},
        {'kind': 'move_sample', 'destination': network['transfer']['destination']},
        {'kind': 'move_sample', 'destination': network['spatial_instrument']['station']},
        {'kind': 'assay', 'recorded_compression': True}, {'kind': 'accept'}, {'kind': 'unresolved'})
    command = commands[code]
    if code == 1:
        return ('delivery_started', None, 'workflow_requested', command) if observed['ready_to_start'] else ('refused', 'laboratory_not_ready_to_start', None, command)
    if code == 9 and (observed['ready_to_start'] or observed['awaiting_action']):
        return 'stopped_unresolved', None, 'stopped_unresolved', command
    if not observed['awaiting_action'] or not observed['running']:
        return 'refused', 'another_physical_skill_is_active_or_episode_is_terminal', None, command
    port = observed['physically_verified_station']
    balance, compression = network['transfer']['destination'], network['spatial_instrument']['station']
    routes = [network['transfer'], *network.get('subsequent_transfers', []), *network.get('additional_transfers', [])]
    connects = lambda destination: port == destination or any(r['source'] == port and r['destination'] == destination for r in routes)
    reason = None
    if code == 2 and port != balance: reason = 'balance_requires_physically_verified_balance_custody'
    elif code == 7 and port != compression: reason = 'compression_requires_physically_verified_instrument_loading'
    elif code == 8:
        mass = observed['mass']
        if mass is None or not mass['current'] or observed['assay'] is None: reason = 'acceptance_requires_current_mass_and_completed_assay'
        elif port not in (balance, compression) or not connects(network['spatial_instrument']['archive_station']): reason = 'archive_route_unavailable_from_current_station'
    elif code in (5, 6) and not connects(command['destination']): reason = 'no_declared_route_from_current_custody'
    return ('refused', reason, 'scientific_action_refused', command) if reason else ('skill_enqueued', None, 'scientific_skill_enqueued', command)


def actor_checks(actor, events, actions, buffers, clocks, network, *, execution_status):
    """Check the actual source actor records; no recovery sequence is required."""
    checks = []
    def check(name, value): checks.append(dict(name=name, passed=bool(value))); require(value, name)
    try:
        decisions, deliveries, calls = (actor[k] for k in ('decisions', 'deliveries', 'calls'))
        contract, menu = source_contract(), source_skill_menu()
        check('exact_source_contract_menu_budget_and_terminal_actor', actor['schema_version'] == 'scientific-skill-actor-2'
            and actor['contract'] == contract and actor['skill_menu'] == menu and actor['contract_sha256'] == json_digest([contract, menu])
            and actor['clock_policy'] == 'decision_boundary_hold' and actor['status'] == execution_status
            and execution_status in ('completed', 'unresolved_budget'))
        check('every_choice_consumes_budget_without_hidden_retry', 0 < len(decisions) <= 14
            and (execution_status != 'unresolved_budget' or len(decisions) == 14)
            and len(calls) == len(decisions) == len(deliveries) == len(buffers) == len(clocks)
            and [d['decision_index'] for d in deliveries] == list(range(len(decisions))))
        expected_actions = []
        prior = []
        for i, row in enumerate(decisions):
            count, epoch = row['event_count'], row['epoch']; code = row['choice']
            check(f'decision{i}_own_epoch_clock_and_exact_boundary', row['index'] == i and type(row['world']) is int and row['world'] == 0
                and type(epoch) is int and epoch >= 1 and type(count) is int and 0 <= count <= len(events)
                and all(e['world'] == 0 and e['epoch'] == epoch for e in events)
                and (not i or count >= decisions[i-1]['event_count']) and type(row['step_before']) is int and row['step_before'] >= 0)
            observed = reconstructed_public(events[:count], prior, network, epoch)
            check(f'decision{i}_independently_reconstructed_public_evidence', row['observation'] == observed
                and not observed['terminal'] and (observed['ready_to_start'] or observed['awaiting_action']))
            context = dict(world=0, event_count=count, step=row['step_before'], observation=observed)
            check(f'decision{i}_actual_held_clock_and_context', row['step_after'] == row['step_before']
                and row['observation_sha256'] == json_digest(observed)
                and row['context_sha256'] == row['context_after_sha256'] == json_digest(context)
                and (not count or events[count-1]['step'] <= row['step_before']) and finite(row['wall_seconds'], positive=True))
            request = f'{contract["id"]}-world-0-epoch-{epoch}-request-{i}'
            history = [dict(request_id=r['request_id'], choice=r.get('choice'), status=r['status']) for r in decisions[:i]]
            payload = dict(contract=contract, request=dict(id=request, world=0, epoch=epoch, event_count=count), public_observation=observed, prior_choices=history)
            messages = [dict(role='system', content=SYSTEM), dict(role='user', content=json.dumps(payload, sort_keys=True, allow_nan=False))]
            call = calls[i]; inference = row['inference']; reply = json.loads(inference['text'])
            check(f'decision{i}_exact_real_call_and_full_choice_menu', row['request_id'] == request and row['messages'] == messages
                and row['status'] == 'selected' and type(code) is int and 0 <= code < 10 and reply == {'choice': code}
                and type(reply['choice']) is int and call['index'] == i and call['status'] == 'completed' and call['messages'] == messages
                and call['settings'] == dict(max_tokens=64, allowed_outputs=[json.dumps({'choice': j}, sort_keys=True) for j in range(10)])
                and call['inference'] == inference and inference['record'] == f'call-{i:03d}/record.json'
                and type(inference['output_tokens']) is int and 1 <= inference['output_tokens'] <= 64 and type(inference['input_tokens']) is int and inference['input_tokens'] > 0)
            delivery = deliveries[i]; receipt = delivery['receipt']; consumed = buffers[i]; clock = clocks[i]
            check(f'decision{i}_exact_consumed_native_buffers_and_request', receipt['native_consumption'] == consumed
                and consumed['raw_actions'] == consumed['processed_actions'] == receipt['native_action_buffer'] == [[float(code)]]
                and all(type(consumed[k]) is int for k in ('world', 'epoch', 'code', 'step', 'sdk_step', 'scientific_action_start', 'scientific_action_end'))
                and consumed['world'] == 0 and consumed['epoch'] == epoch and consumed['code'] == code
                and consumed['step'] == receipt['step'] == row['step_before'] and consumed['sdk_step'] == row['step_before']+1
                and receipt['event_count'] == count and receipt['world'] == 0 and receipt['epoch'] == epoch and receipt['code'] == code
                and delivery['request_id'] == request and all(delivery[k] == receipt[k] for k in ('world', 'epoch', 'code', 'step', 'event_count'))
                and consumed['scientific_action_start'] == len(expected_actions)
                and consumed['scientific_action_end'] == len(expected_actions)+int(code != 0))
            check(f'decision{i}_actual_acknowledgment_after_one_control_step', clock == dict(decision_index=i, world=0, epoch=epoch,
                actual_acknowledgment_step=row['step_before']+8, actual_decimation=8, consumed_step=row['step_before'], delivery_index=i)
                and all(type(v) is int for v in clock.values()) and (not i or row['step_before'] >= clocks[i-1]['actual_acknowledgment_step']))
            if code == 0:
                check(f'decision{i}_idle_has_no_scientific_request', receipt['status'] == 'idle')
            else:
                actual = {k: v for k, v in receipt.items() if k not in ('native_action_buffer', 'native_consumption')}
                expected_actions.append(actual)
                check(f'decision{i}_actual_source_request_observation', actual['observation'] == observed and actual['action'] == menu[code]['name'])
                status, reason, expected_kind, command = request_expectation(code, observed, network)
                check(f'decision{i}_actual_operational_interlock', receipt['status'] == status and receipt.get('reason') == reason)
                marker = events[count] if count < len(events) else None
                if expected_kind is not None:
                    check(f'decision{i}_actual_request_marker', marker is not None and marker['outcome'] == expected_kind
                        and all(marker[k] == receipt[k] for k in ('world', 'epoch', 'step'))
                        and (expected_kind not in ('scientific_skill_enqueued', 'scientific_action_refused') or marker['action'] == menu[code]['name'])
                        and (expected_kind != 'scientific_skill_enqueued' or marker['command'] == command)
                        and (expected_kind != 'scientific_action_refused' or marker['reason'] == reason))
            prior.append(delivery)
        check('all_and_only_actual_requests_and_consumed_buffers', expected_actions == actions)
        markers = {'workflow_requested', 'scientific_skill_enqueued', 'scientific_action_refused', 'stopped_unresolved'}
        selected_markers = {d['receipt']['event_count'] for d in deliveries if d['code'] != 0 and
            (d['receipt']['status'] != 'refused' or d['receipt'].get('reason') not in ('laboratory_not_ready_to_start', 'another_physical_skill_is_active_or_episode_is_terminal'))}
        check('no_scientific_request_inserted_outside_model_delivery', {i for i, e in enumerate(events) if e.get('outcome') in markers} == selected_markers)
        scientific = {'bilateral_grasp', 'lift_verified', 'verified_deposit', 'mass', 'support_observation',
            'support_withdrawal_started', 'support_withdrawal_completed', 'support_withdrawal_no_effect',
            'assay_submitted', 'assay', 'result_accepted', 'workflow_complete', 'stopped_unresolved'}
        for i, row in enumerate(decisions):
            code = row['choice']; receipt = deliveries[i]['receipt']
            end = decisions[i+1]['event_count'] if i+1 < len(decisions) else len(events)
            segment = events[receipt['event_count']:end]; kinds = [e.get('outcome') for e in segment]
            counts = {k: kinds.count(k) for k in scientific}; expected = {k: 0 for k in scientific}
            physical = receipt['status'] in ('delivery_started', 'skill_enqueued', 'stopped_unresolved')
            port = row['observation']['physically_verified_station']
            if physical:
                if code in (1, 8) or code in (5, 6) and port != (network['transfer']['destination'] if code == 5 else network['spatial_instrument']['station']):
                    expected.update(bilateral_grasp=1, lift_verified=1, verified_deposit=1)
                if code == 2: expected['mass'] = 1
                elif code == 3: expected['support_observation'] = 1
                elif code == 4:
                    moving = counts['support_withdrawal_started'] == 1
                    expected.update(support_withdrawal_started=int(moving), support_withdrawal_completed=int(moving), support_withdrawal_no_effect=int(not moving))
                elif code == 7: expected.update(assay_submitted=1, assay=1)
                elif code == 8: expected.update(result_accepted=1, workflow_complete=1)
                elif code == 9: expected['stopped_unresolved'] = 1
            check(f'decision{i}_only_requested_physical_skill_to_next_boundary', counts == expected
                and (not physical or code in (8, 9) or kinds.count('awaiting_scientific_action') == 1))
            if physical and code in (1, 5, 6, 8):
                destination = network['transfer']['destination'] if code in (1, 5) else network['spatial_instrument']['station'] if code == 6 else network['spatial_instrument']['archive_station']
                check(f'decision{i}_only_requested_destination', all(e['station'] == destination for e in segment if e.get('outcome') == 'verified_deposit')
                    and (code == 1 or [e['station'] for e in segment if e.get('outcome') == 'specimen_transfer_completed'] == [destination]))
    except (ValueError, KeyError, IndexError, TypeError, ZeroDivisionError, StopIteration) as exc:
        checks.append(dict(name='complete_source_actor_and_delivery_evidence', passed=False, error=repr(exc)))
    return checks
