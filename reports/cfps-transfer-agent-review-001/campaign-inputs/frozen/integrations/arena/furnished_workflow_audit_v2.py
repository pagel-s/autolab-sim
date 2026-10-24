"""Stricter independent receipt/measurement lineage for the frozen native v1 run.

This assessor does not change execution evidence or upgrade its missing reset
measurement-lineage snapshots. Actual physics qualification requires actual run
records and the original independently recomputed numerical/contact checks.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from .furnished_workflow_audit_v1 import audit as original_audit


def positive(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def episode_lineage_checks(episode, network):
    """Recompute lineage and chronology; never trust a producer's valid flag."""
    checks = {}
    try:
        world, epoch, events = episode['id'], episode['epoch'], episode['events']
        checks['event_world_and_epoch_are_exact'] = bool(events) and all(
            e.get('world') == world and e.get('epoch') == epoch for e in events)
        checks['event_steps_are_finite_and_monotonic'] = all(
            type(e.get('step')) is int and e['step'] >= 0 for e in events) and all(
            b['step'] >= a['step'] for a, b in zip(events, events[1:]))
        indices = lambda outcome: [i for i, e in enumerate(events) if e.get('outcome') == outcome]
        masses, accepts, assays, submits = map(indices, ('mass', 'result_accepted', 'assay', 'assay_submitted'))
        grasps, lifts, deposits, completes = map(indices, ('bilateral_grasp', 'lift_verified', 'verified_deposit', 'workflow_complete'))
        checks['exact_terminal_and_device_event_counts'] = len(accepts) == len(assays) == len(submits) == len(completes) == 1 and len(masses) >= 2
        checks['custody_events_are_three_ordered_transfers'] = len(grasps) == len(lifts) == len(deposits) == 3 and all(
            grasps[k] < lifts[k] < deposits[k] and (k == 0 or deposits[k - 1] < grasps[k]) for k in range(3))
        if not checks['exact_terminal_and_device_event_counts'] or not checks['custody_events_are_three_ordered_transfers']:
            return checks
        ai, si, ji = accepts[0], assays[0], submits[0]
        before = [i for i in masses if i < ai]
        checks['acceptance_follows_latest_actual_balance_and_completed_assay'] = bool(before) and ji < si < ai and max(masses) < ai
        if not before:
            return checks
        mi = before[-1]
        mass, accept, assay, submitted = (events[i] for i in (mi, ai, si, ji))
        result, parameters = assay['result'], submitted['parameters']
        evaluation = episode['terminal_evaluation']
        checks['accepted_mass_is_exact_latest_measurement'] = positive(mass['mass_kg']) and accept['mass_kg'] == mass['mass_kg'] == evaluation['measured_mass_kg']
        revision, lineage = 0, True
        for event in events[:ai + 1]:
            kind = event.get('outcome')
            if kind == 'support_withdrawal_started':
                revision += 1
            if kind in ('mass', 'support_observation', 'support_withdrawal_started', 'support_withdrawal_completed', 'support_withdrawal_no_effect', 'result_accepted'):
                lineage = lineage and event.get('revision') == revision
        checks['support_revisions_follow_actual_interventions'] = lineage and mass['revision'] == accept['revision'] == evaluation['revision'] == revision
        checks['no_consequential_intervention_after_accepted_reading'] = not any(
            e.get('outcome') == 'support_withdrawal_started' for e in events[mi + 1:ai + 1])
        checks['job_specimen_and_epoch_match_exactly'] = (
            submitted['job_id'] == assay['job_id'] == evaluation['job_id']
            and submitted['job_id'].startswith(f'world-{world}-epoch-{epoch}-job-')
            and parameters['specimen_id'] == result['specimen_id'] == f'world-{world}-epoch-{epoch}-specimen')
        checks['accepted_energy_is_exact_actual_assay'] = positive(result['elastic_strain_energy_J']) and accept['energy_J'] == result['elastic_strain_energy_J'] == evaluation['elastic_energy_J']
        truth = evaluation['true_body_mass_kg']
        checks['scientific_mass_error_is_recomputed'] = positive(truth) and math.isclose(
            evaluation['relative_mass_error'], abs(mass['mass_kg'] / truth - 1), rel_tol=1e-12, abs_tol=1e-15)
        checks['fresh_job_uses_actual_loaded_mass_and_dimensions'] = parameters['mass_kg'] == truth and result['dimensions_m'] == parameters['dimensions_m'] and result['max_strain'] == parameters['max_strain']
        checks['physically_released_custody_precedes_each_device'] = deposits[0] < mi < grasps[1] < deposits[1] < ji < si < ai < grasps[2] < deposits[2] < completes[0]
        archive = network['spatial_instrument']['archive_station']
        target = next(s['sample_position_m'] for s in network['stations'] if s['id'] == archive)
        checks['archive_is_bound_to_final_measured_position_and_step'] = (
            events[completes[0]]['archive_station'] == events[deposits[-1]]['station'] == archive
            and episode['completed_step'] == events[completes[0]]['step']
            and math.dist(episode['final_sample_position_m'], target) <= .01
            and math.dist(events[deposits[-1]]['sample_position_m'], target) <= .01)
    except (KeyError, IndexError, TypeError, ValueError, OverflowError):
        checks['complete_well_formed_lineage_record'] = False
    return checks


