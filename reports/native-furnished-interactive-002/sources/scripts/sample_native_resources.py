"""Bounded GPU residency samples alongside native laboratory physics progress.

Reports observed device totals, including desktop/other GPU users. This is not
a whole-run peak, a per-process allocation measurement or a throughput benchmark.
"""
import argparse
import hashlib
import json
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path)
p.add_argument('--samples',type=int,default=12);p.add_argument('--interval',type=float,default=1.)
a=p.parse_args()
if not 1<=a.samples<=30 or not .1<=a.interval<=2. or a.samples*a.interval>60:
    p.error('Sampling must be bounded to at most 60 seconds')
if not (a.run/'scene.json').is_file():p.error('An initialized native run is required')
rows=[]
for k in range(a.samples):
    raw=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.used,memory.total,utilization.gpu',
                                 '--format=csv,noheader,nounits'],text=True,timeout=10)
    devices=[]
    for line in raw.strip().splitlines():
        name,used,total,util=[v.strip() for v in line.split(',')]
        devices.append(dict(name=name,used_MiB=int(used),total_MiB=int(total),utilization_percent=int(util)))
    try:progress=json.loads((a.run/'progress.json').read_text())
    except (OSError,ValueError):progress={}
    rows.append(dict(at_utc=datetime.now(timezone.utc).isoformat(),physics_steps=progress.get('steps'),devices=devices))
    if k<a.samples-1:time.sleep(a.interval)
report=dict(status='sampled',scope=__doc__,samples=rows,
            observed_max_device_used_MiB=max(d['used_MiB'] for r in rows for d in r['devices']),
            monitor_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
(a.run/'resource-usage.json').write_text(json.dumps(report,indent=2)+'\n')
(a.run/'sample_native_resources.py').write_bytes(Path(__file__).read_bytes())
print('Observed maximum device usage',report['observed_max_device_used_MiB'],'MiB in',len(rows),'bounded samples')
