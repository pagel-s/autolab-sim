"""Hand-authored native records and test-only replies; no physical/model claims."""
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.native_source_run_assessment_v2 import (
    actor_checks, assess_prefix, reconstructed_public, request_expectation)
from labenv.scientific_skill_actor_v2 import source_actor
from test_native_source_workflow_audit_v1 import episode_fixture

NETWORK = dict(transfer=dict(source='preparation', destination='balance'),
    subsequent_transfers=[dict(source='balance',destination='compression'),dict(source='compression',destination='archive')],
    additional_transfers=[dict(source='compression',destination='balance'),dict(source='balance',destination='archive')],
    stations=[dict(id='balance',sample_position_m=[0.,0.,1.]),dict(id='compression',sample_position_m=[1.,0.,1.]),
              dict(id='archive',sample_position_m=[2.,0.,1.])],
    spatial_instrument=dict(station='compression',archive_station='archive',open_crosshead_z_m=1.3),
    compression_guard=dict(closed_z_m=1.1,open_z_m=1.4))


class WireShapedStub:
    """Intentionally synthetic; wrapper tests must separately require real wire."""
    def __init__(self, choices):self.choices=iter(choices);self.records=[]
    def infer(self,messages,**settings):
        i=len(self.records)
        value=dict(text=json.dumps({'choice':next(self.choices)}),input_tokens=120,output_tokens=5,record=f'call-{i:03d}/record.json')
        self.records.append(dict(index=i,status='completed',messages=deepcopy(messages),settings=deepcopy(settings),inference=deepcopy(value)))
        return value


def actor_fixture(root, choices, *, terminal=False):
    actor=source_actor(WireShapedStub(choices),root/'actor.json')
    events=[dict(world=0,epoch=1,step=0,outcome='episode_started',initial_support='shared')]
    actions=[];buffers=[];clocks=[]
    step=0
    for i,choice in enumerate(choices):
        before=deepcopy(events)
        observation=reconstructed_public(before,actor.record['deliveries'],NETWORK,1)
        context=dict(world=0,event_count=len(before),step=step,observation=observation)
        actor.choose(context,lambda:deepcopy(context))
        status,reason,kind,command=request_expectation(choice,observation,NETWORK) if choice else ('idle',None,None,None)
        receipt=dict(world=0,epoch=1,code=choice,status=status,step=step,event_count=len(before))
        if choice:
            receipt.update(action=observation['actions'][choice]['name'],observation=deepcopy(observation))
            if reason:receipt['reason']=reason
            actions.append(deepcopy(receipt))
        consumed=dict(world=0,epoch=1,code=choice,step=step,sdk_step=step+1,
            raw_actions=[[float(choice)]],processed_actions=[[float(choice)]],
            scientific_action_start=len(actions)-int(choice!=0),scientific_action_end=len(actions))
        receipt.update(native_action_buffer=[[float(choice)]],native_consumption=deepcopy(consumed))
        actor.delivered(i,receipt);buffers.append(consumed)
        clocks.append(dict(decision_index=i,world=0,epoch=1,actual_acknowledgment_step=step+8,
            actual_decimation=8,consumed_step=step,delivery_index=i))
        if kind:
            e=dict(world=0,epoch=1,step=step,outcome=kind)
            if kind in ('scientific_skill_enqueued','scientific_action_refused'):e['action']=observation['actions'][choice]['name']
            if kind=='scientific_action_refused':e['reason']=reason
            if kind=='scientific_skill_enqueued':e['command']=command
            events.append(e)
        if status=='delivery_started':
            events.extend([dict(world=0,epoch=1,step=step+16,outcome='bilateral_grasp',finger_forces_N=[.1,.1]),
                dict(world=0,epoch=1,step=step+24,outcome='lift_verified',measured_lift_m=.08),
                dict(world=0,epoch=1,step=step+32,outcome='verified_deposit',station='balance',sample_position_m=[0.,0.,1.],error_m=0.,support_force_N=.03,finger_contact_N=0.),
                dict(world=0,epoch=1,step=step+40,outcome='awaiting_scientific_action')])
            step+=48
        else:step+=8
    actor.finish('completed' if terminal else 'unresolved_budget')
    return deepcopy(actor.record),events,actions,buffers,clocks


class NativeSourceRunAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    def checked(self, fixture):
        actor,events,actions,buffers,clocks=fixture
        return actor_checks(actor,events,actions,buffers,clocks,NETWORK,execution_status=actor['status'])
    def test_ready_state_model_abstention_is_valid_prefix_without_fake_measurement_or_archive(self):
        fixture=actor_fixture(self.root,[9],terminal=True)
        self.assertTrue(all(c['passed'] for c in self.checked(fixture)),self.checked(fixture))
        world=dict(id=0,epoch=1,events=fixture[1],completed_step=0,operational_success=False,
            terminal_evaluation=dict(status='unresolved',scientifically_valid=None))
        value=assess_prefix(world,NETWORK,{},self.root,self.root,lambda p:None,completed_episode=world)
        self.assertEqual(value['outcome'],'unresolved_agent');self.assertIsNone(value['scientifically_valid'])
        self.assertFalse(value['archive_verified']);self.assertEqual(value['source_retrievals'],[])
    def test_fourteen_actual_idle_or_refused_choices_end_without_inserted_scientific_action(self):
        fixture=actor_fixture(self.root,[0,8,7,2,0,5,6,4,3,8,7,0,0,0])
        self.assertTrue(all(c['passed'] for c in self.checked(fixture)),self.checked(fixture))
        world=dict(id=0,epoch=1,events=fixture[1])
        value=assess_prefix(world,NETWORK,{},self.root,self.root,lambda p:None)
        self.assertEqual(value['outcome'],'open_prefix');self.assertIsNone(value['scientifically_valid'])
        self.assertEqual(value['custody_transfers'],0)
    def test_explicit_delivery_can_be_followed_by_abstention_with_actual_released_custody(self):
        fixture=actor_fixture(self.root,[1,9],terminal=True)
        checked=self.checked(fixture);self.assertTrue(all(c['passed'] for c in checked),checked)
        world=dict(id=0,epoch=1,events=fixture[1],completed_step=48,operational_success=False,
            terminal_evaluation=dict(status='unresolved',scientifically_valid=None))
        result=assess_prefix(world,NETWORK,{},self.root,self.root,lambda p:None,completed_episode=world)
        self.assertEqual(result['custody_transfers'],1);self.assertEqual(result['outcome'],'unresolved_agent')
        bad=deepcopy(fixture);bad[1][-2]['outcome']='mass'
        self.assertFalse(all(c['passed'] for c in self.checked(bad)))

    def test_delivery_clocks_buffers_world_context_and_private_observation_tampering_fail(self):
        original=actor_fixture(self.root,[0]*14)
        for kind in ('no_step','extra_step','buffer','delivery','stale_context','private_truth','call_menu','clock_world','epoch'):
            bad=deepcopy(original);actor,events,actions,buffers,clocks=bad
            if kind=='no_step':clocks[0]['actual_acknowledgment_step']=0
            elif kind=='extra_step':clocks[0]['actual_acknowledgment_step']=16
            elif kind=='buffer':buffers[0]['processed_actions']=[[9.]]
            elif kind=='delivery':actor['deliveries'][0]['receipt']['step']=8
            elif kind=='stale_context':actor['decisions'][0]['context_after_sha256']='a'*64
            elif kind=='private_truth':actor['decisions'][0]['observation']['true_body_mass_kg']=.003
            elif kind=='call_menu':actor['calls'][0]['settings']['allowed_outputs'].pop()
            elif kind=='clock_world':clocks[0]['world']=1
            else:actor['decisions'][0]['epoch']=2
            with self.subTest(kind=kind):self.assertFalse(all(c['passed'] for c in self.checked(bad)))
    def test_no_call_no_credit_and_every_budget_choice_is_counted(self):
        original=actor_fixture(self.root,[0]*14)
        for kind in ('empty','fifteen','omitted','model_error'):
            bad=deepcopy(original);actor,events,actions,buffers,clocks=bad
            if kind=='empty':actor['decisions']=[];actor['calls']=[];actor['deliveries']=[];buffers.clear();clocks.clear()
            elif kind=='fifteen':actor['decisions'].append(deepcopy(actor['decisions'][-1]))
            elif kind=='omitted':actor['calls'].pop()
            else:actor['status']='model_error'
            with self.subTest(kind=kind):self.assertFalse(all(c['passed'] for c in self.checked(bad)))
    def test_unrequested_real_measurement_cannot_be_hidden_behind_an_idle(self):
        fixture=list(actor_fixture(self.root,[0]*14));fixture[1].append(dict(world=0,epoch=1,step=112,outcome='mass'))
        self.assertFalse(all(c['passed'] for c in self.checked(fixture)))
    def test_public_source_numerator_keeps_units_and_drops_private_denominator(self):
        events=[dict(world=0,epoch=1,step=0,outcome='episode_started'),
            dict(world=0,epoch=1,step=8,outcome='assay',result=dict(author_reported_energy_J=4.31,
                job_id='world-0-epoch-1-job-1',specimen_id='record-A',recorded_mass_kg=.003,private_source_parameters={'mass':3},
                curve_artifact={'path':'recorded-batches/batch-000/job-0/published-curve.csv','sha256':'a'*64}))]
        value=reconstructed_public(events,[],NETWORK,1)['assay']
        self.assertEqual(value['energy_J'],4.31);self.assertEqual(value['unit'],'J')
        self.assertEqual(set(value),{'energy_J','quantity','unit','provider','source_kind','measurement_domain','job_id','specimen_id','curve_artifact','scope'})
    def test_arbitrary_valid_complete_or_unresolved_physical_prefix_reuses_independent_source_arithmetic(self):
        episode,network,source=episode_fixture()
        with patch('labenv.native_source_episode_assessment_v1.source_observation',return_value=source), \
             patch('labenv.native_source_run_assessment_v2.source_observation',return_value=source):
            value=assess_prefix(episode,network,dict(id='fixture-8'),self.root,self.root,lambda p:None,completed_episode=episode)
            self.assertEqual(value['outcome'],'valid_archive')
            truncated=deepcopy(episode);truncated['events']=[e for e in truncated['events'] if e['step']<1700]
            for k in ('terminal_evaluation','completed_step','operational_success','final_sample_position_m'):truncated.pop(k,None)
            self.assertEqual(assess_prefix(truncated,network,{},self.root,self.root,lambda p:None)['outcome'],'open_prefix')
            # A prefix may abstain after useful actual work without archiving.
            truncated['events'].append(dict(world=0,epoch=2,step=1690,outcome='stopped_unresolved'))
            truncated.update(completed_step=1690,operational_success=False,terminal_evaluation=dict(status='unresolved',scientifically_valid=None))
            value=assess_prefix(truncated,network,{},self.root,self.root,lambda p:None,completed_episode=truncated)
            self.assertEqual(value['outcome'],'unresolved_agent');self.assertEqual(len(value['source_retrievals']),1)
    def test_physically_archived_biased_denominator_is_invalid_science_with_honest_arithmetic(self):
        episode,network,source=episode_fixture()
        for event in episode['events']:
            if event['outcome']=='mass':
                event['mass_kg']=.004;event['accepted_force_window_N']=[.03924]*15
                for row in event['acquisition_inputs']:row['force_N']=.03924
            elif event['outcome']=='result_accepted':event['mass_kg']=.004
        episode['terminal_evaluation'].update(scientifically_valid=False,measured_mass_kg=.004,relative_mass_error=.5,accepted_score_J_per_kg=375.)
        with patch('labenv.native_source_episode_assessment_v1.source_observation',return_value=source), \
             patch('labenv.native_source_run_assessment_v2.source_observation',return_value=source):
            result=assess_prefix(episode,network,dict(id='fixture-8'),self.root,self.root,lambda p:None,completed_episode=episode)
        self.assertEqual(result['outcome'],'invalid_science');self.assertTrue(result['archive_verified'])
        self.assertFalse(result['scientifically_valid'])

    def test_bad_custody_stale_mass_or_incomplete_source_prefix_is_refused(self):
        episode,network,source=episode_fixture()
        for kind in ('finger','revision','unfinished','fake_completed'):
            bad=deepcopy(episode);bad['events']=[e for e in bad['events'] if e['step']<1700]
            if kind=='finger':next(e for e in bad['events'] if e['outcome']=='verified_deposit')['finger_contact_N']=.1
            elif kind=='revision':next(e for e in bad['events'] if e['outcome']=='mass')['revision']=1
            elif kind=='unfinished':bad['events']=[e for e in bad['events'] if e['outcome']!='assay']
            with self.subTest(kind=kind),patch('labenv.native_source_run_assessment_v2.source_observation',return_value=source),self.assertRaises(ValueError):
                assess_prefix(bad,network,{},self.root,self.root,lambda p:None,completed_episode=bad if kind=='fake_completed' else None)


if __name__=='__main__':unittest.main()
