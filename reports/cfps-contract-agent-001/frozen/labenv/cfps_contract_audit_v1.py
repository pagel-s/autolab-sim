"""Evaluator-only explicit-contract CFPS replay, real native wires and costs.

Pure replay fixtures are not model results. Whole-campaign assessment additionally
requires actual raw native records, context preflights and independent decoding.
"""
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
from statistics import mean

from .adaptive_source_closure_v3 import owned_application_sources
from .cfps_action_codec_v1 import CFPSActionCodecV1
from .cfps_actor_contract_v1 import get_contract
from .cfps_gym_v1 import CFPSLysateTransferEnv, TransferConfig
from .cfps_lysate_transfer_v1 import LysateTransferCampaign, TransferSources
from .cfps_lysate_transfer_audit_v1 import assess_transcript
from .cfps_structured_actor_v1 import command_schema, parse_decision, validate_native_response
from .cfps_structured_tokens_v1 import assess_text
from .cfps_transfer_agent_audit_v1 import MODEL, REVISION, tokenizer_binding

ROOT = Path(__file__).resolve().parents[1]
MODEL_SHA256 = '0d003f6662faee786ed5da3e31b29c978de5ae5d275c8794c606a7f3c01aa8f5'


def token_command(folder, service):
    return [str(ROOT/'vendor/IsaacLab/.venv/bin/python'), '-u', str(ROOT/'scripts/qualify_cfps_structured_tokens_v1.py'),
            '--output', str(Path(folder).resolve()/'token-review'), '--service', str(Path(service).resolve()),
            '--wire', str(Path(folder).resolve()/'inference')]


def replay_episode(source_root, config, agent, initial, *, actor_contract):
    """Recompute actual environment transitions; never exposed to the actor."""
    checks = []
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    result, error = None, None
    try:
        contract = get_contract(actor_contract)
        env = CFPSLysateTransferEnv(source_root, config=config)
        observation, _ = env.reset()
        public = json.loads(observation['public_json'])
        check('exact_initial_public_partition', initial == public)
        sources = TransferSources(source_root)
        base = LysateTransferCampaign(sources, acquisition_budget=config.acquisition_budget,
            conditioning=config.conditioning, targets=config.targets)
        base_initial = base.observe()
        decisions = agent['decisions']
        check('bounded_decisions', 0 < len(decisions) <= config.decision_budget)
        done = False
        for index, decision in enumerate(decisions):
            check(f'decision-{index}-no_postterminal_action', not done)
            codec = contract.codec(public)
            parsed = parse_decision(decision['model_text'], codec)
            projection = contract.projection(public)
            check(f'decision-{index}-exact_public_schema_and_model_command', decision['index'] == index
                and decision['status'] == 'completed' and decision['observation'] == public
                and decision['projection'] == projection and decision['messages'] == contract.messages(projection)
                and decision['response_schema'] == command_schema(codec)
                and decision['explanation'] == parsed['explanation'] and decision['command'] == parsed['command'])
            command = parsed['command']
            step = env.step(codec.encode(command))
            after, reward, terminated, truncated, info = step
            check(f'decision-{index}-unchanged_gym_transition', decision['gym_index'] == codec.encode(command)
                and decision['step'] == dict(observation=after, reward=reward, terminated=terminated,
                    truncated=truncated, info=info))
            actual_command = CFPSActionCodecV1(public).decode(codec.encode(command))
            check(f'decision-{index}-exact_unmodified_execution_receipt', info['executed_command'] == actual_command)
            response = base.apply(actual_command)
            check(f'decision-{index}-independent_source_action_receipt', response == info['public_response'])
            utility = 0.
            if terminated and base.final['kind'] == 'recommendation':
                recipe = base.final['recipe_id']; ratios = []
                for acquired in base.acquired.values():
                    average = lambda row: mean(r['fluorescence_au'] for r in row['readings'] if r['quality'] == 'reported')
                    background = average(acquired['controls']['background'])
                    ratios.append((average(acquired['recipes'][recipe])-background)/
                                  (average(acquired['controls']['reference'])-background))
                utility = min(ratios)
            expected_reward = utility-config.acquisition_cost*response['new_acquisitions']-config.decision_cost
            check(f'decision-{index}-independent_acquired_reward', math.isclose(reward, expected_reward, rel_tol=0, abs_tol=1e-12))
            done = terminated or truncated
            public = json.loads(after['public_json'])
        expected_stop = 'agent_finalized' if base.final is not None else 'decision_budget_exhausted'
        check('complete_terminal_or_exact_budget_exhaustion', done and agent['stopped_for'] == expected_stop
            and (base.final is not None or len(decisions) == config.decision_budget))
        check('exact_final_record', agent['status'] == 'completed' and agent['final'] == base.final
            and agent['final_observation'] == public)
        core = assess_transcript(sources, dict(configuration=dict(acquisition_budget=config.acquisition_budget,
            conditioning=config.conditioning, targets=list(config.targets)), initial_observation=base_initial,
            events=base.events, final_observation=base.observe()))
        check('independent_source_science_arithmetic', core['error'] is None and all(c['passed'] for c in core['checks']
            if c['name'] != 'terminal_recommendation_or_abstention'))
        result = dict(final=base.final, decisions=len(decisions), acquisitions_spent=base.spent,
            stopped_for=expected_stop, source_contract_assessment=core,
            source_manifest_sha256=sources.manifest_sha256)
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    passed = error is None and bool(checks) and all(c['passed'] for c in checks)
    return dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
        evaluator_only=True, never_agent_input=True, actual_model_wire_assessed=False,
        result=result, checks=checks, error=error)


