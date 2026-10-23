"""Independent replay of the versioned biology evidence-unit contract.

Reuses the unchanged original physical checks, source linkage and owned worker
contract. Reconstructs every actual v2 prompt/action/response from original
receipts. Execution integrity is not useful design or empirical biology.
"""
import gzip
import hashlib
import json
from pathlib import Path
from .biology_evidence_contract_v2 import EvidenceRepeatCampaign as RepeatCampaign, decision_messages
from .biology_agent_audit import assess_initial_evidence, assess_physical_episode, preparation_identity, public_receipt, physical_command


def token_command(folder, service):
    root = Path(__file__).resolve().parents[1]
    return [str(root/'vendor/IsaacLab/.venv/bin/python'), '-u', str(root/'scripts/qualify_native_token_integrity.py'),
            '--output', str(Path(folder).resolve()/'token-review'), '--service', str(Path(service).resolve()),
            '--wire', str(Path(folder).resolve()/'inference')]


def campaign_command(folder, service, dependencies, *, preparation_budget=2, action_budget=8, seed=1703):
    root = Path(__file__).resolve().parents[1]
    command = [str(root/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
               str(root/'scripts/run_biology_evidence_agent_v2.py'), '--output', str(Path(folder).resolve()),
               '--service', str(Path(service).resolve()), '--preparation-budget', str(preparation_budget),
               '--action-budget', str(action_budget), '--seed', str(seed)]
    for dep in dependencies:
        command += ['--after-owner-record', str(Path(dep).resolve())]
    return command


def terminal_budget_satisfied(campaign, decisions, stopped_for):
    if campaign.final is not None:
        return stopped_for == 'agent_finalized' and bool(decisions)
    return stopped_for == 'action_budget_exhausted' and len(decisions) == campaign.base.action_budget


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
        screen = json.loads(read('frozen/reports/biology-matched-panels-001/qualification.json'))
        check('original_empirical_model_screen_remains_failed', screen['execution_integrity_passed'] is True
              and screen['empirical_generalization_qualified'] is False
              and screen['status'] == 'characterization_verified_empirically_unqualified')
        initial = json.loads(read('initial-public.json', run['initial_public_sha256']))
        old = 'frozen/reports/biology-fresh-repeats-002/'
        old_episode = json.loads(gzip.decompress(read(old+'episode-0.json.gz')))
        old_record = json.loads(read(old+'measurement-0.json'))
        check('existing_source_observation_bound_to_actual_prior_physics_and_original_table',
              assess_initial_evidence(old_episode, old_record, initial))
        campaign = RepeatCampaign(initial, preparation_budget=design['preparation_budget'], action_budget=design['action_budget'])
        check('source_only_contrast_fixed_before_fresh_measurements', design['source_contrast'] == campaign.target)
        records = json.loads(read('agent.json'))
        from .quantized_cpu_inference import audit_wire
        wire = audit_wire(folder/'inference', records['calls'], model=records['model'], revision=records['revision'])
        check('actual_pinned_local_model_calls', wire['execution_integrity_passed'])
        check('explicit_local30B_model_identity', records['model'] == 'qwen3-30b-a3b-cpu-q4km-native'
              and records['revision'] == 'e4d4bafdfb96a411a163846265362aceb0b9c63a')
        token = json.loads(read('token-review/qualification.json'))
        token_owner = json.loads(read('token-command/owner.json'))
        check('owned_native_tokenizer_review_completed', token_owner['status'] == 'exited' and token_owner['returncode'] == 0
              and token_owner['stopped'] is True and token_owner.get('termination_signal') is None
              and not token_owner.get('interruption_signal')
              and token_owner['command'] == token_command(folder, design['model_service']))
        check('every_actual_completed_token_text_pair_verified', token['token_text_integrity_passed'] is True
              and token['inference_started'] is False and len(token['original_prefixes']) == 1
              and len(token['assessments']) == len(records['calls'])
              and len(token['original_prefixes'][0]['completed_call_prefix']) == len(records['calls']))
        for name, sha in token['input_sha256'].items():
            read('token-review/'+name, sha)
        prefix = token['original_prefixes'][0]
        root = Path(__file__).resolve().parents[1]
        check('tokenizer_prefix_binds_this_original_inference_directory', prefix['source'] == str((folder/'inference').relative_to(root)))
        for name, sha in prefix['metadata_sha256'].items():
            read('inference/'+name, sha)
        for entry in prefix['completed_call_prefix']:
            name = str(Path(entry['source']).relative_to(folder.relative_to(root)))
            read(name, entry['sha256'])
        check('bounded_two_calls_per_decision', len(records['calls']) == 2*len(records['decisions'])
              and 0 < len(records['decisions']) <= design['action_budget'])
        physical_count = 0
        for index, decision in enumerate(records['decisions']):
            check(f'decision-{index}-no-action-after-finalization', campaign.final is None)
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
        check('actual_declared_action_budget_exhausted_or_agent_finalized',
              terminal_budget_satisfied(campaign, records['decisions'], run['stopped_for']))
        units = dict(actual_model_calls=len(records['calls']), decisions=len(records['decisions']),
                     fresh_independent_simulated_preparations=physical_count, new_empirical_experiments=0,
                     cached_reads=sum(d['choice'] == 1 for d in records['decisions']),
                     final_kind=campaign.final['kind'] if campaign.final else None,
                     analysis_requests=sum(d['choice'] == 2 for d in records['decisions']),
                     unchanged_analysis_requests=sum(d['choice'] == 2 and d['response'].get('cached', False) for d in records['decisions']),
                     new_observations_from_analysis=0)
    except (OSError, ValueError, KeyError, TypeError, IndexError, StopIteration) as exc:
        error = repr(exc)
        check('complete_readable_campaign_evidence', False)
    passed = bool(checks) and all(c['passed'] for c in checks)
    return dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
                assessment_phase='in_process_before_supervisor_exit', terminal_supervisor_qualified=False,
                actual_agent_selected_fresh_physical_preparations=passed and bool(units and units['fresh_independent_simulated_preparations']),
                empirical_biology_qualified=False, useful_experiment_design_qualified=False,
                calibrated_uncertainty_qualified=False, checks=checks, units=units, error=error, input_sha256=inputs,
                audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), scope=__doc__)

