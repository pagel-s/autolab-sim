"""Owned subprocess with an explicit inherited coordinator GPU lease.

Preserves the source-frozen ordinary ownership/signalling lifecycle, while
passing only the verified lease descriptor through the normal GpuLease API.

This helper does not infer test success or scientific validity. GPU workers enter GpuLease.from_environment to verify their inherited handle.
This helper neither acquires nor bypasses the coordinator lease.
"""
from datetime import datetime,timezone
import json
import os
from pathlib import Path
import select
import signal
import subprocess
import threading
import time

PARENT_ENVIRONMENT='AUTOLAB_OWNED_COMMAND_PARENT_PID'


def watch_parent():
    value=os.environ.pop(PARENT_ENVIRONMENT,None)
    if value is None:return
    if not value.isdecimal()or int(value)<=1 or os.getppid()!=int(value):
        raise RuntimeError('Owned command parent identity is missing or changed')
    descriptor=os.pidfd_open(int(value))
    def watch():
        try:
            poll=select.poll();poll.register(descriptor,select.POLLIN);poll.poll();os.kill(os.getpid(),signal.SIGINT)
        finally:os.close(descriptor)
    thread=threading.Thread(target=watch,name='owned-command-parent-watch',daemon=True);thread.start()


def run_owned(command,output,*,cwd,lease):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    record=dict(status='starting',coordinator_pid=os.getpid(),command=list(command),started_utc=datetime.now(timezone.utc).isoformat(),gpu_lease=lease.metadata())
    def save():
        temporary=output/'owner.tmp';temporary.write_text(json.dumps(record,indent=2)+'\n');temporary.replace(output/'owner.json')
    save();process=None;stop_at=None;handlers={}
    def stop(signum,_frame):
        nonlocal stop_at
        record['interruption_signal']=signum;stop_at=time.monotonic();save()
        if process is not None and process.poll()is None:os.killpg(process.pid,signum)
    try:
        for sig in(signal.SIGINT,signal.SIGTERM):handlers[sig]=signal.signal(sig,stop)
        with(output/'stdout-stderr.log').open('w')as log:
            process=subprocess.Popen(list(command),cwd=cwd,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                start_new_session=True,**lease.child_options({**os.environ,PARENT_ENVIRONMENT:str(os.getpid()),'PYTHONFAULTHANDLER':'1'}))
            record.update(status='running',owned_pid=process.pid)
            try:record['owned_start_ticks']=int(Path(f'/proc/{process.pid}/stat').read_text().rsplit(')',1)[1].split()[19])
            except OSError:record['owned_start_ticks']=None
            save()
            while True:
                try:code=process.wait(timeout=.2);break
                except subprocess.TimeoutExpired:
                    if stop_at is not None and time.monotonic()-stop_at>10:
                        os.killpg(process.pid,signal.SIGKILL);record['forced_kill']=True
            record.update(status='exited',returncode=code,termination_signal=-code if code<0 else None,stopped=True)
    except BaseException as exc:
        record.update(status='failed',error=repr(exc))
        if process is not None and process.poll()is None:
            os.killpg(process.pid,signal.SIGTERM)
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
        if process is not None:record.update(returncode=process.returncode,stopped=process.poll()is not None)
        raise
    finally:
        record['finished_utc']=datetime.now(timezone.utc).isoformat();save()
        for sig,handler in handlers.items():signal.signal(sig,handler)
    return record
