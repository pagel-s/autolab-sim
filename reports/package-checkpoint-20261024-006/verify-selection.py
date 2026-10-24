from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
manifest = json.loads((OUT / 'manifest.json').read_text())
errors, findings = [], []
patterns = [re.compile(pattern) for pattern in (
    rb'gh[pousr]_[A-Za-z0-9]{20,}',
    rb'github_pat_[A-Za-z0-9_]{30,}',
    rb'hf_[A-Za-z0-9]{20,}',
    rb'sk-(?:proj-|svcacct-)?[A-Za-z0-9_-]{24,}',
    rb'-----BEGIN (?:OPENSSH |RSA |EC |ENCRYPTED )?PRIVATE KEY-----',
)]
for row in manifest['files']:
    path = ROOT / row['path']
    data = path.read_bytes()
    if path.is_symlink() or hashlib.sha256(data).hexdigest() != row['sha256']:
        errors.append(row['path'])
    if data[:4] == b'\x7fELF' or path.suffix == '.so':
        errors.append('runtimebinary:' + row['path'])
    for pattern in patterns:
        for match in pattern.finditer(data):
            findings.append(dict(path=row['path'], offset=match.start(),
                                 length=match.end() - match.start(), value='REDACTED'))
result = dict(status='passed' if not errors and not findings else 'needs_review',
    utc=datetime.now(timezone.utc).isoformat(),
    files=len(manifest['files']), bytes=manifest['total_bytes'],
    exact_current_manifest_bytes=not errors, mismatches=errors,
    credential_prefix_findings=findings,
    external_runtime_binary_exclusions=len(manifest['excluded']),
    later_unfinished_candidates_excluded=not any(
        '/native-corrected-provider-candidate-001/' in row['path']
        or '/diffraction-forward-candidate-001/' in row['path']
        for row in manifest['files']))
(OUT / 'selection-check.json').write_text(json.dumps(result, indent=2) + '\n')
print(dict(status=result['status'], files=result['files'], bytes=result['bytes'],
           mismatches=len(errors), credential_findings=len(findings)))
raise SystemExit(0 if result['status'] == 'passed' else 1)
