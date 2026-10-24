"""Synthetic CPU contract/wire fixtures; never actual inference or provenance."""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.cfps_actor_contract_v1 import V1, V2, get_contract
from labenv.cfps_action_codec_v1 import GYM_ABSTENTION_REASON
from labenv.cfps_contract_audit_v1 import audit_campaign, replay_episode
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv, TransferConfig
from labenv.cfps_structured_actor_v1 import command_schema
from labenv.cfps_structured_audit_v1 import audit_campaign as legacy_audit
from labenv.cfps_structured_tokens_v1 import assess_text
from tests import test_cfps_structured_actor_v1 as old_fixtures

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'.cache/active_learning_cell_free'
NEW_SOURCES = ['labenv/cfps_action_codec_v2.py', 'labenv/cfps_actor_contract_v1.py',
    'labenv/cfps_contract_audit_v1.py', 'scripts/run_cfps_contract_agent_v1.py',
    'scripts/review_cfps_contract_agent_v1.py', 'labenv/cfps_contract_terminal_v1.py',
    'scripts/review_cfps_contract_terminal_v1.py']


def episode(indices, config=None, contract_name=V2):
    config = config or TransferConfig()
    contract = get_contract(contract_name)
    env = CFPSLysateTransferEnv(SOURCE, config=config)
    obs, _ = env.reset(); initial = json.loads(obs['public_json'])
    agent = dict(status='completed', decisions=[])
    for index, action in enumerate(indices):
        public = json.loads(obs['public_json']); codec = contract.codec(public)
        projection = contract.projection(public); command = codec.decode(action)
        text = json.dumps(dict(explanation='Synthetic unit fixture; not actual inference.', command=command))
        obs, reward, terminated, truncated, info = env.step(action)
        agent['decisions'].append(dict(index=index, status='completed', observation=public,
            projection=projection, messages=contract.messages(projection), response_schema=command_schema(codec),
            model_text=text, explanation=json.loads(text)['explanation'], command=command, gym_index=action,
            step=dict(observation=obs, reward=reward, terminated=terminated, truncated=truncated, info=info)))
    final_public = json.loads(obs['public_json'])
    agent.update(final=final_public['final'], final_observation=final_public,
        stopped_for='agent_finalized' if final_public['final'] is not None else 'decision_budget_exhausted')
    return config, initial, agent


def write(folder, name, value):
    path = folder/name; path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2)+'\n')


def read(folder, name): return json.loads((folder/name).read_bytes())
def sha(folder, name): return hashlib.sha256((folder/name).read_bytes()).hexdigest()


def whole_fixture(folder, contract_name=V2):
    """Construct only temporary clearly UNIT-labelled fake wire records.

    Reuse the existing artificial source/metadata fixture, then construct the
    selected contract episode and every associated synthetic wire copy afresh.
    No actual campaign/evidence is read, altered, migrated or qualified.
    """
    old_fixtures.StructuredCFPSTests().whole_wire_fixture(folder)
    config, initial, agent = episode([336], contract_name=contract_name)
    old_agent = read(folder, 'agent.json'); record = old_agent['calls'][0]
    decision = agent['decisions'][0]; text = decision['model_text']
    record['messages'] = decision['messages']
    record['template_request']['messages'] = decision['messages']
    record['settings']['response_schema'] = decision['response_schema']
    record['native_request']['json_schema'] = decision['response_schema']
    record['native_response']['content'] = text
    record['inference']['text'] = text
    write(folder, 'inference/call-000/record.json', record)
    write(folder, 'token-review/prefixes/prefix-000/call-000/record.json', record)
    agent.update(model=old_agent['model'], revision=old_agent['revision'], calls=[record], attempted_native_calls=1)
    write(folder, 'agent.json', agent)
    preflight = read(folder, 'inference/context-preflights.json')
    preflight[0]['completion_response'] = record['native_response']
    write(folder, 'inference/context-preflights.json', preflight)
    design = read(folder, 'design.json')
    design.update(schema_version='cfps-contract-agent-design-1', actor_contract=contract_name,
                  configuration=asdict(config))
    write(folder, 'design.json', design)
    run = read(folder, 'run.json'); run['design_sha256'] = sha(folder, 'design.json')
    for name in NEW_SOURCES:
        raw = (ROOT/name).read_bytes(); run['source_sha256'][name] = hashlib.sha256(raw).hexdigest()
        for prefix in ('frozen', 'token-review/sources'):
            target = folder/prefix/name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
    write(folder, 'run.json', run)
    exchanges = read(folder, 'token-review/tokenizer-requests.json')
    exchanges[3]['response']['content'] = text+'<eos>'
    write(folder, 'token-review/tokenizer-requests.json', exchanges)
    token = read(folder, 'token-review/qualification.json')
    token['original_prefixes'][0]['completed_call_prefix'][0]['sha256'] = sha(folder, 'inference/call-000/record.json')
    token['assessments'][0]['assessment'] = assess_text(record, text+'<eos>', vocabulary_size=10, eos_id=9, eos_text='<eos>')
    token['input_sha256'] = {str(p.relative_to(folder/'token-review')): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (folder/'token-review').rglob('*') if p.is_file() and p.name != 'qualification.json'}
    write(folder, 'token-review/qualification.json', token)


