"""CPU source/interface fixtures only; no mocked call is an actual model result."""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import itertools
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.cfps_action_codec_v1 import CFPSActionCodecV1, GYM_ABSTENTION_REASON
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv, TransferConfig
from labenv.cfps_structured_actor_v1 import (StructuredCPUModel, command_schema, decision_messages,
    parse_decision, public_projection, validate_native_response, validate_schema)
from labenv.cfps_lysate_transfer_v1 import TransferSources
from labenv.cfps_structured_audit_v1 import MODEL, MODEL_SHA256, REVISION, audit_campaign, replay_episode, token_command
from labenv.cfps_structured_tokens_v1 import assess_text
from labenv.quantized_cpu_inference import NativeCPUModel

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'.cache/active_learning_cell_free'


def fixture_episode(indices, config=None):
    config = config or TransferConfig()
    env = CFPSLysateTransferEnv(SOURCE, config=config)
    obs, _ = env.reset(); initial = json.loads(obs['public_json'])
    agent = dict(status='completed', decisions=[])
    for index, action in enumerate(indices):
        public = json.loads(obs['public_json']); codec = CFPSActionCodecV1(public)
        projection = public_projection(public)
        text = json.dumps(dict(explanation='Synthetic unit fixture, not an actual model result.', command=codec.decode(action)))
        obs, reward, terminated, truncated, info = env.step(action)
        agent['decisions'].append(dict(index=index, status='completed', observation=public, projection=projection,
            messages=decision_messages(projection), response_schema=command_schema(codec), model_text=text,
            explanation=json.loads(text)['explanation'], command=codec.decode(action), gym_index=action,
            step=dict(observation=obs, reward=reward, terminated=terminated, truncated=truncated, info=info)))
    final_public = json.loads(obs['public_json'])
    agent.update(final=final_public['final'], final_observation=final_public,
                 stopped_for='agent_finalized' if final_public['final'] is not None else 'decision_budget_exhausted')
    return config, initial, agent


class StructuredCFPSTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        env = CFPSLysateTransferEnv(SOURCE)
        obs, _ = env.reset(); cls.public = json.loads(obs['public_json'])
        cls.codec = CFPSActionCodecV1(cls.public)

    def test_full_schema_admits_all337_and_exactly_existing_cross_product(self):
        schema = command_schema(self.codec)
        actual = []
        for branch in schema['properties']['command']['oneOf']:
            fields = branch['required']
            for values in itertools.product(*(branch['properties'][field]['enum'] for field in fields)):
                command = dict(zip(fields, values)); actual.append(self.codec.encode(command))
        self.assertEqual(sorted(actual), list(range(337)))
        for command in self.codec.commands():
            value = dict(explanation='Unit fixture.', command=command)
            validate_schema(schema, value)
            self.assertEqual(parse_decision(json.dumps(value), self.codec), value)

    def test_projection_retains_all111_compositions_without_numeric_menu(self):
        p = public_projection(self.public)
        self.assertEqual(len(p['conditioning_table']), 111)
        self.assertNotIn('complete_menu', p)
        self.assertNotIn('recipe_index', p['conditioning_columns'])
        self.assertEqual(p['command_interface']['number_of_commands'], 337)
        ids = [r['recipe_id'] for r in self.public['candidate_recipes']]
        self.assertEqual([row[0] for row in p['conditioning_table']], ids)
        for values in p['conditioning_table']:
            row = dict(zip(p['conditioning_columns'], values))
            composition = dict(p['composition_constant_fields'])
            for field, levels in p['composition_levels'].items(): composition[field] = levels[row[field]]
            self.assertEqual(composition, self.public['conditioning_observations']['recipes'][row['recipe_id']]['composition'])
        self.assertTrue(all(v == dict(controls=None, recipes={}) for v in p['acquired_target_observations'].values()))
        poisoned = deepcopy(self.public); poisoned['private_future_oracle'] = 'must never project'
        self.assertEqual(public_projection(poisoned), p)
        messages = decision_messages(p)
        self.assertEqual(json.loads(messages[1]['content']), p)

    def test_currentness_history_and_full_recipe_ids_follow_only_actual_evidence(self):
        env = CFPSLysateTransferEnv(SOURCE); obs, _ = env.reset()
        for action in [224, 0, 2, 2]: obs, *_ = env.step(action)
        public = json.loads(obs['public_json']); p = public_projection(public)
        self.assertEqual(p['data_revision'], 2)
        self.assertFalse(p['last_requested_analysis_current'])
        self.assertEqual(list(p['acquired_target_observations']['PS']['recipes']), [self.codec.decode(2)['recipe_id']])
        self.assertTrue(p['all_prior_actions'][-1]['cached'])
        self.assertEqual(p['all_prior_actions'][-1]['new_acquisitions'], 0)
        self.assertNotIn('choice', p['all_prior_actions'][-1])
        obs, *_ = env.step(224)
        self.assertTrue(public_projection(json.loads(obs['public_json']))['last_requested_analysis_current'])

    def test_refusal_does_not_filter_schema_or_repair_policy(self):
        config, initial, agent = fixture_episode([225, 0, 0, 1, 2, 224], TransferConfig(acquisition_budget=1, decision_budget=6))
        result = replay_episode(SOURCE, config, agent, initial)
        self.assertTrue(result['execution_integrity_passed'], result)
        self.assertEqual(result['result']['acquisitions_spent'], 1)
        self.assertIsNone(result['result']['final'])
        self.assertTrue(all(d['response_schema'] == command_schema(self.codec) for d in agent['decisions']))
        self.assertEqual(agent['decisions'][0]['step']['info']['public_response']['outcome'], 'refused_unacquired_evidence')
        self.assertEqual(agent['decisions'][3]['step']['info']['public_response']['outcome'], 'refused_budget_exhausted')

    def test_supported_recommendation_and_reward_independently_replay(self):
        config, initial, agent = fixture_episode([0, 1, 2, 3, 224, 225])
        result = replay_episode(SOURCE, config, agent, initial)
        self.assertTrue(result['execution_integrity_passed'], result)
        self.assertEqual(result['result']['final']['kind'], 'recommendation')
        self.assertEqual(result['result']['acquisitions_spent'], 4)
        self.assertFalse(result['actual_model_wire_assessed'])

    def test_abstention_protocol_reason_not_relabeled_as_explanation(self):
        config, initial, agent = fixture_episode([336])
        result = replay_episode(SOURCE, config, agent, initial)
        self.assertTrue(result['execution_integrity_passed'], result)
        self.assertEqual(result['result']['final']['reason'], GYM_ABSTENTION_REASON)
        self.assertNotEqual(agent['decisions'][0]['explanation'], GYM_ABSTENTION_REASON)

    def test_replay_rejects_short_exhaustion_postfinal_and_changed_evidence_or_reward(self):
        config, initial, original = fixture_episode([224, 224], TransferConfig(decision_budget=2))
        for mutation in ['short', 'reward', 'input', 'schema']:
            agent = deepcopy(original)
            if mutation == 'short': agent['decisions'].pop()
            elif mutation == 'reward': agent['decisions'][0]['step']['reward'] = 3.
            elif mutation == 'input': agent['decisions'][0]['observation']['private_answer'] = 'not originally observed'
            else: agent['decisions'][0]['response_schema']['properties']['command']['oneOf'].pop()
            self.assertFalse(replay_episode(SOURCE, config, agent, initial)['execution_integrity_passed'], mutation)
        config, initial, agent = fixture_episode([336])
        agent['decisions'].append(deepcopy(agent['decisions'][0]))
        self.assertFalse(replay_episode(SOURCE, config, agent, initial)['execution_integrity_passed'])

    def test_contexts_budgets_and_costs_are_configurable_not_inferred(self):
        for conditioning, targets in [('PS', ('DH5', 'AB')), ('DH5', ('AB', 'PS'))]:
            config = TransferConfig(conditioning=conditioning, targets=targets, acquisition_budget=2,
                                    decision_budget=3, acquisition_cost=.2, decision_cost=.03)
            config, initial, agent = fixture_episode([0, 0, 1], config)
            result = replay_episode(SOURCE, config, agent, initial)
            self.assertTrue(result['execution_integrity_passed'], result)
            self.assertEqual(result['result']['acquisitions_spent'], 2)

    def test_malformed_duplicate_extra_and_unsupported_commands_fail_without_repair(self):
        valid = dict(explanation='Unit fixture.', command=self.codec.decode(2))
        bad = [json.dumps(valid)[:-1], '{"explanation":"a","explanation":"b","command":{"action":"analyze"}}',
               json.dumps(dict(valid, extra=True)), json.dumps(dict(valid, explanation='')),
               json.dumps(dict(valid, explanation='x'*801)), json.dumps(dict(valid, command={'action':'analyze','context':'PS'})),
               json.dumps(dict(valid, command={'action':'recommend','recipe_id':'recipe-prefix'})),
               json.dumps(dict(valid, command={'action':'acquire_controls','context':'AB'}))]
        for text in bad:
            with self.subTest(text=text[:80]), self.assertRaises(ValueError): parse_decision(text, self.codec)

    def token_fixture(self):
        text = json.dumps(dict(explanation='Synthetic token fixture; not actual inference.', command=self.codec.decode(224)))
        schema = command_schema(self.codec)
        return dict(settings=dict(max_tokens=512, response_schema=schema),
            native_request=dict(n_predict=512, json_schema=schema),
            native_response=dict(content=text, tokens=[1, 2, 9], tokens_predicted=3, tokens_evaluated=10, stop_type='eos'),
            inference=dict(text=text))

    def test_full_structured_token_bytes_and_schema_are_checked_without_editing_row(self):
        row = self.token_fixture(); original = deepcopy(row)
        decoded = row['native_response']['content']+'<eos>'
        result = assess_text(row, decoded, vocabulary_size=10, eos_id=9, eos_text='<eos>')
        self.assertTrue(result['token_text_integrity_passed'])
        self.assertEqual(row, original)
        changed = deepcopy(row); changed['native_response']['tokens'][0] = 10
        self.assertFalse(assess_text(changed, decoded, vocabulary_size=10, eos_id=9, eos_text='<eos>')['token_text_integrity_passed'])
        self.assertFalse(assess_text(row, 'different valid-ID decode', vocabulary_size=10, eos_id=9, eos_text='<eos>')['token_text_integrity_passed'])
        changed = deepcopy(row)
        value = json.loads(changed['native_response']['content']); value['explanation'] = 'Substituted explanation.'
        changed['native_response']['content'] = changed['inference']['text'] = json.dumps(value)
        self.assertFalse(assess_text(changed, decoded, vocabulary_size=10, eos_id=9, eos_text='<eos>')['token_text_integrity_passed'])
        changed = deepcopy(row); changed['settings']['response_schema'] = {}
        with self.assertRaises(ValueError): assess_text(changed, decoded, vocabulary_size=10, eos_id=9, eos_text='<eos>')

    def test_structured_client_retains_actual_route_payloads_and_failed_json_no_retry(self):
        # Explicit transport fixture: no service process, HTTP, model or token
        # generation is started. Whole-campaign audit cannot qualify this fixture.
        for malformed in (False, True):
            with tempfile.TemporaryDirectory() as directory:
                model = StructuredCPUModel.__new__(StructuredCPUModel)
                model.output = Path(directory); model.records = []; model.preflights = []
                model.capacity = 16384; model.model_id = 'unit-fixture'; model.revision = 'not-a-model-result'
                model.identity = lambda: {'unit_fixture': True}
                routes = []
                text = json.dumps(dict(explanation='Unit fixture.', command=self.codec.decode(224)))
                if malformed: text = text[:-1]
                def transport(instance, route, payload):
                    routes.append((route, deepcopy(payload)))
                    if route == '/apply-template': return {'prompt': json.dumps(payload['messages'])}
                    if route == '/tokenize': return {'tokens': [1]*10}
                    if route == '/completion': return dict(content=text, tokens=[1, 2, 9], tokens_predicted=3, tokens_evaluated=10, stop_type='eos')
                    raise AssertionError(route)
                with patch.object(NativeCPUModel, 'http', transport):
                    if malformed:
                        with self.assertRaises(ValueError): model.infer_command(decision_messages(public_projection(self.public)), self.codec)
                    else:
                        model.infer_command(decision_messages(public_projection(self.public)), self.codec)
                self.assertEqual([r[0] for r in routes], ['/apply-template', '/tokenize', '/completion'])
                row = json.loads((Path(directory)/'call-000/record.json').read_text())
                self.assertEqual(row['native_request'], routes[-1][1])
                self.assertEqual(row['native_response']['content'], text)
                self.assertEqual(row['status'], 'failed' if malformed else 'completed')
                self.assertEqual(len(model.records), 0 if malformed else 1)
                self.assertEqual(len(list(Path(directory).glob('call-*'))), 1)

    def test_prompt_overflow_stops_before_completion_without_trimming(self):
        with tempfile.TemporaryDirectory() as directory:
            model = StructuredCPUModel.__new__(StructuredCPUModel)
            model.output = Path(directory); model.records = []; model.preflights = []
            model.capacity = 16384; model.model_id = 'unit-fixture'; model.revision = 'not-a-model-result'
            model.identity = lambda: {'unit_fixture': True}
            routes = []
            def transport(instance, route, payload):
                routes.append(route)
                if route == '/apply-template': return {'prompt': 'Exact untrimmed unit fixture prompt'}
                if route == '/tokenize': return {'tokens': [1]*16384}
                raise AssertionError('No completion permitted after overflow')
            with patch.object(NativeCPUModel, 'http', transport), self.assertRaises(ValueError):
                model.infer_command(decision_messages(public_projection(self.public)), self.codec)
            self.assertEqual(routes, ['/apply-template', '/tokenize'])
            row = json.loads((Path(directory)/'call-000/record.json').read_text())
            self.assertEqual(row['status'], 'failed')
            self.assertEqual(row['native_request']['prompt'], 'Exact untrimmed unit fixture prompt')
            self.assertEqual(len(model.records), 0)

    def whole_wire_fixture(self, folder):
        """Self-consistent temporary arithmetic fixture, not generated evidence.

        The assessor establishes recorded consistency, not cryptographic model
        generation; terminal owner qualification remainsFalse even here.
        """
        def write(name, value):
            path = folder/name; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(value, indent=2)+'\n')
        def sha(name): return hashlib.sha256((folder/name).read_bytes()).hexdigest()
        config, initial, agent = fixture_episode([336])
        sources = TransferSources(SOURCE)
        source_names = ['scripts/run_cfps_structured_agent_v1.py', 'scripts/review_cfps_structured_agent_v1.py',
            'scripts/qualify_cfps_structured_tokens_v1.py', 'labenv/cfps_structured_actor_v1.py',
            'labenv/cfps_structured_audit_v1.py', 'labenv/cfps_structured_tokens_v1.py',
            'labenv/cfps_action_codec_v1.py', 'labenv/cfps_gym_v1.py', 'labenv/cfps_lysate_transfer_v1.py',
            'labenv/cfps_lysate_transfer_audit_v1.py', 'labenv/quantized_cpu_inference.py', 'labenv/__init__.py',
            'labenv/cfps_transfer_agent_v1.py', 'labenv/cfps_transfer_agent_audit_v1.py',
            'labenv/native_token_assessment.py', 'labenv/owned_command.py', 'labenv/biology_repeat_validation.py',
            'labenv/adaptive_source_closure_v3.py', 'labenv/adaptive_source_closure_v2.py',
            'vendor/llama.cpp-cpu/tools/server/server-context.cpp', 'vendor/llama.cpp-cpu/tools/server/README.md',
            'vendor/llama.cpp-cpu/common/json-schema-to-grammar.cpp']
        source_sha = {}; input_sha = {}
        for name in source_names:
            raw = (ROOT/name).read_bytes(); target = folder/'frozen'/name
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
            source_sha[name] = hashlib.sha256(raw).hexdigest()
            target = folder/'token-review/sources'/name
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        for entry in sources.provenance.values():
            name = '.cache/active_learning_cell_free/'+entry['member']
            raw = (ROOT/name).read_bytes(); target = folder/'frozen'/name
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
            input_sha[name] = hashlib.sha256(raw).hexdigest()
        service = folder/'UNIT-FIXTURE-NOT-A-SERVICE'
        write('design.json', dict(schema_version='cfps-structured-design-1', configuration=asdict(config),
            actual_actor=True, max_output_tokens=512, source_manifest_sha256=sources.manifest_sha256, model_service=str(service)))
        write('initial-public.json', initial)
        write('run.json', dict(status='completed_unassessed', physical_execution=False, new_empirical_experiments=0,
            fresh_simulated_preparations=0, source_sha256=source_sha, input_sha256=input_sha,
            design_sha256=sha('design.json'), initial_public_sha256=sha('initial-public.json'), unit_fixture_only=True))
        identity = dict(pid=42, start_ticks=123, command=['UNIT-FIXTURE', '-m', 'not-a-real-model.gguf', '--ctx-size', '16384'],
                        cpu_only=True, model_mapped=True, owns_loopback=True)
        metadata = dict(runtime=dict(model=MODEL, revision=REVISION, model_sha256=MODEL_SHA256,
            compute_device='cpu', native_pid=42, native_start_ticks=123, native_command=identity['command']),
            proof=dict(pid=42, start_ticks=123), preparation=dict(gguf_sha256=MODEL_SHA256))
        for name, value in [('runtime.json', metadata['runtime']), ('ready-proof.json', metadata['proof']), ('preparation.json', metadata['preparation'])]:
            write('inference/'+name, value)
            write('token-review/prefixes/prefix-000/'+name, value)
        decision = agent['decisions'][0]
        text = decision['model_text']
        template = dict(messages=decision['messages'], chat_template_kwargs=dict(enable_thinking=False))
        request = dict(prompt='UNIT FIXTURE TEMPLATE RESPONSE; NOT ACTUAL INFERENCE', n_predict=512, temperature=0,
            seed=0, return_tokens=True, cache_prompt=False, json_schema=decision['response_schema'])
        response = dict(content=text, tokens=[1, 2, 9], tokens_predicted=3, tokens_evaluated=10, stop_type='eos')
        inference = dict(text=text, seconds=.1, input_tokens=10, output_tokens=3, model=MODEL,
            revision=REVISION, compute_device='cpu', transport='native_llama_cpp', record='call-000/record.json')
        record = dict(index=0, status='completed', messages=decision['messages'], settings=dict(max_tokens=512,
            response_schema=decision['response_schema']), before=identity, after=identity, template_request=template,
            template_response=dict(prompt=request['prompt']), native_request=request, native_response=response, inference=inference)
        write('inference/call-000/record.json', record)
        write('token-review/prefixes/prefix-000/call-000/record.json', record)
        agent.update(model=MODEL, revision=REVISION, calls=[record], attempted_native_calls=1)
        write('agent.json', agent)
        write('inference/context-preflights.json', [dict(index=0, status='completed', capacity=16384, max_output_tokens=512,
            request=dict(content=request['prompt'], add_special=True, parse_special=True), before=identity, after=identity,
            response=dict(tokens=[1]*10), prompt_tokens=10, actual_tokens_evaluated=10, completion_response=response)])
        exchanges = []
        def exchange(method, route, payload, reply):
            exchanges.append(dict(method=method, route=route, payload=payload, response=reply, before=identity, after=identity))
        exchange('GET', '/props', None, dict(model_alias=MODEL, model_path='not-a-real-model.gguf', eos_token='<eos>'))
        exchange('GET', '/v1/models', None, dict(data=[dict(id=MODEL, meta=dict(n_vocab=10))]))
        exchange('POST', '/tokenize', dict(content='<eos>', add_special=False, parse_special=True), dict(tokens=[9]))
        exchange('POST', '/detokenize', dict(tokens=[1, 2, 9]), dict(content=text+'<eos>'))
        write('token-review/tokenizer-requests.json', exchanges)
        copied = dict(path='prefixes/prefix-000/call-000/record.json', source=str((folder/'inference/call-000/record.json').relative_to(ROOT)),
                      sha256=sha('inference/call-000/record.json'))
        token = dict(token_text_integrity_passed=True, inference_started=False, model=MODEL, revision=REVISION,
            model_sha256=MODEL_SHA256, vocabulary_size=10, eos_id=9, eos_text='<eos>', final_identity=identity,
            original_prefixes=[dict(source=str((folder/'inference').relative_to(ROOT)),
                metadata_sha256={name: sha('inference/'+name) for name in ('runtime.json','ready-proof.json','preparation.json')},
                completed_call_prefix=[copied])],
            assessments=[dict(record=copied['path'], assessment=assess_text(record, text+'<eos>', vocabulary_size=10, eos_id=9, eos_text='<eos>'))])
        token['input_sha256'] = {str(p.relative_to(folder/'token-review')): hashlib.sha256(p.read_bytes()).hexdigest()
                                for p in (folder/'token-review').rglob('*') if p.is_file()}
        write('token-review/qualification.json', token)
        write('token-command/owner.json', dict(status='exited', returncode=0, stopped=True, command=token_command(folder, service)))

    def test_whole_wire_replay_rejects_schema_deployment_prefix_and_source_mutations(self):
        with tempfile.TemporaryDirectory(prefix='UNIT-FIXTURE-cfps-structured-', dir=ROOT/'reports') as name:
            folder = Path(name); self.whole_wire_fixture(folder)
            result = audit_campaign(folder)
            self.assertTrue(result['execution_integrity_passed'], result)
            self.assertFalse(result['recorded_source_recommendation_completed'])
            self.assertFalse(result['terminal_supervisor_qualified'])
            mutations = [('inference/call-000/record.json', lambda d: d['native_request']['json_schema']['properties'].pop('explanation')),
                         ('inference/context-preflights.json', lambda d: d.clear()),
                         ('token-review/qualification.json', lambda d: d.update(vocabulary_size=11)),
                         ('agent.json', lambda d: d.update(attempted_native_calls=2)),
                         ('run.json', lambda d: d['source_sha256'].pop('labenv/cfps_action_codec_v1.py')),
                         ('run.json', lambda d: d['source_sha256'].pop('labenv/cfps_transfer_agent_v1.py'))]
            for path, mutate in mutations:
                target = folder/path; raw = target.read_bytes(); value = json.loads(raw); mutate(value)
                target.write_text(json.dumps(value))
                assessed = audit_campaign(folder)
                self.assertFalse(assessed['execution_integrity_passed'], path)
                target.write_bytes(raw)


if __name__ == '__main__': unittest.main()
