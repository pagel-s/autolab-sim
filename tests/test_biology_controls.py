import csv,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from recorded_biology_controls import ControlledPlate,normalize,SOURCES

class ControlTests(unittest.TestCase):
 def test_multi_plate_public_campaign(self):
  if not (ROOT/'.cache/active_learning_cell_free').exists():self.skipTest('source checkout required')
  from run_biology_campaign import ControlledBiologyBackend,campaign_policy
  from labenv import LabEnvironment,load_scenario
  from labenv.agents import action_menu,QPolicy
  env=LabEnvironment(load_scenario(ROOT/'configs/biology.multi.environment.json'),ControlledBiologyBackend());env.reset()
  menu=action_menu(env.observe())
  self.assertIn({'action':'inspect','sample':'sample-2'},menu)
  self.assertIn({'action':'wait','seconds':60},menu)
  with self.assertRaisesRegex(ValueError,'one sample'):QPolicy({}).choose(env.observe(),{})
  analysis=campaign_policy(env)
  self.assertTrue(env.evaluator_report()['success']);self.assertEqual(analysis['wait_actions'],1)
  self.assertEqual(len(analysis['ranking']),237)
  self.assertTrue(all(x['n']>=2 for x in analysis['ranking']))
  from labenv.biology_scoring import score_submission
  ranking=analysis['ranking'];submission=dict(ranking=[r['formulation'] for r in ranking],mean_yields={r['formulation']:r['mean'] for r in ranking},mean_standard_errors={r['formulation']:r['mean_standard_error'] for r in ranking},independent_repeat_requests=[r['formulation'] for r in ranking if r['n']<3])
  released=[t['response'][-1]['result'] for t in env.evaluator_report()['agent_trace'] if 'result' in t['response'][-1]]
  scored=score_submission(released,submission)
  self.assertEqual(scored['normalized_yield_rmse'],0.);self.assertEqual(scored['repeat_false_negatives'],0)
  submission['ranking'].reverse();submission['independent_repeat_requests']=[]
  self.assertFalse(score_submission(released,submission)['ranking_correct'])
  self.assertGreater(score_submission(released,submission)['repeat_false_negatives'],0)
  with self.assertRaisesRegex(ValueError,'independent plates'):
   score_submission(released+released,submission)
  from copy import deepcopy
  invalid=deepcopy(released)
  ori=next(p for p in invalid if p.get('lysate')=='ORI')
  ref=next(r for r in ori['formulations'] if r['role']=='reference')
  for reading in ref['readings']:
   reading.update(fluorescence_au=0.,quality='reported')
  with self.assertRaisesRegex(ValueError,'exceed its background'):
   score_submission(invalid,submission)
 def test_normalization_and_invalid_controls(self):
  self.assertEqual(normalize([20.,20.,20.],[10.,10.],[30.,30.])['mean'],.5)
  self.assertEqual(normalize([20.,20.,20.],[10.,10.],[100.,100.],[50.,50.])['mean'],.2)
  with self.assertRaises(ValueError):normalize([20.,20.],[10.,10.],[5.,5.])
  with self.assertRaises(ValueError):normalize([-1.,20.],[10.,10.],[30.,30.])
  shared=normalize([18.,20.,22.],[9.,11.],[29.,31.])
  self.assertAlmostEqual(shared['mean_standard_error']**2,(4/3)/400+200/160000)
  independent=normalize([18.,20.,22.],[9.,11.],[29.,31.],[9.,11.])
  self.assertGreater(independent['mean_standard_error'],shared['mean_standard_error'])
 def test_pinned_controls_and_ambiguous_readings(self):
  if not (ROOT/'.cache/active_learning_cell_free').exists():self.skipTest('source checkout required')
  plate=ControlledPlate('AB')
  def values(role):
   r=next(r for r in plate.formulations if r['role']==role)
   return [x['fluorescence_au'] for x in r['readings'] if x['quality']=='reported']
  self.assertEqual(normalize(values('reference'),values('background'),values('reference'))['mean'],1.)
  self.assertAlmostEqual(normalize(values('background'),values('background'),values('reference'))['mean'],0.)
  ambiguous=[r for r in plate.formulations if r['mapping_status'].startswith('ambiguous')]
  self.assertTrue(ambiguous)
  self.assertTrue(all(x['well'] is None for r in ambiguous for x in r['readings']))
 def test_local_yield_reproduces_authors_rounded_tables(self):
  if not (ROOT/'.cache/active_learning_cell_free').exists():self.skipTest('source checkout required')
  for lysate in SOURCES:
   p=ControlledPlate(lysate)
   def vals(row):return [x['fluorescence_au'] for x in row['readings'] if x['quality']=='reported']
   bg=vals(next(r for r in p.formulations if r['role']=='background'))
   ref=vals(next(r for r in p.formulations if r['role']=='reference'))
   with (ROOT/'.cache/active_learning_cell_free'/p.member).open() as f:rows=list(csv.DictReader(f))
   for r,original in zip(p.formulations,rows):
    self.assertAlmostEqual(normalize(vals(r),bg,ref)['mean'],float(original['yield']),delta=.000051)

if __name__=='__main__':unittest.main()
