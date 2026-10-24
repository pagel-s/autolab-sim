"""Diagnostic prefix under guarded Python allocator; never full-suite qualification."""
import json,os,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from scripts.qualify_software import source_manifest
out=Path(__file__).resolve().parent
snapshot=source_manifest();(out/'source-snapshot.json').write_text(json.dumps(snapshot,indent=2)+'\n')
result=dict(status='running',scope=__doc__,source_sha256=snapshot,full_software_qualified=False,
 environment={k:os.environ.get(k)for k in ('PYTHONMALLOC','MALLOC_CHECK_','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS')},iterations=[])
(out/'diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
def flatten(suite):
 for item in suite:
  if isinstance(item,unittest.TestSuite):yield from flatten(item)
  else:yield item
for repeat in range(3):
 all_tests=list(flatten(unittest.defaultTestLoader.discover(str(ROOT/'tests'))))
 end=max(i for i,t in enumerate(all_tests)if t.__class__.__module__=='test_diffraction_evidence_import_v1')
 prefix=all_tests[:end+1]
 print('DIAGNOSTIC PREFIX',repeat,len(prefix),prefix[-1].id(),flush=True)
 outcome=unittest.TextTestRunner(stream=sys.stdout,verbosity=2).run(unittest.TestSuite(prefix))
 result['iterations'].append(dict(iteration=repeat,test_count=outcome.testsRun,failures=len(outcome.failures),errors=len(outcome.errors),skipped=len(outcome.skipped)))
 (out/'diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
 if not outcome.wasSuccessful():break
result['sources_unchanged_during_run']=source_manifest()==snapshot
result['status']='completed_diagnostic'if all(not r['failures']and not r['errors']for r in result['iterations'])and result['sources_unchanged_during_run']else'failed_diagnostic'
(out/'diagnostic.json').write_text(json.dumps(result,indent=2)+'\n')
