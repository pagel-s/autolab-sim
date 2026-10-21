import json,tempfile,unittest
from pathlib import Path
from labenv.research_catalog import catalog
class CatalogCompatibilityTests(unittest.TestCase):
 def test_remote_pending_and_transport_reports_have_no_false_science_score(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for name,data in [('pending',dict(status='running',model_path=None,remote_model='remote-14b',episodes=[dict(score={})])),('transport',dict(status='completed',model_path=None,episodes=[dict(score=dict(operational_success=True,scientifically_valid=None))]))]:
    p=root/'reports/runs'/name;p.mkdir(parents=True);(p/'results.json').write_text(json.dumps(data))
   runs={r['name']:r for r in catalog(root)['runs']}
   self.assertEqual(runs['pending']['model'],'remote-14b');self.assertFalse(runs['pending']['scientific_scored'])
   self.assertEqual(runs['transport']['operational'],1);self.assertFalse(runs['transport']['scientific_scored'])
 def test_nested_rehearsal_runs_keep_distinct_ids(self):
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for plan in ('first','second'):
    p=root/'reports/planning'/plan/'trial-0-clear';p.mkdir(parents=True)
    (p/'results.json').write_text(json.dumps(dict(status='completed',spec=dict(final_execution='live_isaac_reference_policy'),episodes=[])))
   runs=catalog(root)['runs'];self.assertEqual(len(runs),2)
   self.assertEqual(len({r['id'] for r in runs}),2)
   self.assertTrue(all(r['mode']=='live_isaac_reference_policy' for r in runs))
if __name__=='__main__':unittest.main()

class FacilityCatalogTests(unittest.TestCase):
 def test_unfinalized_is_not_claimed_alive_or_replayable(self):
  from labenv.research_catalog import facility_catalog
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);p=root/'reports/physical';p.mkdir(parents=True)
   (p/'station-network.json').write_text(json.dumps(dict(id='test')))
   (p/'scheduler-live.json').write_text('{')
   (p/'execution.mp4').write_bytes(b'partial')
   row=facility_catalog(root)['runs'][0]
   self.assertEqual(row['status'],'unfinalized');self.assertFalse(row['replay_available']);self.assertIsNone(row['scheduler'])
 def test_final_failure_is_preserved(self):
  from labenv.research_catalog import facility_catalog
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);p=root/'reports/physical';p.mkdir(parents=True)
   (p/'station-network.json').write_text(json.dumps(dict(id='test')))
   (p/'qualification.json').write_text(json.dumps(dict(status='failed',facility_scheduler=dict(success=True))))
   (p/'diagnostic-camera-0-view-0.png').write_bytes(b'captured')
   row=facility_catalog(root)['runs'][0]
   self.assertEqual(row['status'],'failed');self.assertTrue(row['scheduler_success'])
   self.assertEqual(row['diagnostic_frames'],['diagnostic-camera-0-view-0.png']);self.assertIsNone(row['visual_diagnostics'])
   self.assertIsNone(row['navigation_contact']['peak_N']);self.assertIsNone(row['navigation_contact']['threshold_N'])
 def test_parallel_worlds_keep_separate_paths(self):
  from labenv.research_catalog import facility_catalog
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)
   for i in range(2):
    p=root/'reports/parallel-facilities-test'/f'world-{i}';p.mkdir(parents=True)
    (p/'station-network.json').write_text(json.dumps(dict(id=str(i))))
   rows=facility_catalog(root)['runs']
   self.assertEqual(len(rows),2);self.assertEqual(len({r['id'] for r in rows}),2)
   self.assertTrue(all('parallel-facilities-test/world-' in r['name'] for r in rows))

class BiologyRepeatCatalogTests(unittest.TestCase):
 def test_source_and_simulated_repeats_remain_distinct(self):
  from labenv.research_catalog import biology_repeat_catalog
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);p=root/'reports/biology-fresh-repeats-test';p.mkdir(parents=True)
   episodes=[dict(index=i,provenance='recorded_data' if i==0 else 'simulated_repeat',preparation_id=None if i==0 else str(i),physical_success=True,backend=dict(physics_steps=100,peak_unintended_contact_N=0.)) for i in range(3)]
   (p/'qualification.json').write_text(json.dumps(dict(status='passed',episodes=episodes,independent_preparations_analyzed=2)))
   row=biology_repeat_catalog(root)['runs'][0]
   self.assertEqual(row['independent_preparations_analyzed'],2)
   self.assertEqual([e['provenance'] for e in row['episodes']],['recorded_data','simulated_repeat','simulated_repeat'])
