import io
import json
import unittest
from unittest import mock
from labenv.planning_controls import (PLANNING_CONDITIONS, MODEL_PLANNING_CONDITIONS, FIXED_BRIEFS,
                                      ORACLE_REHEARSAL_PLAN, PUBLIC_LABELS)
from labenv.contact_replay import DIAGNOSTIC_TOOLS
from labenv.public_affordances import weigh_all_first
from labenv.remote_model import RemoteTextModel

def observation(jobs, locations, holding=None):
    return dict(jobs=jobs,robot=dict(holding=holding),
                samples=[dict(handle=h,reported_location=l) for h,l in locations.items()],
                occupancy={l:h for h,l in locations.items() if l!='gripper'})

class PlanningControlTests(unittest.TestCase):
    def test_oracle_rehearsal_includes_the_corrective_action(self):
        self.assertIn('withdraw_support',ORACLE_REHEARSAL_PLAN)
        self.assertLess(ORACLE_REHEARSAL_PLAN.index('withdraw_support'),ORACLE_REHEARSAL_PLAN.index('reweigh'))
        self.assertTrue(set(ORACLE_REHEARSAL_PLAN)<=set(DIAGNOSTIC_TOOLS) and 1<=len(ORACLE_REHEARSAL_PLAN)<=4)
    def test_control_arms_are_blinded_and_fixed_briefs_never_call_the_model(self):
        for condition in PUBLIC_LABELS:
            self.assertIn(condition,PLANNING_CONDITIONS)
            self.assertNotIn(PUBLIC_LABELS[condition],('oracle_rehearsal','oracle_brief','placebo_brief'))
        self.assertFalse(set(FIXED_BRIEFS)&set(MODEL_PLANNING_CONDITIONS))
    def test_placebo_names_the_risk_but_not_the_procedure(self):
        placebo=FIXED_BRIEFS['placebo_brief']
        self.assertIn('support',placebo)
        for tool in ('inspect_support','withdraw_support','reweigh'):
            self.assertNotIn(tool,placebo);self.assertIn(tool,FIXED_BRIEFS['oracle_brief'])

class WeighAllFirstTests(unittest.TestCase):
    compress=dict(action='start_job',sample='sample-0',step='compress',device='compression')
    def test_compression_waits_for_every_mass(self):
        obs=observation({'job-1':dict(sample='sample-0',step='weigh',result_read=True)},
                        {'sample-0':'compression','sample-1':'input2'})
        self.assertNotIn(self.compress,weigh_all_first(obs,[self.compress]))
        obs['jobs']['job-3']=dict(sample='sample-1',step='weigh',result_read=True)
        self.assertIn(self.compress,weigh_all_first(obs,[self.compress]))
    def test_waiting_specimen_can_return_to_a_free_balance(self):
        jobs={'job-1':dict(sample='sample-0',step='weigh',result_read=True),'job-3':dict(sample='sample-1',step='weigh',result_read=True)}
        parked=observation(jobs,{'sample-0':'compression','sample-1':'output'})
        self.assertIn(dict(action='pick',sample='sample-0'),weigh_all_first(parked,[]))
        held=observation(jobs,{'sample-0':'gripper','sample-1':'output'},holding='sample-0')
        self.assertIn(dict(action='place',sample='sample-0',destination='balance'),weigh_all_first(held,[]))
        blocked=observation(jobs,{'sample-0':'compression','sample-1':'balance'})
        self.assertEqual(weigh_all_first(blocked,[]),[])
    def test_compressed_specimen_never_returns(self):
        jobs={'job-1':dict(sample='sample-0',step='weigh',result_read=True),'job-2':dict(sample='sample-0',step='compress',result_read=False)}
        self.assertEqual(weigh_all_first(observation(jobs,{'sample-0':'compression'}),[]),[])

class SampledDecodingTests(unittest.TestCase):
    def test_sampling_requires_a_seed(self):
        with self.assertRaises(ValueError):RemoteTextModel('http://127.0.0.1:1/v1','m',temperature=.7)
    def test_each_call_gets_a_distinct_reproducible_seed(self):
        sent=[]
        def reply(request,timeout):
            sent.append(json.loads(request.data))
            return io.BytesIO(json.dumps(dict(choices=[dict(message=dict(content='{}'))],usage={})).encode())
        with mock.patch('urllib.request.urlopen',reply):
            model=RemoteTextModel('http://127.0.0.1:1/v1','m',temperature=.7,seed=2)
            first=model.infer([]);second=model.infer([])
        self.assertEqual([s['seed'] for s in sent],[200000,200001])
        self.assertEqual((first['seed'],second['temperature']),(200000,.7))
    def test_greedy_payload_is_unchanged(self):
        sent=[]
        def reply(request,timeout):
            sent.append(json.loads(request.data))
            return io.BytesIO(json.dumps(dict(choices=[dict(message=dict(content='{}'))],usage={})).encode())
        with mock.patch('urllib.request.urlopen',reply):RemoteTextModel('http://127.0.0.1:1/v1','m').infer([])
        self.assertEqual(sent[0]['temperature'],0);self.assertNotIn('seed',sent[0])

class IsaacGPUPinningTests(unittest.TestCase):
    def test_unassigned_process_keeps_its_configuration(self):
        from labenv.isaac_gpu import simulation_app_config
        with mock.patch.dict('os.environ',{},clear=True):
            self.assertEqual(simulation_app_config({'headless':True}),{'headless':True})
    def test_worker_renders_on_its_physical_gpu_and_simulates_on_visible_device_zero(self):
        from labenv.isaac_gpu import simulation_app_config
        with mock.patch.dict('os.environ',{'AUTOLAB_GPU':'4'}):
            self.assertEqual(simulation_app_config({'headless':True}),
                             {'headless':True,'active_gpu':4,'physics_gpu':0,'multi_gpu':False})

if __name__=='__main__':unittest.main()
