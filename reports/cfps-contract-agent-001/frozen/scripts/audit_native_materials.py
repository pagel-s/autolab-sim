"""Recompute the native materials campaign audit without rerunning physics."""
import argparse
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_material_campaign_audit import write_audit

p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);a=p.parse_args()
r=write_audit(a.folder)
print({k:r.get(k) for k in ('status','execution_integrity_passed','complete_mobile_campaign','scientific_valid_trials','scientific_invalid_trials','scientific_unscored_trials','error')})
for c in r['checks']:
    if not c['passed']:print('FAILED',c['name'])
raise SystemExit(0 if r['execution_integrity_passed'] else 1)
