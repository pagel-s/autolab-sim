"""Temporary lease guardian for an already-live owned simulator without its FD.

Uses a Linux pidfd, so PID reuse cannot prolong or redirect ownership. This is
recovery infrastructure; newly launched GPU jobs must inherit their own lease.
"""
import argparse
import hashlib
import json
import os
import select
import sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pid',type=int,required=True)
p.add_argument('--run',type=Path,required=True);a=p.parse_args()
target=a.run.resolve();parts=Path(f'/proc/{a.pid}/cmdline').read_bytes().split(b'\0')
if str(target).encode() not in parts or not any(v.endswith(b'/scripts/qualify_native_labs.py') for v in parts):
    raise ValueError('Target is not the declared owned native simulator')
pidfd=os.pidfd_open(a.pid)
report=dict(status='waiting_for_gpu_lease',pid=a.pid,guardian_pid=os.getpid(),started_utc=datetime.now(timezone.utc).isoformat(),
    scope=__doc__,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
def save():(target.parent/'lease-recovery.json').write_text(json.dumps(report,indent=2)+'\n')
save()
with GpuLease(ROOT/'reports/.lab-gpu-owner.lock') as lease:
    poll=select.poll();poll.register(pidfd,select.POLLIN)
    if poll.poll(0):report['status']='target_exited_before_lease_acquisition'
    else:
        report.update(status='protecting_live_native_process',lease=lease.metadata());save()
        poll.poll();report['status']='target_exited_lease_released'
os.close(pidfd);report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
