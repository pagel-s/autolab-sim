"""Read exact gate171 generations; no signaling or job/runtime mutation."""
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
review = OUT/'review.json'
rows = []
for role, pid, ticks in [('supervisor', 3013092, 23568412), ('worker', 3013093, 23568419)]:
    path = Path('/proc')/str(pid)/'stat'
    row = dict(role=role, expected_pid=pid, expected_start_ticks=ticks)
    try:
        raw = path.read_text()
        fields = raw.rsplit(')', 1)[1].split()
        row.update(stat=raw, actual_start_ticks=int(fields[19]), state=fields[0],
                   original_generation_active=int(fields[19]) == ticks and fields[0] not in ('Z', 'X', 'x'))
    except (FileNotFoundError,ProcessLookupError):
        row.update(stat=None, original_generation_active=False, absent=True)
    rows.append(row)
observer = dict(pid=os.getpid(), stat=Path('/proc/self/stat').read_text(),
                executable=os.readlink('/proc/self/exe'))
assert observer['pid'] > 1 and observer['stat'].startswith(str(observer['pid'])+' '), 'Actual host namespace required'
host = dict(observed_utc=datetime.now(timezone.utc).isoformat(), observer=observer, generations=rows,
            read_only=True, signals_sent=False)
host_path = OUT/'postterminal-host.json'
with host_path.open('x') as stream: stream.write(json.dumps(host, indent=2)+'\n')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
result = dict(status='passed' if all(not row['original_generation_active'] for row in rows) else 'failed',
    input_sha256={str(path.relative_to(ROOT)): sha(path) for path in (review, host_path, Path(__file__))},
    check_count=2, scientific_qualification=False, physical_qualification=False)
with (OUT/'postterminal-review.json').open('x') as stream: stream.write(json.dumps(result, indent=2)+'\n')
print(json.dumps(dict(status=result['status'], observer_pid=observer['pid'], generations=rows)))
