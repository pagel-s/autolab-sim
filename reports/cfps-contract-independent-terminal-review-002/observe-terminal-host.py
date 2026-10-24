"""Read-only actual-host closure of the five declared137/138/token generations."""
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
rows=[]
for role,pid,ticks in [('actor_supervisor',2949887,22935115),('actor',2949888,22935118),
    ('review_supervisor',2949890,22935124),('reviewer',2949891,22935128),('installed_token',2993012,23321464)]:
    row=dict(role=role,pid=pid,recorded_start_ticks=ticks)
    try:
        raw=(Path('/proc')/str(pid)/'stat').read_text();fields=raw.rsplit(')',1)[1].split()
        row.update(stat=raw,proc_exists=True,same_generation_running=int(fields[19])==ticks and fields[0] not in ('Z','X','x'))
    except FileNotFoundError:row.update(proc_exists=False,same_generation_running=False)
    rows.append(row)
observer=dict(pid=os.getpid(),stat=Path('/proc/self/stat').read_text(),executable=os.readlink('/proc/self/exe'))
assert observer['pid']>1 and observer['stat'].startswith(str(observer['pid'])+' ')
host=dict(observed_utc=datetime.now(timezone.utc).isoformat(),observer=observer,processes=rows,
    source_changes=False,signals_sent=False,model_http_token_or_sdk_calls=False)
path=OUT/'postterminal-host.json'
with path.open('x') as f:f.write(json.dumps(host,indent=2)+'\n')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
result=dict(status='passed' if all(not row['same_generation_running'] for row in rows) else 'failed',
    input_sha256={str(p.relative_to(ROOT)):sha(p) for p in (OUT/'review.json',path,Path(__file__))},
    original_generations_checked=5,reviewer_terminal_integrity_verified=True,
    scientific_success=False,installed_token_runtime_stability_qualified=False)
with (OUT/'postterminal-review.json').open('x') as f:f.write(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],observer_pid=observer['pid'],original_generations_checked=5)))
