"""Audit a preserved run without importing Isaac or using the GPU."""
import argparse,json,sys,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from labenv.physical_handoff_audit import audit_handoffs
parser=argparse.ArgumentParser();parser.add_argument('run',type=Path);args=parser.parse_args()
report=json.loads((args.run/'qualification.json').read_text())
result=audit_handoffs(report)
if hashlib.sha256((args.run/'source.py').read_bytes()).hexdigest()!=report.get('source_sha256'):
    result['status']='failed';result['failures'].append('Executed source snapshot hash mismatch')
(args.run/'handoff-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2));sys.exit(result['status']!='passed')
