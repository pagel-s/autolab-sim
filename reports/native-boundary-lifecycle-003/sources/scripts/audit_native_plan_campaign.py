"""Recompute a refusal-aware native plan campaign audit without rerunning it."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_plan_campaign_audit import write_audit

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('folder',type=Path)
args=parser.parse_args();result=write_audit(args.folder)
print({key:result.get(key) for key in ('status','execution_integrity_passed','rehearsal_requested','scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes','error')})
for row in result['checks']:
    if not row['passed']:print('FAILED',row['name'])
raise SystemExit(0 if result['execution_integrity_passed'] else 1)
