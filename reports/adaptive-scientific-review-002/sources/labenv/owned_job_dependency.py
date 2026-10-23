"""Wait for an exact recorded OS process generation, without controlling it.

The process command/start identity and pidfd establish this dependency's state.
No progress/status file establishes liveness or success. Callers independently
validate any scientific prerequisite after the owner exits.
"""
import hashlib
import json
import os
from pathlib import Path
import select

ROOT=Path(__file__).resolve().parents[1]


def wait_for_owner(record_path,*,root=ROOT,on_observation=None):
    root=Path(root).resolve();record_path=Path(record_path).resolve()
    if not record_path.is_relative_to(root/'reports'):raise ValueError('Owned dependency record must remain inside reports')
    raw=record_path.read_bytes();record=json.loads(raw)
    if not isinstance(record,dict):raise ValueError('Recorded dependency object required')
    jobs=record.get('jobs',[])
    if len(jobs)!=1:raise ValueError('One exact recorded dependency owner required')
    job=jobs[0];pid=job.get('pid');ticks=job.get('start_ticks');command=job.get('command')
    if type(pid)is not int or pid<=1 or type(ticks)is not int or ticks<=0 or not isinstance(command,list) or not command or any(not isinstance(v,str) for v in command):
        raise ValueError('Recorded owner PID/start/command identity required')
    def publish(status):
        result=dict(status=status,pid=pid,start_ticks=ticks,record=str(record_path.relative_to(root)),record_sha256=hashlib.sha256(raw).hexdigest(),scientific_success_inferred=False)
        if on_observation:on_observation(result)
        return result
    proc=Path('/proc')/str(pid)
    try:
        actual_ticks=int((proc/'stat').read_text().rsplit(')',1)[1].split()[19])
        actual_command=[v.decode() for v in (proc/'cmdline').read_bytes().split(b'\0') if v]
        if actual_ticks!=ticks:raise ValueError('Dependency PID belongs to a different process generation')
        state=(proc/'stat').read_text().rsplit(')',1)[1].split()[0]
        if state=='Z':return publish('owner_exited')
        if actual_command!=command:raise ValueError('Dependency process command differs from recorded owner')
        if (proc/'cwd').resolve()!=root:raise ValueError('Dependency owner belongs to another workspace')
        descriptor=os.pidfd_open(pid)
    except ProcessLookupError:return publish('owner_not_live_at_inspection')
    except FileNotFoundError:
        if proc.exists():raise
        return publish('owner_not_live_at_inspection')
    try:
        # Opening the pidfd cannot silently attach to a reused generation.
        try:after_ticks=int((proc/'stat').read_text().rsplit(')',1)[1].split()[19])
        except FileNotFoundError:return publish('owner_exited')
        if after_ticks!=ticks:raise ValueError('Dependency generation changed while opening pidfd')
        publish('verified_owner_waiting')
        poll=select.poll();poll.register(descriptor,select.POLLIN)
        while not poll.poll(1000):pass
        return publish('owner_exited')
    finally:os.close(descriptor)
