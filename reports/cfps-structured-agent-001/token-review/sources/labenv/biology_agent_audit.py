"""Independent physical/decision/lineage checks for fresh biology campaigns.

Passing these checks establishes execution and accounting, not empirical
prediction, calibrated uncertainty, useful experimental design or discovery.
"""
from copy import deepcopy
import gzip
import hashlib
import json
import math
from pathlib import Path
from .biology_agent_campaign import RepeatCampaign, digest, public_plate
from .biology_support_qualification import supported_placement


def assess_initial_evidence(episode, recorded, initial):
    """Establish that the starting record was actually released by the old run."""
    from recorded_biology_controls import ControlledPlate
    measured = [r for r in episode['results'] if r.get('provenance') == 'recorded_data' and 'formulations' in r]
    released = [t['response'][-1]['result'] for t in episode['agent_trace']
                if t['action']['action'] == 'read_result' and 'formulations' in t['response'][-1].get('result', {})]
    if len(measured) != 1 or len(released) != 1:
        return False
    expected = ControlledPlate('AB').result(measured[0]['sample_id'], measured[0]['job_id'])
    backend = episode['backend']
    return (episode['success'] is True and episode['error'] is None and episode['truncated'] is False
            and measured[0] == expected and released[0] == recorded == initial == public_plate(expected)
            and backend['contact_monitor_enabled'] is True and not backend['collision_events']
            and 0 <= backend['peak_unintended_contact_N'] <= 1. and backend['physics_steps'] > 0
            and initial['provenance'] == 'recorded_data' and 'preparation_id' not in initial)


def assess_physical_episode(episode, config, *, preparation_id, seed, sampler_source_sha256):
    checks = []
    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
    check('physical_episode_completed', episode['success'] is True and episode['error'] is None and episode['truncated'] is False)
    check('declared_independent_handling_seed', episode['seed'] == seed and episode['fault'] == 'nominal')
    backend = episode['backend']
    check('unchanged_monitored_contact_limit', config['physical_safety']['contact_limit_N'] == 1.
          and backend['contact_monitor_enabled'] is True and not backend['collision_events']
          and type(backend['physics_steps']) is int and backend['physics_steps'] > 0
          and math.isfinite(backend['peak_unintended_contact_N']) and 0 <= backend['peak_unintended_contact_N'] <= 1.)
    sample = config['samples'][0]['id']
    transfers = [e for e in episode['events'] if e['event'] == 'transfer']
    grasps = [e for e in episode['events'] if e['event'] == 'grasp']
    check('actual_bilateral_contact_transfers', len(config['samples']) == 1 and len(transfers) == len(grasps) == 3
          and [e['destination'] for e in transfers] == ['incubator', 'reader', 'output_rack']
          and all(e['sample'] == sample and e['evidence_source'] == 'isaac_contact' for e in transfers)
          and all(len(e['finger_forces_N']) == 2 and all(math.sqrt(sum(v*v for v in f)) > .1 for f in e['finger_forces_N']) for e in grasps))
    check('mass_scaled_supported_clear_placements', all(any(supported_placement(p, config, station) for p in backend['placements'])
          for station in ('incubator', 'reader', 'output')))
    places = [t for t in episode['agent_trace'] if t['action']['action'] == 'place']
    check('public_custody_released_after_each_transfer', len(places) == 3 and all(
          t['response'][-1]['outcome'] == 'accepted' and t['response'][0]['robot']['holding'] is None
          and t['response'][0]['robot']['status'] == 'ready'
          and len(t['response'][0]['samples']) == 1
          and t['response'][0]['samples'][0]['reported_location'] == config['destination_bindings'].get(t['action']['destination'], t['action']['destination'])
          for t in places))
    check('driven_device_drawers', all(any(d['station'] == station and d['target_m'] == 0.
          and abs(d['measured_m']) <= .002 for d in backend['drawer_movements']) for station in ('incubator', 'reader')))
    raw = [r for r in episode['results'] if r.get('provenance') == 'simulated_repeat']
    released = [t['response'][-1]['result'] for t in episode['agent_trace']
                if t['action']['action'] == 'read_result' and t['response'][-1].get('result', {}).get('provenance') == 'simulated_repeat']
    check('one_completed_reader_job_release', len(raw) == len(released) == 1
          and [t['action']['step'] for t in episode['agent_trace'] if t['action']['action'] == 'start_job'] == ['incubate', 'read'])
    if len(raw) != 1 or len(released) != 1:
        raise ValueError('A physical preparation must have exactly one released completed endpoint')
    measured = raw[0]
    model = measured['model']
    check('declared_unvalidated_sampler_and_preparation_identity', measured['preparation_id'] == preparation_id
          and model == dict(name='source_conditioned_lognormal_endpoint_v1', batch_cv=.08, noise_floor_cv=.02,
                            source_code_sha256=sampler_source_sha256)
          and measured['sample_id'] == sample)
    check('exact_public_device_boundary', released[0] == public_plate(measured))
    check('fresh_triplicate_identity_not_invented_source_wells', all(len(row['readings']) == 3
          and all(r['quality'] == 'reported' and r['well'] is None and r['replicate_id'] == f'{preparation_id}:{row["id"]}:{i}'
                  and math.isfinite(r['fluorescence_au']) and r['fluorescence_au'] >= 0 for i, r in enumerate(row['readings']))
          for row in measured['formulations']))
    exposure = [r for r in episode['results'] if 'programmed_duration_s' in r]
    check('exposure_explicitly_not_reaction_physics', len(exposure) == 1 and exposure[0]['provenance'] == 'simulated_sensor'
          and exposure[0]['programmed_duration_s'] == 18000 and 'no thermal or reaction dynamics' in exposure[0]['limitation'])
    return dict(status='passed' if all(c['passed'] for c in checks) else 'failed',
                physical_device_jobs_qualified=all(c['passed'] for c in checks),
                checks=checks, physics_steps=backend['physics_steps'], preparation_id=preparation_id, seed=seed,
                measurement=deepcopy(released[0]), raw_measurement=deepcopy(measured),
                empirical_biology_qualified=False, independent_lysate_batches=None,
                new_empirical_experiments=0, new_simulated_prepared_plate_observations=1)


