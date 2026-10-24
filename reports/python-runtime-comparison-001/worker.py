import faulthandler,hashlib,json,os,site,sys,sysconfig,unittest
from pathlib import Path
faulthandler.enable()
ROOT=Path(__file__).resolve().parents[2];OUT=Path(sys.argv[1]);sys.path.insert(0,str(ROOT))
site.addsitedir(str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'))
from scripts.qualify_software import source_manifest
sources=source_manifest()
metadata=dict(version=sys.version,executable=sys.executable,config_args=sysconfig.get_config_var('CONFIG_ARGS'),site_packages=str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'),allocator=os.environ.get('PYTHONMALLOC'),source_sha256=sources)
OUT.joinpath('metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
with OUT.joinpath('unittest.txt').open('w')as stream:
 result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.discover(str(ROOT/'tests'),pattern='test_native_source_run_assessment_v2.py'))
import numpy
loaded={name:dict(path=module.__file__,sha256=hashlib.sha256(Path(module.__file__).read_bytes()).hexdigest())for name,module in sys.modules.copy().items()if getattr(module,'__file__',None)and module.__file__.endswith('.so')}
unchanged=source_manifest()==sources
report=dict(status='passed'if result.wasSuccessful()and unchanged else'failed',test_count=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),sources_unchanged=unchanged,numpy_version=numpy.__version__,loaded_native_modules=loaded,physics_started=False,model_inference_started=False)
OUT.joinpath('result.json').write_text(json.dumps(report,indent=2)+'\n')
raise SystemExit(0 if report['status']=='passed'else 1)
