import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
names=['labenv/software_module_qualification_v1.py','scripts/qualify_software_isolated_modules_v1.py',
    'tests/test_software_module_qualification_v1.py','docs/python-module-isolated-qualification-v1.md']
sources={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in names}
command=[str(ROOT/'.cache/python-stability-001/install/bin/python3.12'),'-X','faulthandler','-m','unittest',
    'discover','-s','tests','-p','test_software_module_qualification_v1.py','-v']
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',CUDA_VISIBLE_DEVICES='',
    PYTHONPATH=str(ROOT/'.cache/python-stability-001/bootstrap')+':'+str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'))
result=subprocess.run(command,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
(OUT/'stdout-stderr.log').write_text(result.stdout)
parsed={name:bool(ast.parse((ROOT/name).read_text())) for name in names if name.endswith('.py')}
unchanged=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in sources.items())
report=dict(status='passed' if result.returncode==0 and unchanged else 'failed',
    observed_utc=datetime.now(timezone.utc).isoformat(),command=command,returncode=result.returncode,
    AST=parsed,source_sha256=sources,sources_unchanged_during_tests=unchanged,
    fixture_processes_only=True,production_full_suite_launched=False,actual_scientific_SDK_or_model_calls=False)
(OUT/'assessment.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
