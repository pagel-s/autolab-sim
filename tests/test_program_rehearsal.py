"""Tool/split/transport tests only; fixture callbacks are not physical rollouts."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.program_rehearsal_reservation import generate_cases,validate_reservation,public_profiles
from labenv.program_rehearsal_agent import ProgramRehearsalAgent,digest
from labenv.cpu_inference_recording import RecordedCPUModel

ROOT=Path(__file__).resolve().parents[1]
RESERVATION=ROOT/'configs/experiments/program-rehearsal-reservation-v2.json'


def bank():return json.loads(RESERVATION.read_text())
def stop_program():return dict(schema_version='scientific-program-1',entry='end',max_steps=2,max_commands=1,nodes=dict(end=dict(kind='stop')))
def public_fixture(value=0.):
    return dict(schema_version='native-rehearsal-evidence-4',scope='Transport fixture only, not simulated physical execution.',
        worlds=[dict(id=i,observations=[dict(type='external_support_sensor',force_N=value+i)],completed=False)for i in range(4)],execution_error=None,physics_steps=123)


class ToolFixtureModel:
    def __init__(self,actions,proposals=()):self.actions=iter(actions);self.proposals=iter(proposals);self.calls=[]
    def infer(self,messages,**settings):
        self.calls.append(dict(messages=deepcopy(messages),settings=deepcopy(settings)));prompt=messages[-1]['content']
        if prompt.startswith('In one or two'):text='Choose the requested fixture tool.'
        elif prompt.startswith('Select one'):
            selected=next(self.actions);menu=json.loads(messages[1]['content'])['choices']
            found=[int(i)for i,v in menu.items()if all(v.get(k)==value for k,value in selected.items())]
            if len(found)!=1:raise AssertionError('Fixture tool missing or ambiguous')
            text=json.dumps(dict(choice=found[0]))
        else:text=next(self.proposals)
        return dict(text=text,input_tokens=11,output_tokens=3)


class ProgramReservationTests(unittest.TestCase):
    def test_frozen_samples_reconstruct_and_hide_seeds_and_evaluation(self):
        data=validate_reservation(bank());public=public_profiles(data)
        self.assertEqual(len(public),2);text=json.dumps(public)
        self.assertNotIn('seed',text);self.assertNotIn('cases',text);self.assertNotIn(data['evaluation']['public']['id'],text)
        for row in data['profiles']+[data['evaluation']]:
            for case in row['cases']['cases']:self.assertNotIn(repr(case['support_height_delta_m']),text)
        prior=json.loads((ROOT/'configs/experiments/room-program-v1-evaluation.json').read_text());validate_reservation(data,prior)

    def test_changed_realization_or_overlapping_case_is_rejected(self):
        data=bank();data['profiles'][0]['cases']['cases'][0]['support_height_delta_m']+=1e-8
        with self.assertRaises(ValueError):validate_reservation(data)
        data=bank();row=data['profiles'][0];data['evaluation']=deepcopy(row)
        data['evaluation']['cases']['split']='evaluation'
        with self.assertRaises(ValueError):validate_reservation(data)
        data=bank();prior=deepcopy(data['profiles'][0]['cases']);prior['cases'][0]['id']='renamed-old-case'
        with self.assertRaises(ValueError):validate_reservation(data,prior)

    def test_nonphysical_ranges_and_private_sampler_fields_are_rejected(self):
        for mode in ('out_of_domain','nan','boolean_seed','private_field','path'):
            data=bank();row=data['profiles'][0]
            if mode=='out_of_domain':row['public']['strata'][0]['lower']=-1.
            elif mode=='nan':row['public']['strata'][0]['upper']=float('nan')
            elif mode=='boolean_seed':row['seed']=True
            elif mode=='private_field':row['public']['seed']=row['seed']
            else:row['public']['id']='../../escape'
            with self.subTest(mode=mode),self.assertRaises(ValueError):validate_reservation(data)


class ProgramRehearsalToolTests(unittest.TestCase):
    def run_agent(self,actions,physical,proposals=(),**settings):
        model=ToolFixtureModel(actions,proposals)
        with tempfile.TemporaryDirectory()as tmp:
            agent=ProgramRehearsalAgent(model,Path(tmp)/'agent.json',dict(goal='A public scientific goal.'),stop_program(),public_profiles(bank()),physical,**settings)
            result=agent.run();return result,deepcopy(agent.report),model.calls

    def test_selected_rehearsals_revisions_and_reopening_older_records(self):
        calls=[];initial=stop_program();revised=stop_program();revised['max_steps']=3
        def physical(program,profile,index):calls.append((deepcopy(program),profile,index));return public_fixture(index)
        actions=[dict(tool='rehearse_program',profile='broad_alignment'),dict(tool='read_rehearsal_record',rehearsal=0,world=2),
            dict(tool='revise_program'),dict(tool='rehearse_program',profile='near_pan_alignment'),
            dict(tool='read_rehearsal_record',rehearsal=0,world=2),dict(tool='execute_final')]
        result,report,inferences=self.run_agent(actions,physical,[json.dumps(revised)])
        self.assertEqual(result,revised);self.assertEqual(len(calls),2);self.assertEqual(calls[0][0],initial);self.assertEqual(calls[1][0],revised)
        self.assertEqual(report['inspection_receipts'][-1]['previous_reads'],1)
        last=report['decisions'][-1]['context'];self.assertEqual(last['last_requested_public_record'],public_fixture(0)['worlds'][2])
        self.assertEqual(len(last['rehearsal_catalog']),2);self.assertFalse(report['physical_qualification']);self.assertFalse(report['scientific_validity_evaluated'])
        self.assertEqual(len(inferences),13)

    def test_finalization_can_skip_all_rehearsals_and_has_no_inserted_operations(self):
        def physical(*args):raise AssertionError('Unrequested physical execution')
        result,report,_=self.run_agent([dict(tool='execute_final')],physical)
        self.assertEqual(result,stop_program());self.assertEqual(report['rehearsals'],[]);self.assertEqual(len(report['versions']),1)

    def test_invalid_revision_is_preserved_without_repair_and_agent_can_finalize_old_program(self):
        result,report,_=self.run_agent([dict(tool='revise_program'),dict(tool='execute_final')],lambda *args:None,['{"nodes":[]}'])
        self.assertEqual(result,stop_program());self.assertEqual(len(report['versions']),1)
        self.assertEqual(report['decisions'][0]['public_result']['reason'],'program_syntax')
        self.assertEqual(report['decisions'][0]['calls'][-1]['inference']['text'],'{"nodes":[]}')

    def test_reread_before_execution_and_reused_profile_are_explicit_refusals(self):
        physical=[]
        def run(program,profile,index):physical.append(profile);return public_fixture()
        actions=[dict(tool='read_rehearsal_record',rehearsal=0,world=1),dict(tool='rehearse_program',profile='broad_alignment'),
            dict(tool='rehearse_program',profile='broad_alignment'),dict(tool='execute_final')]
        _,report,_=self.run_agent(actions,run)
        self.assertEqual(physical,['broad_alignment']);self.assertEqual(report['decisions'][0]['public_result']['reason'],'no_completed_rehearsal')
        self.assertEqual(report['decisions'][2]['public_result']['reason'],'frozen_profile_already_consumed')
        self.assertIn(dict(tool='execute_final'),report['decisions'][3]['choices'])

    def test_rehearsal_budget_does_not_force_recovery_or_another_execution(self):
        called=[]
        def physical(program,profile,index):called.append(profile);return public_fixture()
        actions=[dict(tool='rehearse_program',profile='broad_alignment'),dict(tool='rehearse_program',profile='near_pan_alignment'),dict(tool='execute_final')]
        _,report,_=self.run_agent(actions,physical,max_rehearsals=1)
        self.assertEqual(len(called),1);self.assertEqual(report['decisions'][1]['public_result']['reason'],'rehearsal_budget_exhausted')

    def test_decision_budget_never_inserts_finalization(self):
        model=ToolFixtureModel([dict(tool='read_rehearsal_record',rehearsal=0,world=1)])
        with tempfile.TemporaryDirectory()as tmp:
            agent=ProgramRehearsalAgent(model,Path(tmp)/'agent.json',dict(goal='Task'),stop_program(),public_profiles(bank()),lambda *args:None,max_decisions=1)
            with self.assertRaises(ValueError):agent.run()
            self.assertEqual(agent.report['status'],'failed');self.assertNotIn('final_program',agent.report)

    def test_future_cases_and_raw_seed_bank_never_enter_public_context(self):
        def physical(*args):return public_fixture()
        _,report,_=self.run_agent([dict(tool='rehearse_program',profile='broad_alignment'),dict(tool='read_rehearsal_record',rehearsal=0,world=0),dict(tool='execute_final')],physical)
        text=json.dumps([row['context']for row in report['decisions']]);data=bank()
        for row in data['profiles']+[data['evaluation']]:
            self.assertNotIn(str(row['seed']),text)
            for case in row['cases']['cases']:self.assertNotIn(case['id'],text);self.assertNotIn(repr(case['support_height_delta_m']),text)
        with tempfile.TemporaryDirectory()as tmp,self.assertRaises(ValueError):
            ProgramRehearsalAgent(ToolFixtureModel([]),Path(tmp)/'agent.json',dict(goal='Task'),stop_program(),bank()['profiles'],physical)

    def test_private_or_unfinished_physical_payload_is_not_released_to_revision(self):
        for mode in ('score','error','extra','wrong_world'):
            bad=public_fixture()
            if mode=='score':bad['worlds'][0]['scientifically_valid']=True
            elif mode=='error':bad['execution_error']='unfinished'
            elif mode=='extra':bad['unreleased_seed']=1234
            else:bad['worlds'][0]['id']=2
            with self.subTest(mode=mode),tempfile.TemporaryDirectory()as tmp:
                agent=ProgramRehearsalAgent(ToolFixtureModel([dict(tool='rehearse_program',profile='broad_alignment')]),Path(tmp)/'agent.json',dict(goal='Task'),stop_program(),public_profiles(bank()),lambda *args:bad)
                with self.assertRaises(ValueError):agent.run()
                self.assertEqual(agent.report['rehearsals'],[])


class RecordingFixture:
    model_id='fixture_cpu_model'
    def __init__(self,service,*,bad=False,error=False):self.service=service;self.bad=bad;self.error=error;self.calls=0
    def infer(self,messages,**settings):
        self.calls+=1
        if self.error:raise TimeoutError('Fixture transport failed; no retry allowed')
        request=dict(model=self.model_id,messages=messages,temperature=0,max_tokens=settings['max_tokens'])
        raw=json.dumps(request).encode();path=self.service/'requests/call-0002.json';path.parent.mkdir(parents=True);path.write_bytes(raw)
        row=dict(call=2,request='requests/call-0002.json',request_sha256=hashlib.sha256(raw).hexdigest(),request_messages_sha256=hashlib.sha256(json.dumps(messages,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest(),response='reply',usage=dict(prompt_tokens=5,completion_tokens=1),compute_device='cuda'if self.bad else'cpu',thinking=False,generated_token_ids=[1])
        unrelated=deepcopy(row);unrelated['call']=1;unrelated['response']='other actor'
        (self.service/'calls.jsonl').write_text(json.dumps(unrelated)+'\n'+json.dumps(row)+'\n')
        return dict(text='reply',input_tokens=5,output_tokens=1)


class CPUInferencePrefixTests(unittest.TestCase):
    def test_only_exact_completed_actor_call_is_copied(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);service=root/'service';service.mkdir();model=RecordingFixture(service);guards=[]
            actor=RecordedCPUModel(model,service,root/'actor',lambda:guards.append(True))
            actor.infer([dict(role='user',content='A public request')],max_tokens=10)
            rows=[json.loads(s)for s in(actor.output/'calls.jsonl').read_text().splitlines()]
            self.assertEqual([r['call']for r in rows],[2]);self.assertEqual(len(guards),2)
            self.assertEqual((actor.output/'requests/call-0002.json').read_bytes(),(service/'requests/call-0002.json').read_bytes())

    def test_foreign_device_or_transport_failure_never_becomes_completed_inference(self):
        for error in (False,True):
            with self.subTest(error=error),tempfile.TemporaryDirectory()as tmp:
                root=Path(tmp);service=root/'service';service.mkdir();model=RecordingFixture(service,bad=True,error=error)
                actor=RecordedCPUModel(model,service,root/'actor',lambda:None)
                with self.assertRaises((ValueError,TimeoutError)):actor.infer([dict(role='user',content='Request')],max_tokens=10)
                self.assertEqual(model.calls,1);self.assertEqual(actor.records,[])


if __name__=='__main__':unittest.main()
