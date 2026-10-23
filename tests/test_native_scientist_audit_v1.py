"""Adversarial scientific/interface evidence, independent of an Isaac runtime."""
from copy import deepcopy
import json
import hashlib
from pathlib import Path
import tempfile
import unittest

from integrations.arena.native_scientist_audit_v1 import (
    actor_checks, body_checks, checks_pass, digest, physical_checks,
    public_projection, reconstructed_state, token_checks, sdk_checks,
)
from labenv.native_token_assessment import assess_text
from labenv.native_scientist_actor_v1 import SYSTEM, TASK
from labenv.native_skill_protocol import public_state


NETWORK = dict(transfer=dict(source='prep', destination='balance'),
    spatial_instrument=dict(station='compression', archive_station='archive'),
    stations=[dict(id='prep',sample_position_m=[0,0,.8]),dict(id='balance',sample_position_m=[1,0,.8]),
              dict(id='compression',sample_position_m=[2,0,.8]),dict(id='archive',sample_position_m=[3,0,.8])])


def event(outcome, step=0, **fields):
    return dict(world=0, epoch=1, step=step, outcome=outcome, **fields)


def initial():
    return dict(epoch=1,ready=True,awaiting_action=False,running=False,done=False,
        loaded_station='prep',support_revision=0,mass=None,assay=None,
        last_action_result=None,last_physical_completion=None)


def actor_record(status='unresolved_budget'):
    return dict(schema_version='native-scientist-actor-1',status=status,task=deepcopy(TASK),
                clock_policy='decision_boundary_hold',decisions=[],deliveries=[],calls=[])


def add_choice(actor, code, observation, *, step, count, status='idle', reason=None):
    i=len(actor['decisions']);request_id=f'native-world-0-epoch-1-request-{i}'
    history=[dict(request_id=r['request_id'],choice=r.get('choice'),status=r['status']) for r in actor['decisions']]
    payload=dict(task=TASK,request=dict(id=request_id,world=0,epoch=1,event_count=count),public_observation=observation,prior_choices=history)
    messages=[dict(role='system',content=SYSTEM),dict(role='user',content=json.dumps(payload,sort_keys=True,allow_nan=False))]
    context=dict(world=0,event_count=count,step=step,observation=observation)
    inference=dict(text=json.dumps(dict(choice=code)),record=f'call-{i:03d}/record.json')
    row=dict(index=i,request_id=request_id,world=0,epoch=1,event_count=count,step_before=step,step_after=step,
        observation_sha256=digest(observation),context_sha256=digest(context),context_after_sha256=digest(context),
        observation=deepcopy(observation),messages=messages,status='selected',choice=code,inference=inference,wall_seconds=.2)
    actor['decisions'].append(row)
    actor['calls'].append(dict(index=i,status='completed',messages=deepcopy(messages),
        settings=dict(max_tokens=64,allowed_outputs=[json.dumps(dict(choice=j),sort_keys=True) for j in range(10)]),inference=deepcopy(inference)))
    names=['idle','start_delivery','weigh','inspect_support','withdraw_support','transfer_to_balance',
           'transfer_to_compression','compress_8_percent','accept_and_archive','stop_unresolved']
    receipt=dict(world=0,epoch=1,code=code,step=step+(8 if code==0 else 0),event_count=count,status=status)
    if code==0:receipt['native_action_buffer']=[[0.]]
    else:receipt.update(action=names[code],observation=deepcopy(observation))
    if reason:receipt['reason']=reason
    actor['deliveries'].append(dict(decision_index=i,request_id=request_id,world=0,epoch=1,code=code,
        step=receipt['step'],event_count=count,receipt=receipt))
    return receipt


def transfer(station, step):
    position=next(s['sample_position_m'] for s in NETWORK['stations'] if s['id']==station)
    return [event('bilateral_grasp',step,finger_forces_N=[.02,.03]),event('lift_verified',step+8,measured_lift_m=.08),
        event('verified_deposit',step+16,station=station,error_m=.001,support_force_N=.07,finger_contact_N=.0001,sample_position_m=position)]


