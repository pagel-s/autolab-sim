"""Recompute native placement vision evidence without rerunning inference/physics."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_placement_model_audit import write_audit

p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);a=p.parse_args()
r=write_audit(a.folder)
print({k:r.get(k) for k in ('status','execution_integrity_passed','scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes','useful_recovery_executed','initial_action_selectivity','error')})
for c in r['checks']:
    if not c['passed']:print('FAILED',c['name'])
raise SystemExit(0 if r['execution_integrity_passed'] else 1)