def audit_campaign(folder):
    folder = Path(folder).resolve()
    checks, inputs = [], {}
    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
    def read(name, sha=None):
        p = (folder/name).resolve()
        if not p.is_relative_to(folder):
            raise ValueError('Campaign evidence escaped its owner')
        raw = p.read_bytes()
        inputs[name] = hashlib.sha256(raw).hexdigest()
        if sha is not None and inputs[name] != sha:
            raise ValueError('Frozen campaign input changed: '+name)
        return raw
    error = None
    units = None
    try:
        run = json.loads(read('run.json'))
        design = json.loads(read('design.json', run['design_sha256']))
        check('completed_without_empirical_upgrade', run['status'] == 'completed_unassessed'
              and run['empirical_biology_qualified'] is False and run['new_empirical_experiments'] == 0)
        for name, sha in {**run['source_sha256'], **run['input_sha256']}.items():
            read('frozen/'+name, sha)
        initial = json.loads(read('initial-public.json', run['initial_public_sha256']))
        old = 'frozen/reports/biology-fresh-repeats-002/'
        old_episode = json.loads(gzip.decompress(read(old+'episode-0.json.gz')))
        old_record = json.loads(read(old+'measurement-0.json'))
        check('existing_source_observation_bound_to_actual_prior_physics_and_original_table',
              assess_initial_evidence(old_episode, old_record, initial))
        campaign = RepeatCampaign(initial, preparation_budget=design['preparation_budget'], action_budget=design['action_budget'])
        records = json.loads(read('agent.json'))
        from .quantized_cpu_inference import audit_wire
        wire = audit_wire(folder/'inference', records['calls'], model=records['model'], revision=records['revision'])
        check('actual_pinned_local_model_calls', wire['execution_integrity_passed'])
        check('bounded_two_calls_per_decision', len(records['calls']) == 2*len(records['decisions'])
              and 0 < len(records['decisions']) <= design['action_budget'])
        physical_count = 0
        for index, decision in enumerate(records['decisions']):
            before = campaign.observe()
            check(f'decision-{index}-exact_public_observation', decision['index'] == index and decision['status'] == 'completed' and decision['observation'] == before)
            rationale, selected = records['calls'][2*index:2*index+2]
            prompt = decision_messages(before)
            check(f'decision-{index}-actual_rationale_and_choice', rationale['messages'] == prompt and rationale['settings'] == dict(max_tokens=256)
                  and selected['messages'] == prompt+[dict(role='assistant', content=rationale['inference']['text']),
                                                      dict(role='user', content='Choose one menu entry now. Return only {"choice": integer}.')]
                  and selected['settings'] == dict(max_tokens=64, allowed_outputs=[json.dumps(dict(choice=i)) for i in range(5)])
                  and json.loads(selected['inference']['text']) == dict(choice=decision['choice']))
            acquired = receipt = None
            if decision['choice'] == 0 and before['menu'][0]['available']:
                rel = f'preparations/preparation-{physical_count:03d}'
                job = json.loads(read(rel+'/receipt.json'))
                request_raw = read(rel+'/request.json')
                request = json.loads(request_raw)
                check(f'preparation-{physical_count}-actual_request_precedes_release',
                      job['request_sha256'] == hashlib.sha256(request_raw).hexdigest()
                      and request == dict(index=physical_count, decision_index=index, selected_choice=0,
                                          observation_sha256=hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest()))
                config = json.loads(read('configuration.json', run['configuration_sha256']))
                command = physical_command(folder, rel)
                owner = json.loads(read(rel+'/command/owner.json'))
                check(f'preparation-{physical_count}-owned_completed_worker', owner['status'] == 'exited'
                      and owner['returncode'] == 0 and owner['stopped'] is True and owner.get('termination_signal') is None
                      and not owner.get('interruption_signal') and owner['command'] == command
                      and type(owner.get('owned_pid')) is int and type(owner.get('owned_start_ticks')) is int
                      and job['status'] == 'physical_completed_unassessed' and job['worker_pid'] == owner['owned_pid']
                      and job['preparation_id'] == preparation_identity(design, physical_count))
                raw = read(rel+'/episode.json.gz')
                episode = json.loads(gzip.decompress(raw))
                expected_id = preparation_identity(design, physical_count)
                assessed = assess_physical_episode(episode, config, preparation_id=expected_id,
                                                   seed=design['seed']+physical_count,
                                                   sampler_source_sha256=run['source_sha256']['labenv/biology_repeats.py'])
                check(f'preparation-{physical_count}-independent_physical_checks', assessed['physical_device_jobs_qualified'])
                saved = json.loads(read(rel+'/assessment.json'))
                check(f'preparation-{physical_count}-exact_saved_assessment', saved == assessed)
                # Deterministic reproduction verifies honest use of the frozen sampler;
                # its biology and uncertainty assumptions are not validated here.
                from .biology_repeats import SimulatedRepeatPlate
                from recorded_biology_controls import ControlledPlate
                expected = SimulatedRepeatPlate(ControlledPlate('AB'), preparation_id=expected_id, seed=design['seed']).result(
                    assessed['raw_measurement']['sample_id'], assessed['raw_measurement']['job_id'])
                check(f'preparation-{physical_count}-unchanged_sampler_source_and_values', expected == assessed['raw_measurement'])
                acquired = assessed['measurement']
                receipt = public_receipt(assessed)
                physical_count += 1
            response = campaign.apply(decision['choice'], acquired=acquired, physical_receipt=receipt)
            check(f'decision-{index}-exact_tool_response', decision['response'] == response)
        check('all_and_only_requested_physical_preparations', len(list((folder/'preparations').glob('preparation-*'))) == physical_count
              and run['new_simulated_preparations'] == len(campaign.preparations) == physical_count)
        check('exact_terminal_observation_and_final', records['final_observation'] == campaign.observe() and records['final'] == campaign.final
              and run['stopped_for'] == ('agent_finalized' if campaign.final is not None else 'action_budget_exhausted'))
        units = dict(actual_model_calls=len(records['calls']), decisions=len(records['decisions']),
                     fresh_independent_simulated_preparations=physical_count, new_empirical_experiments=0,
                     cached_reads=sum(d['choice'] == 1 for d in records['decisions']),
                     final_kind=campaign.final['kind'] if campaign.final else None)
    except (OSError, ValueError, KeyError, TypeError, IndexError, StopIteration) as exc:
        error = repr(exc)
        check('complete_readable_campaign_evidence', False)
    passed = bool(checks) and all(c['passed'] for c in checks)
    return dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
                actual_agent_selected_fresh_physical_preparations=passed and bool(units and units['fresh_independent_simulated_preparations']),
                empirical_biology_qualified=False, useful_experiment_design_qualified=False,
                calibrated_uncertainty_qualified=False, checks=checks, units=units, error=error, input_sha256=inputs,
                audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), scope=__doc__)


def decision_messages(observation):
    return [dict(role='system', content='You operate a prepared-plate cell-free biology simulation. Decide which experiment or analysis to run using only the released observations and tool contract. You control the decision; the existing robot skills execute requested device workflows. Be explicit about source observations, technical readings, independent simulated preparations, uncertainty and empirical limitations. Do not invent measurements. First explain the next experimental decision concisely.'),
            dict(role='user', content=json.dumps(observation, sort_keys=True, separators=(',', ':'), allow_nan=False))]


def preparation_identity(design, index):
    return f'{design["campaign_id"]}:prepared-AB:{index}'


def public_receipt(assessment):
    return {k: deepcopy(assessment[k]) for k in ('physical_device_jobs_qualified', 'physics_steps', 'preparation_id',
            'empirical_biology_qualified', 'new_empirical_experiments', 'new_simulated_prepared_plate_observations')}


def physical_command(folder, rel):
    root = Path(__file__).resolve().parents[1]
    return [str(root/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
            str(root/'scripts/run_biology_repeat_agent.py'), '--worker', '--output', str(Path(folder).resolve()),
            '--preparation', rel]
