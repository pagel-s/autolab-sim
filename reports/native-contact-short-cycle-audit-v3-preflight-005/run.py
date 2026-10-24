from datetime import datetime, timezone
import ast
import hashlib
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
names=['labenv/contact_short_cycle_audit_v3.py','scripts/assess_native_contact_short_cycle_cpu_v3.py',
    'tests/test_contact_short_cycle_audit_v3.py','docs/contact-short-cycle-independent-audit-v3.md']
hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in names}
command=[str(ROOT/'.cache/python-stability-001/install/bin/python3.12'),'-X','faulthandler',
    '-m','unittest','discover','-s','tests','-p','test_contact_short_cycle_audit_v3.py','-v']
results=[]
for label,pythonpath in (
    ('software',str(ROOT/'.cache/python-stability-001/bootstrap')+':'+str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages')),
    ('native',str(ROOT/'integrations/contact_cpu_bootstrap_v1'))):
    env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',PYTHONNOUSERSITE='1',CUDA_VISIBLE_DEVICES='',PYTHONPATH=pythonpath)
    result=subprocess.run(command,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
    (OUT/(label+'.log')).write_text(result.stdout)
    results.append(dict(environment=label,command=command,PYTHONPATH=pythonpath,returncode=result.returncode))
parsed={name:bool(ast.parse((ROOT/name).read_text())) for name in names if name.endswith('.py')}
unchanged=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in hashes.items())
report=dict(status='passed' if unchanged and all(row['returncode']==0 for row in results) else 'failed',
    observed_utc=datetime.now(timezone.utc).isoformat(),results=results,AST=parsed,source_sha256=hashes,
    sources_unchanged_during_tests=unchanged,actual_model_or_SDK_calls=False)
(OUT/'assessment.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report))
