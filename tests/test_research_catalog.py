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
