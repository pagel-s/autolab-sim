import sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from recorded_semiconductor import RecordedSemiconductor

class SemiconductorSourceTests(unittest.TestCase):
 def test_contact_pair_and_budget_gates(self):
  if not (ROOT/'.cache/datasets/Photocurrent_gains_MAPbBrI.csv').exists():self.skipTest('source file required')
  from labenv.semiconductor_campaign import SemiconductorCampaign
  c=SemiconductorCampaign(budget=1,contact_fault=True)
  self.assertEqual(c.observe()['measurements'],{})
  ids=list(c.observe()['positions'])
  c.step(dict(action='position',pose=ids[0]))
  self.assertEqual(c.step(dict(action='contact'))[1]['outcome'],'rejected')
  self.assertEqual(c.step(dict(action='contact'))[1]['outcome'],'rejected')
  self.assertEqual(c.step(dict(action='acquire'))[1]['outcome'],'rejected')
  c.step(dict(action='position',pose=ids[0]));c.step(dict(action='contact'))
  c.step(dict(action='illumination',enabled=True))
  self.assertEqual(c.step(dict(action='acquire'))[1]['outcome'],'rejected')
  c.step(dict(action='illumination',enabled=False));c.step(dict(action='acquire'))
  self.assertEqual(c.step(dict(action='read_result'))[1]['outcome'],'rejected')
  c.step(dict(action='illumination',enabled=True));c.step(dict(action='acquire'))
  self.assertEqual(c.step(dict(action='read_result'))[1]['outcome'],'accepted')
  c.step(dict(action='position',pose=ids[1]));c.step(dict(action='contact'))
  self.assertEqual(c.step(dict(action='acquire'))[1]['code'],'measurement budget exhausted')
 def test_public_baseline_recovers_contact_and_maps_unseen_positions(self):
  if not (ROOT/'.cache/datasets/Photocurrent_gains_MAPbBrI.csv').exists():self.skipTest('source file required')
  from labenv.semiconductor_campaign import SemiconductorCampaign
  from run_semiconductor_campaign import policy
  c=SemiconductorCampaign(contact_fault=True);result=policy(c)
  self.assertEqual(result['measurements'],18);self.assertGreater(result['held_out_count'],200)
  self.assertTrue(result['best_film_correct'])
 def test_discrete_release_has_no_unmeasured_outcome_leak(self):
  if not (ROOT/'.cache/datasets/Photocurrent_gains_MAPbBrI.csv').exists():self.skipTest('source file required')
  p=RecordedSemiconductor();self.assertEqual(len(p.records),3025)
  positions=p.positions('MAPbBr1.0I0.0');self.assertEqual(len(positions),86)
  self.assertNotIn('photocurrent_gain',str(positions))
  self.assertAlmostEqual(p.result('MAPbBr1.0I0.0',0)['photocurrent_gain'],.025343716284973384)
  with self.assertRaises(KeyError):p.result('MAPbBr1.0I0.0',9999)

if __name__=='__main__':unittest.main()
