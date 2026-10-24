"""Inspect exact whitelist bytes; optionally compare canonical staged Git blobs."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--staged', action='store_true')
args = parser.parse_args()
manifest = json.loads((OUT / 'manifest.json').read_text())
patterns = [re.compile(p) for p in (
    rb'gh[pousr]_[A-Za-z0-9]{20,}', rb'github_pat_[A-Za-z0-9_]{30,}',
    rb'hf_[A-Za-z0-9]{20,}', rb'sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{24,}',
    rb'-----BEGIN (?:OPENSSH |RSA |EC |ENCRYPTED )?PRIVATE KEY-----')]
rows = {}
if args.staged:
    for line in subprocess.check_output(['git', 'ls-files', '--stage', '-z'], cwd=ROOT).split(b'\0'):
        if line:
            metadata, name = line.split(b'\t', 1)
            rows[name.decode()] = tuple(metadata.decode().split())
errors, credentials = [], []
for row in manifest['files']:
    path = ROOT / row['path']
    raw = path.read_bytes()
    if path.is_symlink() or hashlib.sha256(raw).hexdigest() != row['sha256']:
        errors.append(row['path'])
    if raw[:4] == b'\x7fELF' or path.suffix == '.so':
        errors.append('external-binary:' + row['path'])
    for pattern in patterns:
        for match in pattern.finditer(raw):
            credentials.append(dict(path=row['path'], offset=match.start(), length=match.end()-match.start(), value='REDACTED'))
    if args.staged:
        blob = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        mode = '100755' if path.stat().st_mode & 0o111 else '100644'
        if rows.get(row['path']) != (mode, blob, '0'):
            errors.append('staged:' + row['path'])
names = {r['path'] for r in manifest['files']}
forbidden = ('078', '079', '094', '113', '116', '124')
if any(name.startswith('reports/development-owned-qualification-' + number + '/')
       for name in names for number in forbidden):
    errors.append('mutable-original-GPU-or-biology-owner-selected')
foreign = []
if args.staged:
    allowed = names | {p.relative_to(ROOT).as_posix() for p in OUT.iterdir() if p.is_file()}
    changed = set(subprocess.check_output(['git', 'diff', '--cached', '--name-only', '-z'], cwd=ROOT).decode().split('\0')) - {''}
    foreign = sorted(changed - allowed)
result = dict(status='passed' if not errors and not credentials and not foreign else 'failed',
    utc=datetime.now(timezone.utc).isoformat(), files=len(names), bytes=manifest['total_bytes'],
    staged=args.staged, mismatches=errors, credential_prefix_findings=credentials,
    foreign_staged_paths=foreign, live_GPU_and_mutable_candidates_excluded=True)
target = OUT / ('staged-payload-check.json' if args.staged else 'selection-check.json')
with target.open('x') as stream:
    json.dump(result, stream, indent=2)
    stream.write('\n')
print(json.dumps(dict(status=result['status'], files=len(names), mismatches=len(errors),
    credential_findings=len(credentials), foreign_staged=len(foreign))))
raise SystemExit(0 if result['status'] == 'passed' else 1)
