"""Assess a terminal adaptive scientific campaign without inference or physics."""
import argparse
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.adaptive_scientific_campaign_audit import audit


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('--owner',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False);result=audit(a.campaign,ROOT,a.owner)
    (a.output/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result['status'],result['execution_integrity_passed'],len(result['checks']),flush=True)
    return 0 if result['execution_integrity_passed']else 1


if __name__=='__main__':raise SystemExit(main())
