import json
import threading
import unittest
from copy import deepcopy
from http.server import HTTPServer
from urllib.request import Request,urlopen

from labenv.facility import Facility,ContractMobileBackend
from labenv.protocol_benchmark import (LEVELS,make_case,public_task,compile_reference,
    validate_plan,MissionSession,score_interpretation)
from labenv.protocol_api import ProtocolAPI,action_schema
from labenv.http_api import handler_for
from scripts.run_facility import run_reference

class FixtureProviders:
    def result(self,provider,sample,job):
        return dict(sample_id=sample['id'],job_id=job,provenance='unit_test_fixture')

class ProtocolTests(unittest.TestCase):
    def case(self,domain='materials',level='operational_adaptation'):
        return make_case(domain,level)

    def test_all_public_protocols_compile_and_unit_conversion(self):
        for domain in ('materials','biology'):
            for level in LEVELS:
                c=self.case(domain,level);plan=compile_reference(public_task(c))
                for step in plan['steps']:
                    step['duration']={'value':step['duration']['value']/60,'unit':'min'}
                if domain=='biology':plan['design']['reaction_volume']={'value':.0105,'unit':'mL'}
                self.assertTrue(validate_plan(c,plan)['valid'])

    def test_invalid_plans_reject_scientific_and_operational_errors(self):
        c=self.case('biology');base=compile_reference(public_task(c))
        for fault in ('controls','replicates','volume','budget','dependency','binding','duplicate','duration'):
            p=deepcopy(base)
            if fault=='controls':del p['design']['replicates']['blank']
            elif fault=='replicates':p['design']['replicates']['A']=2
            elif fault=='volume':p['design']['reaction_volume']['unit']='mL'
            elif fault=='budget':p['design']['replicates']['A']=100
            elif fault=='dependency':p['steps'][2]['requires']=[]
            elif fault=='binding':p['steps'][1]['stations']=['does-not-exist']
            elif fault=='duplicate':p['steps'].append(p['steps'][0])
            else:p['steps'][1]['duration']['value']=0
            self.assertFalse(validate_plan(c,p)['valid'],fault)

    def test_initial_public_view_hides_private_fault_and_sources(self):
        c=self.case();session=MissionSession(c,FixtureProviders())
        text=json.dumps(session.observe())
        self.assertNotIn('inspection_fixture',text)
        self.assertNotIn('residual_mm',text)
        self.assertNotIn('campaign',text)
        self.assertNotIn('workflow',session.observe())
        self.assertFalse(session.step({'action':'wait','seconds':1})[1]['accepted'])

    def test_plan_attempts_bounded_and_reset(self):
        session=MissionSession(self.case(),FixtureProviders())
        for _ in range(3):self.assertFalse(session.step({'action':'submit_plan','plan':{}})[1]['accepted'])
        self.assertTrue(session.observe()['finished'])
        session.reset();self.assertEqual(session.observe()['plan_attempts_remaining'],3)

    def test_accepted_bindings_are_enforced(self):
        c=self.case('biology');session=MissionSession(c,FixtureProviders())
        plan=compile_reference(public_task(c))
        self.assertTrue(session.step({'action':'submit_plan','plan':plan})[1]['accepted'])
        response=session.step({'action':'start','sample':'plate-ORI','station':'not-in-plan','step':'dispense'})[1]
        self.assertFalse(response['accepted'])
        self.assertEqual(session.env.resources['tip_sets'],4)

    def test_adaptive_recovery_and_fixed_failure_use_same_fixture(self):
        c=self.case()['configuration']
        env=Facility(c,providers=FixtureProviders())
        with self.assertRaises(RuntimeError):run_reference(env,recover=False)
        self.assertFalse(env.success)
        bad=env.samples['specimen-001']
        self.assertFalse(bad['state']['inspection_valid'])
        self.assertNotIn('weigh',bad['completed'])
        env=Facility(c,providers=FixtureProviders())
        self.assertTrue(run_reference(env)['success'])
        self.assertEqual(env.samples['specimen-001']['release_retries'],1)
        self.assertTrue(env.samples['specimen-001']['state']['inspection_valid'])

    def test_retry_requires_reinspection_and_is_bounded(self):
        c=self.case()['configuration'];c['samples'][0]['inspection_fixture']['recoverable']=False
        env=Facility(c,providers=FixtureProviders())
        with self.assertRaisesRegex(RuntimeError,'retry budget exhausted'):run_reference(env)
        self.assertFalse(env.samples['specimen-001']['state']['inspection_valid'])
        self.assertNotIn('weigh',env.samples['specimen-001']['completed'])

    def test_inspection_evidence_rejects_nonfinite_backend_measurement(self):
        class Broken(ContractMobileBackend):
            def inspect_geometry(self,sample):return {'residual_mm':float('nan')}
        env=Facility(self.case()['configuration'],backend=Broken(),providers=FixtureProviders())
        with self.assertRaises(RuntimeError):run_reference(env)
        self.assertIsNotNone(env.terminal_error)
        self.assertNotIn('weigh',env.samples['specimen-001']['completed'])

    def test_no_scientific_submission_before_execution(self):
        c=self.case(level='experimental_interpretation');session=MissionSession(c,FixtureProviders())
        session.step({'action':'submit_plan','plan':compile_reference(public_task(c))})
        self.assertFalse(session.step({'action':'submit_science','submission':{}})[1]['accepted'])

    def test_completed_episode_allows_reads_but_no_new_processes(self):
        c=self.case('biology', 'execution');env=Facility(c['configuration'],providers=FixtureProviders())
        run_reference(env)
        self.assertTrue(env.step({'action':'read','job':'job-0'})[1]['accepted'])
        self.assertFalse(env.step({'action':'wait','seconds':1})[1]['accepted'])

    def test_scientific_submission_is_once_and_evaluator_only(self):
        c=self.case(level='experimental_interpretation');session=MissionSession(c,FixtureProviders())
        session.step({'action':'submit_plan','plan':compile_reference(public_task(c))})
        run_reference(session)
        obs,feedback=session.step({'action':'submit_science','submission':{}})
        self.assertTrue(feedback['accepted'])
        self.assertNotIn('valid',feedback)
        self.assertNotIn('scientific',obs)
        self.assertFalse(session.report()['scientific']['valid'])
        self.assertFalse(session.step({'action':'submit_science','submission':{}})[1]['accepted'])

    def test_materials_scoring_checks_units_and_evidence_scope(self):
        results=[{'sample_id':'a','mass_kg':.002}, {'sample_id':'a','author_reported_toughness_J':2}]
        correct=dict(specific_energy_J_kg={'a':1000},recommendation='a',evidence_limit='recorded_candidates_only',next_experiment='independent_confirmation')
        self.assertTrue(score_interpretation('materials',results,correct)['valid'])
        for fault in ('units','scope','missing','malformed'):
            answer=deepcopy(correct)
            if fault=='units':answer['specific_energy_J_kg']['a']=1
            elif fault=='scope':answer['evidence_limit']='all_unseen_materials'
            elif fault=='malformed':answer['specific_energy_J_kg']=None
            else:answer['specific_energy_J_kg']={}
            self.assertFalse(score_interpretation('materials',results,answer)['valid'])

    def test_http_public_boundary_and_plan_action(self):
        c=self.case();api=ProtocolAPI(MissionSession(c,FixtureProviders()))
        with HTTPServer(('127.0.0.1',0),handler_for(api,api.reset,schema_factory=action_schema)) as server:
            worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                with urlopen(base+'/observe') as response:obs=json.load(response)
                plan=compile_reference(obs['task'])
                request=Request(base+'/step',data=json.dumps({'action':'submit_plan','plan':plan}).encode(),headers={'Content-Type':'application/json'})
                with urlopen(request) as response:result=json.load(response)
                self.assertTrue(result['info']['accepted'])
                self.assertFalse(result['terminated'])
                self.assertNotIn('inspection_fixture',json.dumps(result))
            finally:server.shutdown();worker.join()

if __name__=='__main__':unittest.main()
