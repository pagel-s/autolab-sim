"""CPU orchestration tests with explicit fixture evidence, never physics claims."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment, load_scenario
from labenv.scenario import validate
from workflow_runtime import Evidence


class FixtureBackend:
    evidence_mode='contract_test'
    def reset(self,c,seed,fault,advance,record):
        self.c=c;self.fault=fault;self.advance=advance;self.calls=[];self.injected=False
    def inspect(self,sid): return None if self.fault=='identity_uncertain' else sid
    def pick(self,*args): self.calls.append(('pick',args))
    def place(self,sid,source,station,destination):
        self.calls.append(('place',source,station))
        error=.012 if self.fault=='misaligned_load' and not self.injected else 0
        self.injected=True
        return Evidence(sid,destination,True,True,error,'test_fixture')
    def readiness(self,sid,device,completed): return {g:True for g in self.c['devices'][device]['gates']}
    def duration(self,step): return 10
    def await_job(self,seconds): self.advance(seconds)
    def result(self,sid,step,jid,device):
        return {'sample_id':sid,'job_id':jid,'provenance':'synthetic_debug','mass_kg':.0025,
                'true_pose':[9,9,9],'reference_result':999,'source_parameters':{'secret':1}}
    def report(self): return {'true_pose':[1,2,3],'fault_label':self.fault,'reference_result':999}
    def close(self): pass


class EnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.config=load_scenario(ROOT/'configs/materials.environment.json')
        self.backend=FixtureBackend();self.env=LabEnvironment(self.config,self.backend)
        self.env.reset(seed=11)
    def act(self,name,**args):return self.env.step({'action':name,**args})
    def inspect(self):return self.act('inspect',sample='sample-0')
    def pick(self):return self.act('pick',sample='sample-0')
    def place(self,dest):return self.act('place',sample='sample-0',destination=dest)
    def job(self,step,device):
        result=self.act('start_job',sample='sample-0',step=step,device=device)
        self.assertEqual(result[-1]['outcome'],'accepted',result)
        jid=result[-1]['job_id'];self.act('await_job',job=jid)
        return self.act('read_result',job=jid)
    def test_nominal_and_terminal_semantics(self):
        self.inspect();self.pick();self.place('balance')
        measurement=self.job('weigh','balance')[-1]['result']
        self.assertNotIn('source_parameters',measurement)
        self.pick();self.place('compression');self.job('compress','compression')
        self.pick();obs,reward,done,truncated,info=self.place('tested_rack')
        self.assertEqual(reward,1);self.assertTrue(done);self.assertFalse(truncated)
        with self.assertRaises(RuntimeError):self.inspect()
        self.env.reset(seed=11)
        self.assertEqual(self.env.observe()['jobs'],{})
        self.assertFalse(self.env.observe()['samples'][0]['identity_verified'])
    def test_elastic_readout_is_public_but_parameters_and_physics_truth_are_private(self):
        self.backend.result=lambda sid,step,jid,device: dict(
            job_id=jid, provenance='simulated_sensor', elastic_strain_energy_J=.0002,
            displacement_m=-.00004, max_axial_strain=.001,
            within_declared_small_strain_domain=True, parameters={'young_Pa':2e9},
            physical_loading_evidence={'true_pose':[1,2,3]}, sample_id=sid)
        self.inspect();self.pick();self.place('balance')
        measurement=self.job('weigh','balance')[-1]['result']
        self.assertEqual(measurement['elastic_strain_energy_J'],.0002)
        self.assertEqual(measurement['displacement_m'],-.00004)
        for private in ('parameters','physical_loading_evidence','sample_id'):
            self.assertNotIn(private,measurement)
    def test_agent_cannot_forge_evidence_or_gates(self):
        before=len(self.backend.calls)
        for action in [dict(action='place',sample='sample-0',destination='balance',settled=True),
                       dict(action='inspect',sample='sample-0',observed_id='specimen-001'),
                       dict(action='start_job',sample='sample-0',step='weigh',device='balance',ready={}),
                       dict(action='await_job',job='job-1',result={'mass_kg':1}),
                       dict(action='move_tcp',target=[0,0,0])]:
            self.assertEqual(self.env.step(action)[-1]['outcome'],'rejected')
        self.assertEqual(len(self.backend.calls),before)
        self.assertEqual(self.pick()[-1]['code'],'identity not verified')
    def test_observation_excludes_evaluator_truth(self):
        obs=self.env.observe();encoded=json.dumps(obs)
        for secret in ('specimen-001','true_pose','fault_label','reference_result','seed','recorded_mass_kg'):
            self.assertNotIn(secret,encoded)
        obs['samples'][0]['identity_verified']=True
        self.assertFalse(self.env.observe()['samples'][0]['identity_verified'])
        self.inspect();self.assertEqual(self.env.observe()['samples'][0]['observed_id'],'specimen-001')
        self.assertIn('fault_label',self.env.evaluator_report()['backend'])
    def test_failed_place_requires_agent_recovery(self):
        self.env.reset(seed=23,options={'fault':'misaligned_load'})
        self.inspect();self.pick();response=self.place('balance')
        self.assertEqual(response[-1]['outcome'],'rejected')
        self.assertEqual(response[0]['samples'][0]['placement_status'],'unverified')
        self.assertIsNone(response[0]['robot']['holding'])
        self.assertEqual(self.act('start_job',sample='sample-0',step='weigh',device='balance')[-1]['outcome'],'rejected')
        self.pick();self.assertEqual(self.place('balance')[-1]['outcome'],'accepted')
        self.assertEqual(self.backend.calls[-1],('place','balance','balance'))
    def test_dependency_job_lock_and_result_availability(self):
        self.inspect();self.pick()
        self.assertEqual(self.place('tested_rack')[-1]['code'],'archive prerequisites missing')
        self.assertEqual(self.place('compression')[-1]['code'],'no configured route to destination')
        self.place('balance')
        response=self.act('start_job',sample='sample-0',step='weigh',device='balance');jid=response[-1]['job_id']
        self.assertEqual(self.pick()[-1]['code'],'sample locked by running job')
        self.assertEqual(self.act('read_result',job=jid)[-1]['outcome'],'rejected')
        self.act('await_job',job=jid)
        self.assertEqual(self.act('read_result',job=jid)[-1]['outcome'],'accepted')
    def test_uncertain_identity_and_action_budget(self):
        self.env.reset(seed=37,options={'fault':'identity_uncertain'})
        self.assertEqual(self.inspect()[-1]['outcome'],'rejected')
        self.assertEqual(self.pick()[-1]['outcome'],'rejected')
        self.assertFalse(self.backend.calls)
        for _ in range(self.config['max_actions']-2): last=self.inspect()
        self.assertTrue(last[3]);self.assertFalse(last[2])
    def test_physical_failure_is_terminal_and_sanitized(self):
        self.inspect()
        def broken(*args):raise RuntimeError('secret true_pose /private/path')
        self.backend.pick=broken
        response=self.pick()
        self.assertTrue(response[2]);self.assertNotIn('secret',json.dumps(response))
        self.assertEqual(response[0]['samples'][0]['reported_location'],'unknown')
        self.assertEqual(response[0]['robot']['status'],'unknown')
        self.assertIn('secret',self.env.evaluator_report()['error'])
    def test_workflow_can_rename_measurement_steps(self):
        config=deepcopy(self.config)
        config['workflow']['steps'][1]['id']='mass_check'
        config['workflow']['steps'][2]['requires']=['mass_check']
        config['providers']['mass_check']=config['providers'].pop('weigh')
        validate(config)
        self.env=LabEnvironment(config,self.backend);self.env.reset(seed=1)
        self.inspect();self.pick();self.place('balance');self.job('mass_check','balance')
        self.assertIn('mass_check',self.env.observe()['samples'][0]['completed_steps'])
    def test_bad_configs_fail_before_simulator_start(self):
        for mutate in [lambda c:c['workflow']['steps'][1].update(requires=['compress']),
                       lambda c:c['layout']['instances'][0].update(position=[float('nan'),0,0]),
                       lambda c:c['capability_bindings'].update(weigh=['missing']),
                       lambda c:c['destination_bindings'].update(tested_rack='missing')]:
            c=deepcopy(self.config);mutate(c)
            with self.assertRaises(ValueError):validate(c)

if __name__=='__main__':unittest.main()
