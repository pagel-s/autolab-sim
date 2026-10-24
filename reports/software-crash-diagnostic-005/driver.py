from pathlib import Path
import sys,json,os
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from scripts.qualify_software import source_manifest,worker
out=Path(__file__).resolve().parent
sources=source_manifest();(out/'source-snapshot.json').write_text(json.dumps(sources,indent=2)+'\n')
(out/'environment.json').write_text(json.dumps({k:os.environ.get(k) for k in ('PYTHONMALLOC','MALLOC_CHECK_','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS')},indent=2)+'\n')
raise SystemExit(worker(out,sources))