class NativeScientistIndependentAuditTests(unittest.TestCase):
    def test_all_idle_choices_are_retained_unresolved_without_reference_sequence(self):
        actor=actor_record();events=[event('episode_started')];obs=public_state(initial(),events,NETWORK)
        for i in range(14):add_choice(actor,0,obs,step=8*i,count=1)
        self.assertTrue(checks_pass(actor_checks(actor,events,[],NETWORK,execution_status='unresolved_budget')))
        shorter=deepcopy(actor)
        for key in ('decisions','deliveries','calls'):shorter[key].pop()
        self.assertFalse(checks_pass(actor_checks(shorter,events,[],NETWORK,execution_status='unresolved_budget')))

    def test_ready_state_refusal_does_not_require_or_invent_a_physical_event(self):
        actor=actor_record();events=[event('episode_started')];state=initial();obs=public_state(state,events,NETWORK)
        receipt=add_choice(actor,2,obs,step=0,count=1,status='refused',reason='another_physical_skill_is_active_or_episode_is_terminal')
        state['last_action_result']={k:receipt[k] for k in ('world','epoch','step','code','action','status','reason')}
        for i in range(1,14):add_choice(actor,0,public_state(state,events,NETWORK),step=8*i,count=1)
        self.assertTrue(checks_pass(actor_checks(actor,events,[receipt],NETWORK,execution_status='unresolved_budget')))
        wrong=deepcopy(actor);wrong['deliveries'][0]['receipt']['reason']='balance_requires_physically_verified_balance_custody'
        self.assertFalse(checks_pass(actor_checks(wrong,events,[wrong['deliveries'][0]['receipt']],NETWORK,execution_status='unresolved_budget')))

    def inspection_fixture(self):
        actor=actor_record('completed');events=[event('episode_started'),event('workflow_requested'),*transfer('balance',100),event('awaiting_scientific_action',400)]
        first=add_choice(actor,1,public_state(initial(),events[:1],NETWORK),step=0,count=1,status='delivery_started')
        state=initial();state.update(ready=False,running=True,awaiting_action=True,loaded_station='balance')
        completion={k:first[k] for k in ('world','epoch','step','code','action','status')};completion.update(status='physical_skill_completed',step=400)
        state.update(last_action_result=completion,last_physical_completion=deepcopy(completion))
        second=add_choice(actor,3,public_state(state,events,NETWORK),step=408,count=6,status='skill_enqueued')
        events.extend([event('scientific_skill_enqueued',408,action='inspect_support',command=dict(kind='inspect')),
            event('support_observation',408,external_support_force_N=.03,revision=0),event('awaiting_scientific_action',416)])
        complete={k:second[k] for k in ('world','epoch','step','code','action','status')};complete.update(status='physical_skill_completed',step=416)
        state.update(last_action_result=complete,last_physical_completion=deepcopy(complete))
        third=add_choice(actor,9,public_state(state,events,NETWORK),step=424,count=9,status='stopped_unresolved')
        events.append(event('stopped_unresolved',424))
        return actor,events,[first,second,third]

    def test_actual_delivery_inspection_then_explicit_unresolved_is_a_valid_prefix(self):
        actor,events,actions=self.inspection_fixture()
        result=actor_checks(actor,events,actions,NETWORK,execution_status='completed')
        self.assertTrue(checks_pass(result),[r for r in result if not r['passed']])
        episode=dict(completed_step=424,operational_success=False,terminal_evaluation=dict(status='unresolved',scientifically_valid=None))
        checks,outcome=physical_checks(events,NETWORK,.008,episode)
        self.assertTrue(checks_pass(checks),checks);self.assertEqual(outcome,'unresolved_agent')

    def test_same_step_inspection_cannot_leak_into_its_own_request(self):
        actor,events,actions=self.inspection_fixture();bad=deepcopy(actor)
        bad['decisions'][1]['observation']['external_support_sensor']=deepcopy(actor['decisions'][2]['observation']['external_support_sensor'])
        self.assertFalse(checks_pass(actor_checks(bad,events,actions,NETWORK,execution_status='completed')))

    def test_choice_delivery_or_inference_clock_cannot_be_substituted(self):
        actor,events,actions=self.inspection_fixture()
        for mutation in ('clock','choice','world','menu','reply'):
            bad=deepcopy(actor)
            if mutation=='clock':bad['decisions'][1]['step_after']+=8
            elif mutation=='choice':bad['deliveries'][1]['code']=4
            elif mutation=='world':bad['deliveries'][1]['receipt']['world']=1
            elif mutation=='menu':bad['calls'][1]['settings']['allowed_outputs'].pop()
            else:bad['calls'][1]['inference']['text']='{"choice": 4}'
            self.assertFalse(checks_pass(actor_checks(bad,events,actions,NETWORK,execution_status='completed')),mutation)

    def test_unrequested_physical_diagnosis_or_assay_is_not_hidden_by_terminal_status(self):
        actor,events,actions=self.inspection_fixture()
        extra=deepcopy(events);extra.insert(8,event('support_withdrawal_started',408))
        self.assertFalse(checks_pass(actor_checks(actor,extra,actions,NETWORK,execution_status='completed')))

    def test_custody_invalidates_support_even_when_timestamps_match(self):
        events=[event('support_observation',10,external_support_force_N=.03,revision=0),event('bilateral_grasp',10)]
        state=initial();state.update(loaded_station=None)
        self.assertFalse(public_projection(state,events,NETWORK)['external_support_sensor']['current'])

    def test_archived_invalid_science_remains_invalid_not_an_integrity_failure(self):
        events=[event('episode_started'),event('workflow_requested'),*transfer('balance',100)]
        quality=dict(robot_clear=True,finger_force_N=.0001,sampling_hz=30,required_stable_samples=15,stable_samples=15,
            force_span_fraction=.001,max_force_span_fraction=.02,motion_speed_limit_m_s=.001,observed_linear_speed_m_s=.0001,sample_position_m=[1,0,.8])
        events.extend([event('mass',200,mass_kg=.004,revision=0,quality=quality),*transfer('compression',300)])
        result=dict(elastic_strain_energy_J=.01,within_declared_domain=True)
        events.extend([event('assay',400,job_id='world-0-epoch-1-job-1',result=result),event('result_accepted',408,mass_kg=.004,revision=0,energy_J=.01),*transfer('archive',500),event('workflow_complete',600,archive_station='archive')])
        episode=dict(completed_step=600,operational_success=True,final_sample_position_m=[3,0,.8],terminal_evaluation=dict(
            scientifically_valid=False,true_body_mass_kg=.008,measured_mass_kg=.004,revision=0,job_id='world-0-epoch-1-job-1',elastic_energy_J=.01,relative_mass_error=.5))
        checks,outcome=physical_checks(events,NETWORK,.008,episode)
        self.assertTrue(checks_pass(checks),checks);self.assertEqual(outcome,'invalid_science')
        episode['terminal_evaluation']['scientifically_valid']=True
        self.assertFalse(checks_pass(physical_checks(events,NETWORK,.008,episode)[0]))

    def test_missing_contact_cannot_be_replaced_by_a_nominal_destination(self):
        events=[event('episode_started'),event('workflow_requested'),*transfer('balance',100)]
        events[-1]['finger_contact_N']=.02
        self.assertFalse(checks_pass(physical_checks(events,NETWORK,.008)[0]))
        events[-1]['finger_contact_N']=.0001;events[-3]['finger_forces_N']=[0,.03]
        self.assertFalse(checks_pass(physical_checks(events,NETWORK,.008)[0]))

    def test_mass_and_inertia_are_actual_finite_readbacks_not_terminal_truth(self):
        before=dict(step=0,mass_kg=[.008],inertia_kg_m2=[[1e-6,0,0,0,2e-6,0,0,0,3e-6]],source='Actual PhysX root_view.get_masses/get_inertias')
        record=dict(body_readbacks=dict(before=before,after={**deepcopy(before),'step':100}))
        checks,mass=body_checks(record);self.assertTrue(checks_pass(checks));self.assertEqual(mass,.008)
        record['body_readbacks']['after']['mass_kg'][0]=.004
        self.assertFalse(checks_pass(body_checks(record)[0]))
        record['body_readbacks']['after']['mass_kg'][0]=.008
        record['body_readbacks']['before']['inertia_kg_m2'][0][0]=-1e-6
        self.assertFalse(checks_pass(body_checks(record)[0]))


