import json
from pathlib import Path
import sys
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from labenv import load_scenario,LabEnvironment
from labenv.baseline import run_policy
from labenv.symbolic_backend import SymbolicBackend
from recorded_biology import RecordedPlate,MEMBER

class BiologyTests(unittest.TestCase):
 def test_configurable_contract(self):
  c=load_scenario(ROOT/'configs/biology.environment.json')
  env=LabEnvironment(c,SymbolicBackend());env.reset(seed=91)
  self.assertEqual(run_policy(env),'completed')
  self.assertTrue(env.evaluator_report()['success'])
  self.assertTrue(all(j['result_read'] for j in env.observe()['jobs'].values()))
 def test_programmed_exposure_not_biochemical_model(self):
  c=load_scenario(ROOT/'configs/biology.environment.json')
  self.assertEqual(c['providers']['incubate']['duration_s'],18000)
  self.assertIn('assumption',c['workflow']['steps'][1]['parameters']['duration_provenance'])
 def test_source_integrity_and_missing_replicates(self):
  if not (ROOT/'.cache/active_learning_cell_free'/MEMBER).exists():self.skipTest('run fetch_biology_data.py')
  p=RecordedPlate();wells={w['source_well_column']:w for w in p.wells}
  self.assertEqual(wells['J6']['fluorescence_au'],16505)
  self.assertEqual(wells['J2']['quality'],'source_rejected')
  self.assertIsNone(wells['J2']['fluorescence_au'])
  for well in ('I22','I23','J2'):
   self.assertIsNone(wells[well]['well_id'])
   self.assertIsNone(wells[well]['replicate_id'])
   self.assertEqual(wells[well]['mapping_status'],'ambiguous_after_source_outlier_reordering')
  self.assertEqual(sum(w['well_id'] is not None for w in p.wells),297)
  self.assertEqual(len(wells),len(p.wells))
  self.assertEqual(p.result('sample','job')['provenance'],'recorded_data')
 def test_tampered_data_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'fake.csv';p.write_text('fake')
   with self.assertRaisesRegex(ValueError,'checksum'):RecordedPlate(p)

if __name__=='__main__':unittest.main()
