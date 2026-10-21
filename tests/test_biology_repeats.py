import unittest
from labenv.biology_repeats import SimulatedRepeatPlate
class Source:
    def result(self,*a):return dict(sha256='abc',source='fixture',doi='fixture',formulations=[dict(id='x',role='formulation',readings=[dict(fluorescence_au=x,quality='reported') for x in (10.,11.,12.)])])
class BiologyRepeatTests(unittest.TestCase):
    def test_reread_is_stable_but_preparation_is_independent(self):
        a=SimulatedRepeatPlate(Source(),preparation_id='a',seed=1)
        b=SimulatedRepeatPlate(Source(),preparation_id='b',seed=1)
        self.assertEqual(a.result('s','1')['formulations'],a.result('s','2')['formulations'])
        self.assertNotEqual(a.result('s','1')['formulations'],b.result('s','1')['formulations'])
        self.assertEqual(a.result('s','1'),SimulatedRepeatPlate(Source(),preparation_id='a',seed=1).result('s','1'))
        self.assertEqual(a.result('s','1')['provenance'],'simulated_repeat')
    def test_mutating_result_cannot_modify_future_reads(self):
        a=SimulatedRepeatPlate(Source(),preparation_id='a',seed=1)
        a.result('s','1')['formulations'].clear()
        self.assertEqual(len(a.result('s','2')['formulations']),1)
    def test_invalid_model_parameters_fail(self):
        for cv in (-.1,float('nan'),float('inf')):
            with self.assertRaises(ValueError):SimulatedRepeatPlate(Source(),preparation_id='a',seed=1,batch_cv=cv)

class RepeatPublicBoundaryTests(unittest.TestCase):
    def test_new_preparation_identity_and_model_label_survive_public_boundary(self):
        from labenv import LabEnvironment,load_scenario
        from labenv.symbolic_backend import SymbolicBackend
        from labenv.baseline import run_policy
        class Backend(SymbolicBackend):
            def result(self,sid,step,jid,device):
                if step=='read':return SimulatedRepeatPlate(Source(),preparation_id='new-plate',seed=1).result(sid,jid)
                return super().result(sid,step,jid,device)
        env=LabEnvironment(load_scenario('configs/biology.environment.json'),Backend());env.reset(seed=1)
        self.assertEqual(run_policy(env),'completed')
        report=env.evaluator_report()
        results=[t['response'][-1]['result'] for t in report['agent_trace'] if 'result' in t['response'][-1] and t['response'][-1]['result'].get('provenance')=='simulated_repeat']
        self.assertEqual(len(results),1)
        self.assertEqual(results[0]['preparation_id'],'new-plate')
        self.assertEqual(results[0]['model']['name'],'source_conditioned_lognormal_endpoint_v1')
        self.assertNotIn('source_code_sha256',results[0]['model'])
        self.assertNotIn('parent_source',results[0])

class RepeatAnalysisTests(unittest.TestCase):
    def test_independence_is_by_preparation_not_well(self):
        from labenv.biology_repeats import analyze_independent_repeats
        def plate(identity):
            return dict(preparation_id=identity,provenance='simulated_repeat',formulations=[dict(id=role,role=role,readings=[dict(quality='reported',fluorescence_au=x+i) for i in range(3)]) for role,x in [('background',1.),('reference',10.),('formulation',20.)]])
        a,b=plate('a'),plate('b');result=analyze_independent_repeats([a,b])
        self.assertEqual(result['rows'][0]['n_independent_preparations'],2)
        with self.assertRaises(ValueError):analyze_independent_repeats([a,a])