def audit_campaign(folder):
    folder = Path(folder).resolve()
    checks, inputs = [], {}
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def raw(name, expected=None):
        path = (folder/name).resolve()
        if not path.is_relative_to(folder): raise ValueError('Evidence path escaped campaign')
        data = path.read_bytes(); sha = hashlib.sha256(data).hexdigest(); inputs[str(name)] = sha
        if expected is not None and sha != expected: raise ValueError('Captured bytes changed: '+str(name))
        return data
    def read(name, expected=None): return json.loads(raw(name, expected))
    error, result = None, None
    try:
        run = read('run.json')
        design = read('design.json', run['design_sha256'])
        config = TransferConfig(**design['configuration'])
        contract = get_contract(design['actor_contract'])
        check('completed_historical_only_run', run['status'] == 'completed_unassessed'
            and run['physical_execution'] is False and run['new_empirical_experiments'] == run['fresh_simulated_preparations'] == 0)
        check('explicit_bounded_configuration', design['schema_version'] == 'cfps-contract-agent-design-1' and design['actor_contract'] == contract.name
            and design['actual_actor'] is True and type(design['max_output_tokens']) is int
            and 128 <= design['max_output_tokens'] <= 1024
            and json.loads(json.dumps(asdict(config))) == design['configuration'])
        required = {'labenv/cfps_actor_contract_v1.py', 'labenv/cfps_action_codec_v2.py',
            'labenv/cfps_contract_audit_v1.py', 'scripts/run_cfps_contract_agent_v1.py',
            'scripts/review_cfps_contract_agent_v1.py', 'scripts/run_cfps_structured_agent_v1.py', 'scripts/review_cfps_structured_agent_v1.py',
            'scripts/qualify_cfps_structured_tokens_v1.py', 'labenv/cfps_structured_actor_v1.py',
            'labenv/cfps_structured_audit_v1.py', 'labenv/cfps_structured_tokens_v1.py',
            'labenv/cfps_action_codec_v1.py', 'labenv/cfps_gym_v1.py', 'labenv/cfps_lysate_transfer_v1.py',
            'labenv/cfps_lysate_transfer_audit_v1.py', 'labenv/quantized_cpu_inference.py', 'labenv/__init__.py',
            'labenv/cfps_transfer_agent_v1.py', 'labenv/cfps_transfer_agent_audit_v1.py',
            'labenv/native_token_assessment.py', 'labenv/owned_command.py', 'labenv/biology_repeat_validation.py',
            'labenv/adaptive_source_closure_v3.py', 'labenv/adaptive_source_closure_v2.py',
            'vendor/llama.cpp-cpu/tools/server/server-context.cpp', 'vendor/llama.cpp-cpu/tools/server/README.md',
            'vendor/llama.cpp-cpu/common/json-schema-to-grammar.cpp'}
        captured_app = {str(path.relative_to(folder/'frozen')) for path in owned_application_sources(folder/'frozen')}
        declared_app = {name for name in run['source_sha256'] if name.endswith('.py') and not name.startswith('vendor/')}
        check('required_sources_and_complete_captured_python_inventory', required.issubset(run['source_sha256'])
            and captured_app == declared_app and not set(run['source_sha256']).intersection(run['input_sha256']))
        for name, sha in {**run['source_sha256'], **run['input_sha256']}.items(): raw('frozen/'+name, sha)
        source_root = folder/'frozen/.cache/active_learning_cell_free'
        source = TransferSources(source_root)
        check('exact_pinned_source_input_inventory', set(run['input_sha256']) == {
            '.cache/active_learning_cell_free/'+v['member'] for v in source.provenance.values()})
        check('reconstructed_source_manifest', source.manifest_sha256 == design['source_manifest_sha256'])
        initial = read('initial-public.json', run['initial_public_sha256'])
        agent = read('agent.json')
        core = replay_episode(source_root, config, agent, initial, actor_contract=contract.name)
        check('independent_environment_and_scientific_replay', core['execution_integrity_passed'])
        check('actual_pinned_local_model', agent['model'] == MODEL and agent['revision'] == REVISION)
        runtime, proof, preparation = [read('inference/'+name) for name in ('runtime.json', 'ready-proof.json', 'preparation.json')]
        check('exact_native_deployment', runtime['model'] == MODEL and runtime['revision'] == REVISION
            and runtime['compute_device'] == 'cpu' and runtime['model_sha256'] == preparation['gguf_sha256'] == MODEL_SHA256
            and runtime['native_pid'] == proof['pid'] and runtime['native_start_ticks'] == proof['start_ticks'])
        paths = sorted((folder/'inference').glob('call-*/record.json'))
        records = [read(str(path.relative_to(folder))) for path in paths]
        check('all_and_only_completed_attempts', bool(records) and len(records) == len(agent['calls'])
            == agent['attempted_native_calls'] == len(agent['decisions'])
            and all(r['status'] == 'completed' for r in records))
        preflights = read('inference/context-preflights.json')
        capacity = int(runtime['native_command'][runtime['native_command'].index('--ctx-size')+1])
        check('pinned_actual_capacity_and_all_preflights', capacity == 16384 and len(preflights) == len(records))
        for index, (record, decision, preflight) in enumerate(zip(records, agent['decisions'], preflights)):
            schema = command_schema(contract.codec(decision['observation']))
            template = dict(messages=contract.messages(contract.projection(decision['observation'])),
                            chat_template_kwargs=dict(enable_thinking=False))
            request = dict(prompt=record['template_response']['prompt'], n_predict=design['max_output_tokens'],
                temperature=0, seed=0, return_tokens=True, cache_prompt=False, json_schema=schema)
            check(f'call-{index}-exact_public_input_schema_raw_wire', paths[index].parent.name == f'call-{index:03d}'
                and record == agent['calls'][index] and record['index'] == index
                and record['messages'] == template['messages'] and record['template_request'] == template
                and record['native_request'] == request
                and record['settings'] == dict(max_tokens=design['max_output_tokens'], response_schema=schema))
            validate_native_response(request, record['native_response'])
            inference = record['inference']; response = record['native_response']
            check(f'call-{index}-exact_generated_reply_and_model_attribution', inference['text'] == response['content'] == decision['model_text']
                and inference['input_tokens'] == response['tokens_evaluated'] and inference['output_tokens'] == response['tokens_predicted']
                and inference['model'] == MODEL and inference['revision'] == REVISION
                and inference['compute_device'] == 'cpu' and inference['transport'] == 'native_llama_cpp'
                and inference['record'] == f'call-{index:03d}/record.json'
                and type(inference['seconds']) in (int, float) and math.isfinite(inference['seconds']) and inference['seconds'] > 0)
            check(f'call-{index}-same_actual_process', record['before'] == record['after']
                and record['before']['pid'] == proof['pid'] and record['before']['start_ticks'] == proof['start_ticks']
                and record['before']['command'] == runtime['native_command']
                and all(record['before'][k] is True for k in ('cpu_only', 'model_mapped', 'owns_loopback')))
            count = len(preflight['response']['tokens'])
            check(f'call-{index}-exact_native_prompt_budget', preflight['index'] == index and preflight['status'] == 'completed'
                and preflight['request'] == dict(content=request['prompt'], add_special=True, parse_special=True)
                and preflight['before'] == preflight['after'] == record['before']
                and preflight['capacity'] == capacity and preflight['max_output_tokens'] == request['n_predict']
                and preflight['prompt_tokens'] == preflight['actual_tokens_evaluated'] == response['tokens_evaluated'] == count
                and count+request['n_predict'] <= capacity and preflight['completion_response'] == response)
        token = read('token-review/qualification.json'); owner = read('token-command/owner.json')
        check('owned_structured_token_review_clean', owner['status'] == 'exited' and owner['returncode'] == 0
            and owner['stopped'] is True and owner.get('termination_signal') is None and not owner.get('interruption_signal')
            and owner['command'] == token_command(folder, design['model_service']))
        check('complete_actual_token_review', token['token_text_integrity_passed'] is True and token['inference_started'] is False
            and len(token['original_prefixes']) == 1 and len(token['assessments']) == len(records))
        required_token_inputs = {'tokenizer-requests.json'} | {'sources/'+name for name in run['source_sha256']}
        check('complete_admitted_source_token_review_inventory', required_token_inputs.issubset(token['input_sha256']))
        for name, sha in token['input_sha256'].items(): raw('token-review/'+name, sha)
        for name, sha in run['source_sha256'].items(): raw('token-review/sources/'+name, sha)
        prefix = token['original_prefixes'][0]
        check('all_and_only_original_call_copies', prefix['source'] == str((folder/'inference').relative_to(ROOT))
            and len(prefix['completed_call_prefix']) == len(records))
        for name, sha in prefix['metadata_sha256'].items(): raw('inference/'+name, sha)
        exchanges = read('token-review/tokenizer-requests.json')
        check('independent_tokenizer_deployment_metadata', tokenizer_binding(runtime, proof, records, token, exchanges))
        for index, (record, entry, assessment) in enumerate(zip(records, prefix['completed_call_prefix'], token['assessments'])):
            check(f'call-{index}-unchanged_original_token_copy', entry['source'] == str(paths[index].relative_to(ROOT))
                and entry['sha256'] == inputs[str(paths[index].relative_to(folder))]
                and raw('token-review/'+entry['path']) == paths[index].read_bytes())
            exchange = exchanges[3+index]
            actual = assess_text(record, exchange['response']['content'], vocabulary_size=token['vocabulary_size'],
                                 eos_id=token['eos_id'], eos_text=token['eos_text'])
            check(f'call-{index}-independent_full_structured_decode', exchange['route'] == '/detokenize'
                and exchange['payload'] == dict(tokens=record['native_response']['tokens'])
                and exchange['before'] == exchange['after'] == token['final_identity']
                and actual['token_text_integrity_passed'] is True and assessment == dict(record=entry['path'], assessment=actual))
        result = core['result']
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    passed = error is None and bool(checks) and all(c['passed'] for c in checks)
    return dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
        recorded_source_recommendation_completed=passed and bool(result and result['final'] and result['final']['kind'] == 'recommendation'),
        physical_execution_qualified=False, new_biological_discovery_qualified=False,
        empirical_prediction_qualified=False, causal_agent_benefit_qualified=False,
        terminal_supervisor_qualified=False, evaluator_only=True, never_agent_input=True,
        result=result, checks=checks, error=error, input_sha256=inputs, scope=__doc__)
