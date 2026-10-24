"""Whitelist completed source/evidence; never sweep mutable jobs or runtimes."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
APP = ['README.md', 'docs/expansion-status.md', 'docs/expansion-runbook.md',
       'docs/synthetic-xrd-operator-view-v1.md',
       'reports/package-checkpoint-20261024-006/delivery.json']
PROMOTION = 'reports/native-corrected-provider-promotion-design-001/actual-promotion-v3.json'
APP += [r['target'] for r in json.loads((ROOT / PROMOTION).read_text())['files']]
FOLDERS = [
    'diffraction-forward-candidate-001', 'diffraction-forward-independent-review-001',
    'synthetic-xrd-benchmark-candidate-001', 'synthetic-xrd-benchmark-validation-001',
    'synthetic-xrd-benchmark-independent-source-review-001',
    'synthetic-xrd-benchmark-independent-result-review-001',
    'synthetic-xrd-benchmark-hardening-001', 'synthetic-xrd-benchmark-hardening-002',
    'synthetic-xrd-benchmark-hardening-validation-002',
    'synthetic-xrd-hardening-independent-review-001',
    'synthetic-xrd-hardening-independent-review-002',
    'synthetic-xrd-hardening-independent-result-review-002',
    'synthetic-xrd-hardening-run-preparation-002',
    'synthetic-xrd-operator-view-candidate-001', 'synthetic-xrd-operator-view-candidate-002',
    'synthetic-xrd-operator-independent-review-001', 'synthetic-xrd-operator-export-001',
    'synthetic-xrd-operator-service-preparation-001',
    'synthetic-xrd-operator-http-independent-001', 'synthetic-xrd-operator-browser-001',
    'synthetic-xrd-local-actor-adapter-candidate-001',
    'native-corrected-provider-candidate-001', 'native-corrected-provider-candidate-002',
    'native-corrected-provider-independent-review-001',
    'native-corrected-provider-root-review-002',
    'native-corrected-provider-promotion-design-001',
    'native-corrected-provider-promotion-independent-review-001',
    'native-corrected-room-integration-candidate-001',
    'native-corrected-room-integration-candidate-002',
    'native-corrected-room-integration-independent-review-001',
    'python-runtime-full-assessment-012', 'python-runtime-independent-review-012',
    'python-runtime-independent-review-012-corrected-001', 'software-qualification-175',
    'native-physics-queue-review-006', 'native-physics-queue-review-007',
    'development-owned-qualification-149',
]


def main():
    selected = {ROOT / n for n in APP}
    for name in FOLDERS:
        folder = ROOT / 'reports' / name
        if not folder.is_dir():
            raise ValueError('Expected completed folder absent: ' + name)
        selected.update(p for p in folder.rglob('*') if p.is_file())
    files, excluded = [], []
    for path in sorted(selected):
        name = path.relative_to(ROOT).as_posix()
        if path.is_symlink():
            raise ValueError('Unexpected symlink: ' + name)
        if any(v in path.parts for v in ('__pycache__', '.git', 'kernel-cache', 'warp-cpu-cache')) or path.suffix in ('.pyc', '.o', '.a'):
            excluded.append(dict(path=name, reason='Generated cache/object; not admitted evidence'))
            continue
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        if raw[:4] == b'\x7fELF' or path.suffix == '.so':
            if '/frozen/vendor/' not in name and '/frozen/.cache/' not in name:
                raise ValueError('Unexpected external binary: ' + name)
            excluded.append(dict(path=name, bytes=len(raw), sha256=digest,
                reason='Installed external binary remains locally retained and hash-pinned, not redistributed'))
            continue
        if len(raw) > 50_000_000:
            raise ValueError('Oversize nonruntime file: ' + name)
        for marker in (b'-----BEGIN OPENSSH PRIVATE KEY-----', b'-----BEGIN RSA PRIVATE KEY-----', b'-----BEGIN EC PRIVATE KEY-----'):
            if marker in raw:
                raise ValueError('Private key marker: ' + name)
        files.append(dict(path=name, sha256=digest, bytes=len(raw)))
    manifest = dict(schema_version='reviewed-development-package-1',
        recorded_utc=datetime.now(timezone.utc).isoformat(),
        scope='Completed synthetic XRD forward/acquisition/strict replay and actual149/8813 public view; reviewed provider/room promotion and actual175 full-suite/independent closure. Preserved source-review/formatter refusals. Live149 is point-time service evidence, not terminal closure. Native full-room SDK geometry/profile/driver and local actor runner still under development and excluded. Original GPU owners and mutable caches are excluded.',
        file_count=len(files), total_bytes=sum(r['bytes'] for r in files), files=files, excluded=excluded)
    with (OUT / 'manifest.json').open('x') as stream:
        json.dump(manifest, stream, indent=2)
        stream.write('\n')
    (OUT / 'paths.nul').write_bytes(b''.join(r['path'].encode()+b'\0' for r in files))
    print(json.dumps(dict(files=len(files), bytes=manifest['total_bytes'], excluded=len(excluded))))


if __name__ == '__main__':
    main()
