import json,sys,unittest
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from labenv import LabEnvironment,load_scenario
from labenv.symbolic_backend import SymbolicBackend
from labenv.materials_campaign import MaterialsCampaign,RecordedMaterialsBackend
from run_materials_campaign import PublicTrial
from labenv.baseline import run_policy

class CampaignTests(unittest.TestCase):
 def test_scheduled_downtime_recovery_and_wait_budget(self):
  c=load_scenario(ROOT/'configs/materials.environment.json');c['device_downtime']={'balance':[[0,60]]}
  env=LabEnvironment(c,SymbolicBackend());env.reset()
  self.assertEqual(env.observe()['devices']['balance']['status'],'unavailable')
  env.step(dict(action='inspect',sample='sample-0'));env.step(dict(action='pick',sample='sample-0'))
  env.step(dict(action='place',sample='sample-0',destination='balance'))
  job=dict(action='start_job',sample='sample-0',step='weigh',device='balance')
  self.assertEqual(env.step(job)[-1]['code'],'device unavailable during requested job')
  self.assertEqual(env.step(dict(action='wait',seconds=float('inf')))[-1]['outcome'],'rejected')
  env.step(dict(action='wait',seconds=60))
  self.assertEqual(env.observe()['devices']['balance']['status'],'idle')
  self.assertEqual(env.step(job)[-1]['outcome'],'accepted')
 def test_curve_interpretation_uses_si_and_rejects_bad_time(self):
  from recorded_materials import curve_diagnostics
  d=curve_diagnostics([(0.,.2,0.),(1.,.201,100.),(2.,.202,0.)])
  self.assertEqual(d['peak_force_N'],100.)
  self.assertAlmostEqual(d['signed_machine_work_J'],.1)
  self.assertNotIn('toughness_J',d)
  with self.assertRaises(ValueError):curve_diagnostics([(0.,0.,0.),(0.,.1,1.)])
 def test_archive_alias_cannot_hide_shared_slot(self):
  from labenv.scenario import validate
  c=load_scenario(ROOT/'configs/materials.multi.environment.json')
  c['destination_bindings']['tested_rack_2']='output'
  with self.assertRaisesRegex(ValueError,'distinct physical archive'):validate(c)
 def test_station_pick_transit_rejects_unknown_frame(self):
  from labenv.scenario import validate
  c=load_scenario(ROOT/'configs/biology.multi.environment.json')
  c['motion']['stations']['input2']['pick_transit']=[dict(frame='missing_station',offset=[0,0,.4])]
  with self.assertRaisesRegex(ValueError,'pickup transit'):validate(c)
 def test_multi_sample_occupancy_before_motion(self):
  c=load_scenario(ROOT/'configs/materials.multi.environment.json');env=LabEnvironment(c,SymbolicBackend());env.reset()
  for h in ['sample-0','sample-1']:env.step(dict(action='inspect',sample=h))
  env.step(dict(action='pick',sample='sample-0'));env.step(dict(action='place',sample='sample-0',destination='balance'))
  env.step(dict(action='pick',sample='sample-1'))
  r=env.step(dict(action='place',sample='sample-1',destination='balance'))
  self.assertEqual(r[-1]['code'],'destination occupied');self.assertEqual(r[0]['robot']['holding'],'sample-1')
 def test_distinct_archive_slots(self):
  from run_multi_episode import policy
  c=load_scenario(ROOT/'configs/materials.multi.environment.json');env=LabEnvironment(c,SymbolicBackend());env.reset();policy(env)
  self.assertTrue(env.evaluator_report()['success'])
  self.assertEqual(env.observe()['occupancy']['output'],'sample-0');self.assertEqual(env.observe()['occupancy']['output2'],'sample-1')
 def test_library_leakage_budget_and_wrong_units(self):
  if not (ROOT/'.cache/datasets/CrossedBarrel.zip').exists():self.skipTest('source archive required')
  c=MaterialsCampaign(RecordedMaterialsBackend(),budget=1)
  encoded=json.dumps(c.observe())
  for private in ['toughness','mass_kg','score_J_per_kg','source_sha256']:self.assertNotIn(private,encoded)
  cid=c.observe()['candidates'][0]['id'];c.step(dict(action='select',candidate=cid))
  trial=PublicTrial(c);run_policy(trial)
  _,info=c.step(dict(action='select',candidate=c.observe()['candidates'][1]['id']));self.assertEqual(info['outcome'],'rejected')
  score=trial.values['author_reported_toughness_J']/trial.values['mass_kg']
  curve=trial.values['curve']
  _,info=c.step(dict(action='analyze',candidate=cid,peak_force_N=max(r[2] for r in curve),acquisition_duration_s=curve[-1][0]-curve[0][0]))
  self.assertEqual(info,{'outcome':'accepted'})
  _,info=c.step(dict(action='submit',candidate=cid,score_J_per_kg=score/1000))
  self.assertTrue(info['curve_analysis_correct'])
  self.assertFalse(info['analysis_correct']);self.assertEqual(info['operational_completions'],1)
 def test_unmeasured_winner_cannot_be_submitted(self):
  if not (ROOT/'.cache/datasets/CrossedBarrel.zip').exists():self.skipTest('source archive required')
  c=MaterialsCampaign(RecordedMaterialsBackend(),budget=1)
  _,info=c.step(dict(action='submit',candidate='candidate-00',score_J_per_kg=999))
  self.assertEqual(info['outcome'],'rejected')

if __name__=='__main__':unittest.main()
