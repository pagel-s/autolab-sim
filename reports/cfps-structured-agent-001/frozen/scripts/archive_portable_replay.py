"""Package verified portable replay files for transfer without extra dependencies."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import watch_parent
from labenv.portable_replay import verify_bundle

def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True, type=Path)
    parser.add_argument('--archive', required=True, type=Path)
    parser.add_argument('--report', required=True, type=Path)
    args = parser.parse_args()
    args.report.mkdir(parents=True, exist_ok=False)
    result = dict(status='failed', recorded_only=True, no_scientific_improvement_claim=True)
    try:
        manifest = verify_bundle(args.bundle)
        args.archive.parent.mkdir(parents=True, exist_ok=True)
        files = sorted([*manifest['files'], 'manifest.json', 'MANIFEST.sha256'])
        with zipfile.ZipFile(args.archive, 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for name in files:
                archive.write(args.bundle / name, 'autolab-replay/' + name)
        with zipfile.ZipFile(args.archive) as archive:
            if archive.testzip() is not None or sorted(archive.namelist()) != ['autolab-replay/' + name for name in files]:
                raise ValueError('Transfer archive failed complete CRC/file membership check')
        if verify_bundle(args.bundle) != manifest:
            raise ValueError('Replay bundle changed during archiving')
        sha = hashlib.sha256()
        with args.archive.open('rb') as source:
            while chunk := source.read(1024 * 1024):
                sha.update(chunk)
        result.update(status='archive_verified', files=len(files), bytes=args.archive.stat().st_size,
                      sha256=sha.hexdigest(), manifest_sha256=(args.bundle / 'MANIFEST.sha256').read_text().strip(),
                      source_bundle_unchanged=True, system_requirements='Python3.10+ standard library; browser with WebGL')
    except BaseException as exc:
        result['error'] = repr(exc)
        raise
    finally:
        (args.report / 'qualification.json').write_text(json.dumps(result, indent=2) + '\n')
        (args.report / 'archive_portable_replay.py').write_bytes(Path(__file__).read_bytes())
    print(json.dumps(result, indent=2))
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
