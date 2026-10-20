import unittest
from copy import deepcopy
from labenv.protocol_benchmark import MissionSession,make_case,compile_reference

class RehearsalTests(unittest.TestCase):
    def session(self,domain='materials'):
        s=MissionSession(make_case(domain,'operational_adaptation','evaluation'))
        return s,compile_reference(s.observe()['task'])
    def request(self,s,p,recover=False,trials=4):
        return s.step(dict(action='rehearse',plan=p,trials=trials,recover_release=recover))[1]
    def test_no_evaluation_mutation_or_science_release(self):
        s,p=self.session();before=deepcopy(s.env.observe())
        result=self.request(s,p)
        self.assertTrue(result['accepted'])
        self.assertEqual(before,s.env.observe())
        self.assertFalse(s.released)
        self.assertFalse(result['result']['scientific_outcomes_available'])
        self.assertIsNone(s.plan)
    def test_private_final_fault_does_not_change_rehearsal_worlds(self):
        s,p=self.session();other=deepcopy(s.case)
        other['configuration']['samples'][0]['inspection_fixture']={'residual_mm':99.,'recoverable':False}
        t=MissionSession(other)
        a=self.request(s,p)['result']['trials'];b=self.request(t,p)['result']['trials']
        self.assertEqual(a,b)
    def test_candidate_revision_uses_same_worlds(self):
        s,p=self.session();a=self.request(s,p)['result']['trials'];b=self.request(s,p,True)['result']['trials']
        self.assertEqual([x['world_sha256'] for x in a],[x['world_sha256'] for x in b])
        self.assertTrue(any(not x['completed'] for x in a))
        self.assertTrue(all(x['completed'] for x in b))
    def test_bounds_and_commitment(self):
        s,p=self.session()
        for n in (0,5,True):self.assertFalse(self.request(s,p,trials=n)['accepted'])
        for _ in range(3):self.assertTrue(self.request(s,p,trials=1)['accepted'])
        self.assertFalse(self.request(s,p)['accepted'])
        s.reset();s.step(dict(action='submit_plan',plan=p))
        self.assertFalse(self.request(s,p)['accepted'])
    def test_biology_rehearsals_run_without_dataset_outcomes(self):
        s,p=self.session('biology');r=self.request(s,p,True)
        self.assertTrue(r['accepted'])
        self.assertTrue(all(x['completed'] for x in r['result']['trials']))

if __name__=='__main__':unittest.main()
