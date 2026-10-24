"""Read-only real-host postterminal generation observation; no process signals."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
CAMPAIGN=ROOT/'reports/native-contact-short-cycle-cpu-002'
OWNER=ROOT/'reports/development-owned-qualification-143'
launch=json.loads((OWNER/'launch.json').read_text())
life=json.loads((OWNER/'command/owner.json').read_text())
roles=[('outer',launch['jobs'][0]['pid'],launch['jobs'][0]['start_ticks']),
       ('coordinator',life['owned_pid'],life['owned_start_ticks'])]
for s,i in ((64,96),(64,192),(128,96),(128,192)):
    name=f'substeps-{s}-iterations-{i}'
    row=json.loads((CAMPAIGN/('owner-'+name)/'owner.json').read_text())
    roles.append((name,row['owned_pid'],row['owned_start_ticks']))
rows=[]
for role,pid,ticks in roles:
    path=Path('/proc')/str(pid)
    row=dict(role=role,pid=pid,recorded_start_ticks=ticks)
    try:
        stat=(path/'stat').read_text()
        values=stat.rsplit(')',1)[1].split()
        row.update(proc_exists=True,stat=stat,same_generation_running=int(values[19])==ticks and values[0] not in ('Z','X','x'))
    except FileNotFoundError:
        row.update(proc_exists=False,same_generation_running=False)
    rows.append(row)
result=dict(observed_utc=datetime.now(timezone.utc).isoformat(),reviewer_host_pid=os.getpid(),
    reviewer_proc_self=Path('/proc/self').resolve().name,processes=rows,
    all_original_generations_inactive=all(row['same_generation_running'] is False for row in rows),
    SDK_calls=0,model_calls=0,signals_sent=0,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
(OUT/'postterminal-host.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
