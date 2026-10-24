"""V5 exact JSON replay and postterminal closure; no physical rerun or invented receipt."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.contact_short_cycle_audit_v5 import IMMUTABLE_SOURCES, PRIOR_OPERATIONAL_SOURCES, assess_campaign


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('campaign','owner-record','host-observations','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    campaign,owner,host,out=[p.resolve() for p in (args.campaign,args.owner_record,args.host_observations,args.output)]
    if not all(p.is_relative_to(ROOT/'reports') for p in (campaign,owner,host,out)):
        parser.error('Reports-owned exact145 inputs and fresh output required')
    out.mkdir(parents=True,exist_ok=False)
    names=[*IMMUTABLE_SOURCES,*PRIOR_OPERATIONAL_SOURCES,
        'labenv/contact_short_cycle_audit_v5.py','scripts/assess_native_contact_short_cycle_cpu_v5.py']
    sources={}
    for name in names:
        data=(ROOT/name).read_bytes();sources[name]=hashlib.sha256(data).hexdigest()
        target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    result=assess_campaign(campaign,owner,host,root=ROOT)
    if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest for name,digest in sources.items()):
        result.update(status='not_qualified',bounded_cpu_short_cycle_numerical_qualified=False,
            force_acquisition_qualified=False,error='Independent assessor source changed during evaluation')
    result.update(assessed_utc=datetime.now(timezone.utc).isoformat(),review_source_sha256=sources)
    (out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(result['status'])
    return 0 if result['bounded_cpu_short_cycle_numerical_qualified'] else 1


if __name__=='__main__': raise SystemExit(main())
