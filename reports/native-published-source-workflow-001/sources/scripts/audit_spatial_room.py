"""Recompute the independent spatial room audit from frozen execution evidence."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_spatial_audit import write_audit

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);a=p.parse_args();result=write_audit(a.folder)
    print(json.dumps(dict(status=result['status'],checks=len(result['checks']),valid=result['scientific_valid_episodes']),indent=2))
    raise SystemExit(0 if result['status']=='passed' else 1)
