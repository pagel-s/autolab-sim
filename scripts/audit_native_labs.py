"""Audit saved native GPU laboratory execution, including source integrity."""
import argparse
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.native_lab_audit import audit
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args()
raw=(a.run/'qualification.json').read_bytes();report=json.loads(raw)
result=audit(report)
sources=report.get('source_sha256',{})
intact=bool(sources) and all((a.run/name).is_file() and hashlib.sha256((a.run/name).read_bytes()).hexdigest()==digest for name,digest in sources.items())
result['checks'].append(dict(name='executed_source_snapshots',passed=intact))
result['status']='passed' if all(c['passed'] for c in result['checks']) else 'failed'
result.update(qualification_sha256=hashlib.sha256(raw).hexdigest(),audit_source_sha256=hashlib.sha256((ROOT/'labenv/native_lab_audit.py').read_bytes()).hexdigest())
source_files=[ROOT/'labenv/native_lab_audit.py',ROOT/'labenv/native_numeric_audit.py',Path(__file__)]
folder=a.run/'native-auditor';folder.mkdir(exist_ok=True)
result['audit_sources_sha256']={}
for source in source_files:
    data=source.read_bytes();(folder/source.name).write_bytes(data)
    result['audit_sources_sha256'][source.name]=hashlib.sha256(data).hexdigest()
(a.run/'native-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2));sys.exit(0 if result['status']=='passed' else 1)
