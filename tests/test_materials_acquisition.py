import unittest
from labenv.materials_acquisition import propose


class AcquisitionTests(unittest.TestCase):
    def catalog(self):
        return [dict(id=str(i),tested=False,geometry=dict(n=1,theta=i,r=2,t=1)) for i in range(5)]
    def test_only_public_inputs_and_retrieved_measurements_affect_selection(self):
        c=self.catalog();scores={'0':10.,'4':100.}
        c[0]['tested']=c[4]['tested']=True
        first=propose(c,scores)
        # Poison private-looking fields. The acquisition boundary must ignore
        # them even if an upstream caller accidentally attaches them.
        for row in c:row['hidden_truth']=float('nan')
        self.assertEqual(first,propose(c,scores))
        self.assertNotIn(first['candidate'],scores)
    def test_posterior_updates_with_observations_and_exposes_uncertainty(self):
        c=self.catalog();c[0]['tested']=c[4]['tested']=True
        a=propose(c,{'0':10.,'4':100.});b=propose(c,{'0':100.,'4':10.})
        self.assertNotEqual(a['candidate'],b['candidate'])
        self.assertTrue(all(p['std_log1p_score']>=0 for p in a['predictions']))
        self.assertLess(a['predictions'][0]['std_log1p_score'],a['predictions'][2]['std_log1p_score'])
    def test_missing_invalid_and_exhausted_outcomes_rejected(self):
        c=self.catalog()
        for scores in ({'unknown':1.},{'0':float('nan')},{'0':-1.}):
            with self.assertRaises(ValueError):propose(c,scores)
        for row in c:row['tested']=True
        with self.assertRaises(ValueError):propose(c,{})
