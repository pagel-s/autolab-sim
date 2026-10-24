"""Inspect the scientific-lab package or serve an explicitly recorded replay."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    status = commands.add_parser('status', help='Read-only service, owner and receipt inventory')
    status.add_argument('--json', action='store_true')
    status.add_argument('--offline', action='store_true', help='Do not query loopback health endpoints')
    replay = commands.add_parser('replay', help='Serve immutable recorded evidence; no model, GPU or physics')
    replay.add_argument('--bundle', required=True, type=Path)
    replay.add_argument('--port', type=int, default=8802)
    replay.add_argument('--expected-manifest-sha256')
    args = parser.parse_args(argv)
    if args.command == 'replay':
        from labenv.portable_replay import serve_main
        values = ['--bundle', str(args.bundle), '--port', str(args.port)]
        if args.expected_manifest_sha256:
            values += ['--expected-manifest-sha256', args.expected_manifest_sha256]
        return serve_main(values)
    from labenv.hackathon_package import snapshot
    value = snapshot(ROOT, check_services=not args.offline)
    if args.json:
        print(json.dumps(value, indent=2, allow_nan=False))
        return 0
    print('AutoLab — rehearse before you experiment')
    print('Read-only status at ' + value['observed_utc'])
    for row in value['services']:
        state = 'reachable' if row['reachable'] else 'unchecked' if row['reachable'] is None else 'not reachable'
        print(f"  {row['name']}: {state}" + (f" — {row['url']}" if row['url'] else ''))
    print('\nEvidence receipts (saved status is not live ownership):')
    for name, row in value['receipts'].items():
        print(f"  {name}: {row.get('declared_status', 'not yet saved')}")
    live = [r['owner'] for r in value['owners'] if r['verified']]
    print('\nVerified recent owners: ' + (', '.join(live) if live else 'none observed; restricted /proc may limit inspection'))
    print('Overall goal remains open. Goals/evidence: docs/expansion-status.md')
    print('Launch and replay: docs/expansion-runbook.md')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