def audit(folder, root):
    folder, root = Path(folder).resolve(), Path(root).resolve()
    result = original_audit(folder, root)
    record = json.loads((folder / 'execution.json').read_text())
    network = json.loads((folder / 'network.json').read_text())
    for episode in record['completed_episodes']:
        prefix = f"world-{episode['id']}-epoch-{episode['epoch']}:strict:"
        for name, passed in episode_lineage_checks(episode, network).items():
            result['checks'].append(dict(name=prefix + name, passed=bool(passed)))
        submitted = [e for e in episode['events'] if e.get('outcome') == 'assay_submitted']
        assays = [e for e in episode['events'] if e.get('outcome') == 'assay']
        if len(submitted) != 1 or len(assays) != 1:
            continue
        trace = json.loads(Path(assays[0]['result']['trace_artifact']).read_text())
        result['checks'].append(dict(name=prefix + 'trace_specimen_matches_actual_submission',
            passed=trace.get('specimen_id') == submitted[0]['parameters']['specimen_id']))
    registration=record.get('native_scene_registration',{})
    from pxr import Usd,UsdPhysics
    template=folder/'manager-room.usdc'
    result['input_sha256']['manager-room.usdc']=hashlib.sha256(template.read_bytes()).hexdigest()
    stage=Usd.Stage.Open(str(template))
    targets_valid=all(stage.GetPrimAtPath(target).IsValid() for prim in stage.Traverse()if prim.IsA(UsdPhysics.Joint)
        for relationship in (UsdPhysics.Joint(prim).GetBody0Rel(),UsdPhysics.Joint(prim).GetBody1Rel())for target in relationship.GetTargets())
    result['checks'].append(dict(name='derived_template_hash_and_remaining_joint_targets_bound',passed=targets_valid
        and result['input_sha256']['manager-room.usdc']==record.get('manager_room_sha256')))
    for name in ('CompressionCrosshead','CompressionGuard'):
        prim=stage.GetPrimAtPath('/World/'+name)
        result['checks'].append(dict(name='actual_template_kinematic_body:'+name,passed=prim.IsValid()
            and prim.HasAPI(UsdPhysics.RigidBodyAPI)and UsdPhysics.RigidBodyAPI(prim).GetKinematicEnabledAttr().Get()is True))
    raw=(folder/'scene-adjustments.json').read_bytes()
    result['input_sha256']['scene-adjustments.json']=hashlib.sha256(raw).hexdigest()
    result['checks'].append(dict(name='derived_joint_adjustments_match_record',passed=json.loads(raw)==record.get('scene_adjustments')))
    expected_sensors={f'obstacle_contact_{i}'for i in range(19)}
    result['checks'].append(dict(name='all_nineteen_monitored_body_sensors_actually_registered',
        passed=set(registration.get('monitored_body_sensor_names',[]))==expected_sensors
        and len(registration.get('monitored_robot_bodies',[]))==19
        and registration.get('monitored_contact_partners')==network['contact_partners']))
    bodies=registration.get('actuator_bodies',[])
    result['checks'].append(dict(name='operational_kinematic_actuators_registered_in_every_world',
        passed=len(bodies)==record['num_envs']*2 and len({(b['world'],b['entity'])for b in bodies})==record['num_envs']*2
        and all(b['kinematic_rigid_body']is True for b in bodies)
        and set(registration.get('actuator_entities',[]))=={'compression_crosshead','compression_guard'}))
    lineage=record.get('reset_scientific_lineage',[])
    lineage_checks=dict(
        explicit_partial_reset_scientific_lineage_snapshots=bool(lineage)and any(row['other_worlds']for row in lineage),
        neighboring_scientific_lineage_preserved=bool(lineage)and all(row['before'][i]==row['after'][i]for row in lineage for i in row['other_worlds']),
        selected_measurement_assay_and_acceptance_cleared=bool(lineage)and all(
            row['after'][i]['mass']is None and row['after'][i]['assay']is None and row['after'][i]['assay_job_id']is None
            and row['after'][i]['support_revision']==0 and row['after'][i]['accepted']is False
            and row['after'][i]['scientific_valid']is False and row['after'][i]['evaluation']is None for row in lineage for i in row['worlds']),
        scientific_reset_snapshots_at_one_physics_step=bool(lineage)and all(row['physics_step_before']==row['physics_step_after']for row in lineage))
    result['checks'] += [dict(name=name,passed=bool(passed))for name,passed in lineage_checks.items()]
    passed = all(c['passed'] for c in result['checks'])
    result.update(status='passed' if passed else 'failed_checks', native_complete_bounded_workflow_qualified=passed,
                  neighbor_measurement_lineage_qualified=all(lineage_checks.values()),
                  missing_evidence=[]if lineage else ['v1 reset records have no explicit neighboring mass/assay before/after snapshots'],
                  assessor_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), scope=__doc__)
    return result
