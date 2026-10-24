"""Independent zero-step constructor or bounded-cycle V3 assessment."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.contact_short_cycle_audit_v3 import assess_campaign, assess_construction


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('construction', 'matrix'), default='matrix')
    for name in ('campaign', 'owner-record', 'host-observations', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    paths = [path.resolve() for path in (args.campaign, args.owner_record, args.host_observations, args.output)]
    if not all(path.is_relative_to(ROOT/'reports') for path in paths) or paths[1].name != 'launch.json':
        parser.error('Reports-owned capture, exact launch.json, host-proof manifest and fresh output required')
    campaign, owner, host, out = paths
    out.mkdir(parents=True, exist_ok=False)
    names = ['labenv/contact_short_cycle_audit_v1.py', 'labenv/contact_short_cycle_audit_v2.py',
        'labenv/contact_short_cycle_audit_v3.py', 'scripts/assess_native_contact_short_cycle_cpu_v3.py']
    source_sha256 = {}
    for name in names:
        path = ROOT/name
        data = path.read_bytes()
        source_sha256[name] = hashlib.sha256(data).hexdigest()
        target = out/'sources'/name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    assessor = assess_construction if args.mode == 'construction' else assess_campaign
    result = assessor(campaign, owner, host, root=ROOT)
    if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != digest for name, digest in source_sha256.items()):
        result.update(status='not_qualified', construction_readback_qualified=False,
            bounded_cpu_short_cycle_numerical_qualified=False, force_acquisition_qualified=False,
            error='Independent assessor source changed during evaluation')
    result.update(assessed_utc=datetime.now(timezone.utc).isoformat(), review_source_sha256=source_sha256)
    (out/'qualification.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(result['status'])
    qualified = result.get('construction_readback_qualified', False) if args.mode == 'construction' else result['bounded_cpu_short_cycle_numerical_qualified']
    return 0 if qualified else 1


if __name__ == '__main__':
    raise SystemExit(main())