class CFPSContractAgentTests(unittest.TestCase):
    def test_selected_unary_and_actual_fixed_execution_receipt_are_both_verified(self):
        for contract_name in (V1,V2):
            config, initial, agent = episode([336], contract_name=contract_name)
            assessed = replay_episode(SOURCE, config, agent, initial, actor_contract=contract_name)
            self.assertTrue(assessed['execution_integrity_passed'], assessed)
            self.assertEqual(agent['decisions'][0]['step']['info']['executed_command']['reason'], GYM_ABSTENTION_REASON)
            self.assertNotEqual(agent['decisions'][0]['explanation'], GYM_ABSTENTION_REASON)
            if contract_name == V2: self.assertEqual(agent['decisions'][0]['command'], {'action':'abstain'})

    def test_recommendation_refusals_caches_costs_and_exact_exhaustion_replay(self):
        cases = [([0,1,2,3,224,225], TransferConfig()),
                 ([225,0,0,1,2,224], TransferConfig(acquisition_budget=1,decision_budget=6))]
        for indices, config in cases:
            config, initial, agent = episode(indices, config)
            result = replay_episode(SOURCE, config, agent, initial, actor_contract=V2)
            self.assertTrue(result['execution_integrity_passed'], result)
        changed = deepcopy(agent); changed['decisions'].pop()
        self.assertFalse(replay_episode(SOURCE, config, changed, initial, actor_contract=V2)['execution_integrity_passed'])

    def test_replay_rejects_wrong_contract_receipt_schema_or_postfinal(self):
        config, initial, original = episode([336])
        self.assertFalse(replay_episode(SOURCE, config, original, initial, actor_contract=V1)['execution_integrity_passed'])
        for mutation in ('receipt','projection','schema','extra_reason','postfinal'):
            agent = deepcopy(original); d=agent['decisions'][0]
            if mutation == 'receipt': d['step']['info']['executed_command'] = {'action':'abstain'}
            elif mutation == 'projection': d['projection']['actor_contract'] = V1
            elif mutation == 'schema': d['response_schema']['properties']['command']['oneOf'].pop()
            elif mutation == 'extra_reason':
                value=json.loads(d['model_text']); value['command']['reason']=GYM_ABSTENTION_REASON; d['model_text']=json.dumps(value)
            else: agent['decisions'].append(deepcopy(d))
            self.assertFalse(replay_episode(SOURCE,config,agent,initial,actor_contract=V2)['execution_integrity_passed'],mutation)

    def test_full_unchanged_native_token_assessor_decodes_unary_schema_and_rejects_relabeling(self):
        _,_,agent=episode([336]); d=agent['decisions'][0]
        row=dict(settings=dict(max_tokens=512,response_schema=d['response_schema']),
            native_request=dict(n_predict=512,json_schema=d['response_schema']),
            native_response=dict(content=d['model_text'],tokens=[1,2,9],tokens_predicted=3,tokens_evaluated=10,stop_type='eos'),
            inference=dict(text=d['model_text']))
        original=deepcopy(row)
        self.assertTrue(assess_text(row,d['model_text']+'<eos>',vocabulary_size=10,eos_id=9,eos_text='<eos>')['token_text_integrity_passed'])
        self.assertEqual(row,original)
        self.assertFalse(assess_text(row,'changed explanation<eos>',vocabulary_size=10,eos_id=9,eos_text='<eos>')['token_text_integrity_passed'])

    def test_full_wire_both_contracts_and_old_audit_cannot_promote_new_records(self):
        for contract_name in (V1,V2):
            with tempfile.TemporaryDirectory(prefix='UNIT-cfps-contract-',dir=ROOT/'reports') as name:
                folder=Path(name); whole_fixture(folder,contract_name)
                result=audit_campaign(folder)
                self.assertTrue(result['execution_integrity_passed'],result)
                self.assertFalse(result['terminal_supervisor_qualified'])
                self.assertFalse(result['recorded_source_recommendation_completed'])
                self.assertFalse(legacy_audit(folder)['execution_integrity_passed'])

    def test_whole_wire_rejects_contract_prompt_schema_attempt_and_token_mutations(self):
        with tempfile.TemporaryDirectory(prefix='UNIT-cfps-contract-',dir=ROOT/'reports') as name:
            folder=Path(name); whole_fixture(folder)
            mutations=[('design.json',lambda d:d.update(actor_contract=V1)),
                ('inference/call-000/record.json',lambda d:d['messages'][0].update(content='Extra instruction.')),
                ('inference/call-000/record.json',lambda d:d['native_request']['json_schema']['properties'].pop('explanation')),
                ('agent.json',lambda d:d.update(attempted_native_calls=2)),
                ('token-review/qualification.json',lambda d:d.update(vocabulary_size=11)),
                ('inference/context-preflights.json',lambda d:d.clear())]
            for name,mutate in mutations:
                target=folder/name; raw=target.read_bytes(); value=json.loads(raw); mutate(value); write(folder,name,value)
                self.assertFalse(audit_campaign(folder)['execution_integrity_passed'],name)
                target.write_bytes(raw)

    def test_consistent_design_relabeling_cannot_promote_original_command_contract(self):
        with tempfile.TemporaryDirectory(prefix='UNIT-cfps-contract-',dir=ROOT/'reports') as name:
            folder=Path(name); whole_fixture(folder,V1)
            design=read(folder,'design.json'); design['actor_contract']=V2; write(folder,'design.json',design)
            run=read(folder,'run.json'); run['design_sha256']=sha(folder,'design.json'); write(folder,'run.json',run)
            result=audit_campaign(folder)
            self.assertFalse(result['execution_integrity_passed'])
            checks={c['name']:c['passed'] for c in result['checks']}
            self.assertFalse(checks['independent_environment_and_scientific_replay'])

    def test_coordinated_transitive_source_omission_from_manifest_and_frozen_tree_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='UNIT-cfps-contract-',dir=ROOT/'reports') as name:
            folder=Path(name); whole_fixture(folder)
            missing='labenv/cfps_transfer_agent_v1.py'
            run=read(folder,'run.json'); run['source_sha256'].pop(missing); write(folder,'run.json',run)
            (folder/'frozen'/missing).unlink(); (folder/'token-review/sources'/missing).unlink()
            token=read(folder,'token-review/qualification.json'); token['input_sha256'].pop('sources/'+missing)
            write(folder,'token-review/qualification.json',token)
            result=audit_campaign(folder)
            self.assertFalse(result['execution_integrity_passed'])
            checks={c['name']:c['passed'] for c in result['checks']}
            self.assertFalse(checks['required_sources_and_complete_captured_python_inventory'])


if __name__=='__main__': unittest.main()
