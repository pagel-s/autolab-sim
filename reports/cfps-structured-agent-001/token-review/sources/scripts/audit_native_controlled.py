"""Audit terminal native public-controller runs without altering original evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_control_audit import audit_run
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args()
try:result=audit_run(a.run)
except (OSError,ValueError,KeyError,TypeError) as exc:
    result=dict(status='failed',error=repr(exc),checks=[dict(name='readable_native_execution_evidence',passed=False)],
        scientific_valid_worlds=None,scope='Missing, invalid or never-executed evidence is not a passing scientific result')
sources=[Path(__file__),*(ROOT/'labenv'/name for name in ('native_control_audit.py','native_experiment_audit.py','native_numeric_audit.py','native_scientific_plan.py'))]
folder=a.run/'control-auditor';folder.mkdir(exist_ok=True);result['audit_sources_sha256']={}
for source in sources:
    raw=source.read_bytes();(folder/source.name).write_bytes(raw);result['audit_sources_sha256'][source.name]=hashlib.sha256(raw).hexdigest()
(a.run/'control-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],checks=len(result['checks']),failed=[c['name'] for c in result['checks'] if not c['passed']],scientific_valid_worlds=result['scientific_valid_worlds']),indent=2))
sys.exit(0 if result['status']=='passed' else 1)
