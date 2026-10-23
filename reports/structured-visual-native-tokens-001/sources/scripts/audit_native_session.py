"""Recompute independent native episode evidence without rerunning physics."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_session_audit import write_audit
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('folder',type=Path)
args=parser.parse_args();result=write_audit(args.folder)
print(result['status'],len(result['checks']),'checks')
for check in result['checks']:
    if not check['passed']:print('FAILED',check['name'])
raise SystemExit(0 if result['execution_integrity_passed'] else 1)
