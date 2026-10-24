"""Read only the two completed synthetic-XRD validation generations in the genuine host namespace."""
import json, os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
out = ROOT / 'reports/synthetic-xrd-benchmark-independent-result-review-001/actual-host.json'
if out.exists():
    raise FileExistsError(out)
rows = {}
for pid, ticks in [(3143818, 24366232), (3143819, 24366237)]:
    try:
        raw = Path(f'/proc/{pid}/stat').read_text()
        fields = raw.rsplit(')', 1)[1].split()
        rows[str(pid)] = dict(present=True, raw_stat=raw,
                              original_start_ticks=ticks,
                              original_generation_alive=int(fields[19]) == ticks)
    except (FileNotFoundError, ProcessLookupError):
        rows[str(pid)] = dict(present=False, original_start_ticks=ticks,
                              original_generation_alive=False)
result = dict(utc=datetime.now(timezone.utc).isoformat(), observer_pid=os.getpid(),
              observer_raw_stat=Path('/proc/self/stat').read_text(), roles=rows,
              scope='Read-only genuine-host terminal generation observation; no process signals.')
out.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(roles=len(rows), all_original_generations_inactive=all(
    not row['original_generation_alive'] for row in rows.values()))))
