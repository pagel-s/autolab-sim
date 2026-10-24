"""Export an independently bound recorded lab replay, without running physics."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.portable_replay import DEFAULT_CASES, export_bundle
from labenv.owned_command import watch_parent

def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    parser.add_argument('--case', action='append')
    parser.add_argument('--scientific-report', type=Path, help='Bound evaluator-only scientific-consequences projection')
    args = parser.parse_args()
    args.report.mkdir(parents=True, exist_ok=False)
    result = dict(status='failed', recorded_only=True, gpu_physics_started=False)
    try:
        result.update(export_bundle(ROOT, args.output, cases=tuple(args.case or DEFAULT_CASES), scientific_report=args.scientific_report))
        shutil.copyfile(args.output / 'manifest.json', args.report / 'manifest.json')
        shutil.copyfile(args.output / 'MANIFEST.sha256', args.report / 'MANIFEST.sha256')
        for name in ('labenv/portable_replay.py', 'scripts/export_portable_replay.py', 'scripts/serve_portable_replay.py'):
            path = args.report / 'sources' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
        result['source_sha256'] = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in (
            'labenv/portable_replay.py', 'scripts/export_portable_replay.py', 'scripts/serve_portable_replay.py')}
    except BaseException as exc:
        result.update(error=repr(exc))
        raise
    finally:
        (args.report / 'qualification.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
