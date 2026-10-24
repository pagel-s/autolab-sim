"""Independent source-only CFPS actor replay, native wire and tokenizer audit.

Execution integrity may pass for an unresolved bounded policy. Scientific
recommendation, recorded-data regret, physical execution and discovery differ.
"""
from pathlib import Path
import hashlib
import json

from .cfps_lysate_transfer_v1 import LysateTransferCampaign, TransferSources
from .cfps_lysate_transfer_audit_v1 import assess_transcript
from .cfps_transfer_agent_v1 import project_public, selected_action, decision_messages, choice_messages
from .native_token_assessment import assess_text
from .quantized_cpu_inference import audit_wire

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'qwen3-30b-a3b-cpu-q4km-native'
REVISION = 'e4d4bafdfb96a411a163846265362aceb0b9c63a'


def campaign_command(folder, service):
    return [str(ROOT/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
            str(ROOT/'scripts/run_cfps_transfer_agent_v1.py'), '--output', str(Path(folder).resolve()),
            '--service', str(Path(service).resolve())]


def token_command(folder, service):
    return [str(ROOT/'vendor/IsaacLab/.venv/bin/python'), '-u', str(ROOT/'scripts/qualify_native_token_integrity.py'),
            '--output', str(Path(folder).resolve()/'token-review'), '--service', str(Path(service).resolve()),
            '--wire', str(Path(folder).resolve()/'inference')]


def tokenizer_binding(runtime, proof, records, token, exchanges):
    props, models, eos = exchanges[:3]
    command = runtime['native_command']
    entries = [v for v in models['response']['data'] if v['id'] == MODEL]
    if len(entries) != 1: return False
    vocabulary = entries[0]['meta']['n_vocab']
    eos_text = props['response']['eos_token']; eos_tokens = eos['response']['tokens']
    if len(eos_tokens) != 1 or type(eos_tokens[0]) is not int or not 0 <= eos_tokens[0] < vocabulary: return False
    return (props['method'] == models['method'] == 'GET' and props['route'] == '/props' and models['route'] == '/v1/models'
        and props['response']['model_alias'] == runtime['model'] == MODEL
        and props['response']['model_path'] == command[command.index('-m')+1]
        and eos['method'] == 'POST' and eos['route'] == '/tokenize'
        and eos['payload'] == dict(content=eos_text, add_special=False, parse_special=True)
        and token['vocabulary_size'] == vocabulary and token['eos_id'] == eos_tokens[0] and token['eos_text'] == eos_text
        and token['model'] == runtime['model'] == MODEL and token['revision'] == runtime['revision'] == REVISION
        and token['model_sha256'] == runtime['model_sha256']
        and token['final_identity']['pid'] == proof['pid'] and token['final_identity']['start_ticks'] == proof['start_ticks']
        and token['final_identity']['command'] == command
        and all(r['before'] == r['after'] == token['final_identity'] for r in records)
        and all(e['before'] == e['after'] == token['final_identity'] for e in exchanges)
        and all(e['route'] in ('/props', '/v1/models', '/tokenize', '/detokenize') for e in exchanges))


def audit_campaign(folder):
    folder = Path(folder).resolve()
    checks, inputs = [], {}
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def raw(name, expected=None):
        path = (folder/name).resolve()
        if not path.is_relative_to(folder): raise ValueError('Evidence escaped campaign')
        data = path.read_bytes(); sha = hashlib.sha256(data).hexdigest(); inputs[str(name)] = sha
        if expected is not None and sha != expected: raise ValueError('Captured bytes changed: '+str(name))
        return data
    def read(name, expected=None): return json.loads(raw(name, expected))
    error, result = None, None
    try:
        run = read('run.json')
        design = read('design.json', run['design_sha256'])
        check('completed_recorded_data_only', run['status'] == 'completed_unassessed' and run['physical_execution'] is False
              and run['new_empirical_experiments'] == run['fresh_simulated_preparations'] == 0)
        check('fixed_predeclared_budgets_and_source_partition', design['acquisition_budget'] == 8 and design['decision_budget'] == 14
              and design['conditioning'] == 'AB' and design['targets'] == ['PS', 'DH5'])
        for name, sha in {**run['source_sha256'], **run['input_sha256']}.items(): raw('frozen/'+name, sha)
        sources = TransferSources(folder/'frozen/.cache/active_learning_cell_free')
        check('exact_reconstructed_source_manifest', design['source_manifest_sha256'] == sources.manifest_sha256)
        campaign = LysateTransferCampaign(sources, acquisition_budget=8)
        initial = read('initial-public.json', run['initial_public_sha256'])
        check('original_pinned_initial_public_partition', initial == campaign.observe())
        agent = read('agent.json')
        check('actual_pinned_local_model', agent['model'] == MODEL and agent['revision'] == REVISION)
        wire = audit_wire(folder/'inference', agent['calls'], model=MODEL, revision=REVISION)
        check('all_actual_native_requests_and_replies', wire['execution_integrity_passed'])
        paths = sorted((folder/'inference').glob('call-*/record.json'))
        records = [read(str(path.relative_to(folder))) for path in paths]
        runtime = read('inference/runtime.json')
        proof = read('inference/ready-proof.json')
        command = runtime['native_command']
        capacity = int(command[command.index('--ctx-size')+1])
        check('actual_recorded_runtime_capacity', capacity == 16384 and runtime['native_pid'] == proof['pid']
              and runtime['native_start_ticks'] == proof['start_ticks'])
        check('no_incomplete_attempts_omitted', len(records) == len(agent['calls']) == 2*len(agent['decisions'])
              and bool(records) and all(r['status'] == 'completed' for r in records))
        preflights = read('inference/context-preflights.json')
        check('one_native_context_preflight_per_actual_call', len(preflights) == len(records))
        for i, (record, preflight) in enumerate(zip(records, preflights)):
            request = record['native_request']; n = len(preflight['response']['tokens'])
            check(f'call-{i}-exact_native_tokenizer_preflight', preflight['index'] == i and preflight['status'] == 'completed'
                  and preflight['request'] == dict(content=request['prompt'], add_special=True, parse_special=True)
                  and preflight['before'] == preflight['after'] == record['before']
                  and preflight['capacity'] == capacity and preflight['max_output_tokens'] == request['n_predict']
                  and preflight['prompt_tokens'] == preflight['actual_tokens_evaluated'] == record['native_response']['tokens_evaluated'] == n
                  and n+request['n_predict'] <= capacity and preflight['completion_response'] == record['native_response'])
        check('bounded_actual_decisions', 0 < len(agent['decisions']) <= 14)
        for i, decision in enumerate(agent['decisions']):
            check(f'decision-{i}-no_postfinal_action', campaign.final is None)
            before = campaign.observe(); projection = project_public(before)
            rationale, choice = agent['calls'][2*i:2*i+2]
            messages = decision_messages(projection, i, 14)
            check(f'decision-{i}-exact_public_projection_and_actual_model_input', decision['index'] == i
                  and decision['status'] == 'completed' and decision['observation'] == before
                  and decision['projection'] == projection and rationale['messages'] == messages
                  and rationale['settings'] == dict(max_tokens=192)
                  and choice['messages'] == choice_messages(messages, rationale['inference']['text'])
                  and choice['settings'] == dict(max_tokens=64, allowed_outputs=[json.dumps(dict(choice=n)) for n in range(337)]))
            selected = json.loads(choice['inference']['text'])['choice']
            action = selected_action(before, selected, rationale['inference']['text'])
            response = campaign.apply(action)
            check(f'decision-{i}-exact_actual_choice_and_source_release', decision['choice'] == selected
                  and decision['action'] == action and decision['response'] == response
                  and decision['rationale'] == rationale['inference']['text'])
        expected_stop = 'agent_finalized' if campaign.final is not None else 'decision_budget_exhausted'
        check('no_truncated_prefix_called_budget_exhaustion', agent['stopped_for'] == expected_stop
              and (campaign.final is not None or len(agent['decisions']) == 14))
        check('exact_final_record', agent['final'] == campaign.final and agent['final_observation'] == campaign.observe())
        transcript = read('transcript.json')
        check('exact_source_only_transcript', transcript == dict(configuration=dict(acquisition_budget=8, conditioning='AB', targets=['PS','DH5']),
              initial_observation=initial, events=campaign.events, final_observation=campaign.observe()))
        core = assess_transcript(sources, transcript)
        # An unresolved14-decision policy legitimately fails the base contract's
        # terminal-finalization check. Retain it; do not mislabel a short prefix.
        check('independent_acquisition_replay_and_arithmetic', core['error'] is None and all(c['passed'] for c in core['checks']
              if c['name'] != 'terminal_recommendation_or_abstention')
              and (core['execution_integrity_passed'] or campaign.final is None and len(agent['decisions']) == 14))
        token = read('token-review/qualification.json')
        owner = read('token-command/owner.json')
        check('owned_tokenizer_review_exited_cleanly', owner['status'] == 'exited' and owner['returncode'] == 0
              and owner['stopped'] is True and owner.get('termination_signal') is None and not owner.get('interruption_signal')
              and owner['command'] == token_command(folder, design['model_service']))
        check('whole_actual_call_set_token_verified', token['token_text_integrity_passed'] is True and token['inference_started'] is False
              and len(token['original_prefixes']) == 1 and len(token['assessments']) == len(records))
        for name, sha in token['input_sha256'].items(): raw('token-review/'+name, sha)
        prefix = token['original_prefixes'][0]
        check('all_and_only_original_wire_calls', prefix['source'] == str((folder/'inference').relative_to(ROOT))
              and len(prefix['completed_call_prefix']) == len(records))
        for name, sha in prefix['metadata_sha256'].items(): raw('inference/'+name, sha)
        exchanges = read('token-review/tokenizer-requests.json')
        props, models, eos = exchanges[:3]
        entries = [v for v in models['response']['data'] if v['id'] == MODEL]
        if len(entries) != 1: raise ValueError('Actual native tokenizer model metadata required')
        vocabulary = entries[0]['meta']['n_vocab']
        eos_text = props['response']['eos_token']
        eos_tokens = eos['response']['tokens']
        if len(eos_tokens) != 1 or type(eos_tokens[0]) is not int or not 0 <= eos_tokens[0] < vocabulary:
            raise ValueError('Actual single-token EOS required')
        eos_id = eos_tokens[0]
        check('independent_actual_tokenizer_metadata_and_all_call_deployment_identity', tokenizer_binding(runtime, proof, records, token, exchanges))
        for i, (original, entry, assessment) in enumerate(zip(records, prefix['completed_call_prefix'], token['assessments'])):
            original_path = paths[i]
            check(f'call-{i}-exact_token_copy', entry['source'] == str(original_path.relative_to(ROOT))
                  and entry['sha256'] == inputs[str(original_path.relative_to(folder))]
                  and raw('token-review/'+entry['path']) == original_path.read_bytes())
            exchange = exchanges[3+i]
            decoded = exchange['response']['content']
            actual = assess_text(original, decoded, vocabulary_size=vocabulary, eos_id=eos_id, eos_text=eos_text)
            check(f'call-{i}-independent_actual_token_decode', exchange['route'] == '/detokenize'
                  and exchange['payload'] == dict(tokens=original['native_response']['tokens'])
                  and exchange['before'] == exchange['after'] == token['final_identity']
                  and actual['token_text_integrity_passed'] is True and assessment == dict(record=entry['path'], assessment=actual))
        result = dict(final=campaign.final, stopped_for=agent['stopped_for'], decisions=len(agent['decisions']),
                      actual_model_calls=len(records), acquisitions_spent=campaign.spent, source_contract_assessment=core)
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    passed = error is None and bool(checks) and all(c['passed'] for c in checks)
    return dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
                recorded_source_recommendation_completed=passed and bool(result and result['final'] and result['final']['kind'] == 'recommendation'),
                physical_execution_qualified=False, new_biological_discovery_qualified=False,
                empirical_prediction_qualified=False, causal_agent_benefit_qualified=False,
                terminal_supervisor_qualified=False, evaluator_only=True, never_agent_input=True,
                result=result, checks=checks, error=error, input_sha256=inputs, scope=__doc__)