class NativeScientistTokenPrefixTests(unittest.TestCase):
    def run_case(self, mutation=None):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);folder=root/'reports/run';tokens=folder/'token-review';wire=folder/'model-wire'
            wire.mkdir(parents=True);tokens.mkdir()
            def save(path,data):
                path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data))
            runtime=dict(model='model',revision='revision',model_sha256='model-sha',native_command=['server','-m','/model.gguf'])
            save(folder/'token-command/owner.json',dict(status='exited',returncode=0,stopped=True,
                command=[str(root/'vendor/IsaacLab/.venv/bin/python'),'-u',str(root/'scripts/qualify_native_token_integrity.py'),
                         '--output',str(tokens),'--service',str(root/'reports/service'),'--wire',str(wire)]))
            proof=dict(pid=100,start_ticks=1234)
            metadata={'runtime.json':runtime,'ready-proof.json':proof,'preparation.json':{'gguf_sha256':'model-sha'}}
            for name,value in metadata.items():save(wire/name,value);save(tokens/'prefixes/prefix-000'/name,value)
            identity=dict(pid=100,start_ticks=1234,command=runtime['native_command'],model_mapped=True,cpu_only=True,owns_loopback=True)
            row=dict(index=0,status='completed',native_request=dict(n_predict=4),native_response=dict(content='Hi',tokens=[1,2],tokens_predicted=2,tokens_evaluated=3,stop_type='eos'),inference=dict(text='Hi'))
            source=wire/'call-000/record.json';copied=tokens/'prefixes/prefix-000/call-000/record.json'
            save(source,row);save(copied,row)
            entry=dict(path=str(copied.relative_to(tokens)),source=str(source.relative_to(root)),sha256=hashlib.sha256(copied.read_bytes()).hexdigest())
            prefix=dict(source=str(wire.relative_to(root)),metadata_sha256={n:hashlib.sha256((wire/n).read_bytes()).hexdigest() for n in metadata},completed_call_prefix=[entry])
            requests=[]
            def request(method,route,payload,response):requests.append(dict(method=method,route=route,payload=payload,response=response,before=deepcopy(identity),after=deepcopy(identity)))
            request('GET','/props',None,dict(model_alias='model',model_path='/model.gguf',eos_token='<eos>'))
            request('GET','/v1/models',None,dict(data=[dict(id='model',meta=dict(n_vocab=10))]))
            request('POST','/tokenize',dict(content='<eos>',add_special=False,parse_special=True),dict(tokens=[2]))
            request('POST','/detokenize',dict(tokens=[1,2]),dict(content='Hi<eos>'))
            assessment=assess_text(row,'Hi<eos>',vocabulary_size=10,eos_id=2,eos_text='<eos>')
            q=dict(token_text_integrity_passed=True,inference_started=False,physics_started=False,scientific_success_qualified=False,generation_authentication_qualified=False,
                input_sha256={},model='model',revision='revision',model_sha256='model-sha',final_identity=identity,vocabulary_size=10,eos_id=2,eos_text='<eos>',
                original_prefixes=[prefix],assessments=[dict(record=entry['path'],assessment=assessment)],retained_mutations=[dict(name=n,rejected=True) for n in ('out_of_vocabulary_token','substituted_valid_vocabulary_token','changed_native_and_agent_text')])
            actor=dict(calls=[deepcopy(row)],decisions=[{}])
            if mutation=='valid_ids_wrong_text':requests[-1]['response']['content']='Xi<eos>'
            elif mutation=='successful_prefix_only':actor['calls'].append(deepcopy(row));actor['decisions'].append({})
            elif mutation=='copied_call_substitution':changed=deepcopy(row);changed['inference']['text']='Xi';save(copied,changed)
            elif mutation=='other_generation':requests[-1]['after']['start_ticks']+=1
            elif mutation=='generation_route':requests[-1]['route']='/completion'
            save(tokens/'qualification.json',q);save(tokens/'tokenizer-requests.json',requests)
            return token_checks(folder,root,tokens,actor,lambda p:json.loads(p.read_text()))

    def test_full_exact_terminal_token_prefix_is_required(self):
        self.assertTrue(checks_pass(self.run_case()))
        self.assertFalse(checks_pass(self.run_case('successful_prefix_only')))

    def test_actual_decoded_valid_token_ids_must_match_the_exact_reply(self):
        self.assertFalse(checks_pass(self.run_case('valid_ids_wrong_text')))
        self.assertFalse(checks_pass(self.run_case('copied_call_substitution')))

    def test_token_review_cannot_change_generation_or_call_generation_route(self):
        self.assertFalse(checks_pass(self.run_case('other_generation')))
        with self.assertRaises(ValueError):self.run_case('generation_route')


