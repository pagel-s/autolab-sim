"""V2 independent short-cycle assessment; native bootstrap has a separate domain."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.contact_short_cycle_audit_v2 import assess_campaign


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('campaign','owner-record','host-observations','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    paths=[p.resolve() for p in (args.campaign,args.owner_record,args.host_observations,args.output)]
    if not all(p.is_relative_to(ROOT/'reports') for p in paths) or paths[1].name!='launch.json':
        parser.error('Reports-owned campaign, exact launch.json, host-proof manifest and fresh output required')
    campaign,owner,host,out=paths
    out.mkdir(parents=True,exist_ok=False)
    files=[Path(__file__),ROOT/'labenv/contact_short_cycle_audit_v2.py',ROOT/'labenv/contact_short_cycle_audit_v1.py']
    source_sha256={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest() for path in files}
    for path in files:
        target=out/'sources'/path.relative_to(ROOT)
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(path.read_bytes())
    result=assess_campaign(campaign,owner,host,root=ROOT)
    if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=value for name,value in source_sha256.items()):
        result.update(status='not_qualified',bounded_cpu_short_cycle_numerical_qualified=False,
            force_acquisition_qualified=False,error='Independent assessor source changed during evaluation')
    result.update(assessed_utc=datetime.now(timezone.utc).isoformat(),review_source_sha256=source_sha256)
    (out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result['status'])
    return 0 if result['bounded_cpu_short_cycle_numerical_qualified'] else 1


if __name__=='__main__':raise SystemExit(main())