class NativeScientistSDKBindingTests(unittest.TestCase):
    def test_other_isaac_installation_cannot_substitute_for_actual_arena_manager(self):
        paths={
            'isaaclab_arena.environments.isaaclab_arena_manager_based_env':'vendor/IsaacLab-Arena/isaaclab_arena/environments/isaaclab_arena_manager_based_env.py',
            'isaaclab_arena.environments.arena_env_builder':'vendor/IsaacLab-Arena/isaaclab_arena/environments/arena_env_builder.py',
            'isaaclab_arena.evaluation.policy_runner':'vendor/IsaacLab-Arena/isaaclab_arena/evaluation/policy_runner.py',
            'isaaclab.envs.manager_based_rl_env':'vendor/IsaacLab-Arena/submodules/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py'}
        record=dict(actual_sdk_sources={m:dict(path=p,sha256=f'hash-{i}') for i,(m,p) in enumerate(paths.items())})
        admission=dict(sdk_sha256={r['path']:r['sha256'] for r in record['actual_sdk_sources'].values()})
        self.assertTrue(checks_pass(sdk_checks(admission,record)))
        wrong=deepcopy(record);wrong['actual_sdk_sources']['isaaclab.envs.manager_based_rl_env']['path']='vendor/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py'
        self.assertFalse(checks_pass(sdk_checks(admission,wrong)))
        substituted=deepcopy(admission);substituted['sdk_sha256']={r['path']:r['sha256'] for r in wrong['actual_sdk_sources'].values()}
        self.assertFalse(checks_pass(sdk_checks(substituted,wrong)))


if __name__=='__main__':unittest.main()
