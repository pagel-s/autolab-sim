"""Own, freeze, execute and independently qualify a heterogeneous native scene.

Captures actual child exit status, including a failed startup without a simulator
qualification. This is scene/body initialization, not complete lab execution.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_worlds import freeze_bundle
from labenv.gpu_lease import GpuLease,watch_owning_parent
from scripts.audit_room_world_scene import audit


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False);folder=output/'session';folder.mkdir()
    bundle=freeze_bundle(a.bundle,folder/'frozen-worlds');physical=folder/'physical'
    sources=[Path(__file__),ROOT/'labenv/room_worlds.py',ROOT/'labenv/gpu_lease.py',ROOT/'scripts/audit_room_world_scene.py']
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    report=dict(status='waiting_for_gpu_lease',profile='room_worlds_scene',scope=__doc__,coordinator_pid=os.getpid(),
        started_utc=datetime.now(timezone.utc).isoformat(),source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources})
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    def interrupted(*_):raise KeyboardInterrupt('Owned heterogeneous scene interrupted')
    signal.signal(signal.SIGTERM,interrupted);signal.signal(signal.SIGINT,interrupted);watch_owning_parent()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True);process=None
    try:
        save();lease.acquire()
        command=[str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'),'-u',str(ROOT/'scripts/qualify_native_labs.py'),
            '--num-envs',str(len(bundle['templates'])),'--stage','scene','--start-docked','--cameras','--process-provider','spatial',
            '--world-bundle',str(folder/'frozen-worlds/worlds.json'),'--output',str(physical)]
        with (output/'native.log').open('w') as log:
            process=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                **lease.child_options({**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes','PYTHONFAULTHANDLER':'1'}))
            report.update(status='running',owned_pid=process.pid,command=command,gpu_lease=lease.metadata());save()
            code=process.wait();report['native_returncode']=code;save()
        if code!=0 or not (physical/'qualification.json').exists():raise RuntimeError('Owned native scene exited without successful qualification')
        result=audit(physical,folder/'frozen-worlds/worlds.json',output/'scene-audit')
        report.update(status=result['status'],checks_passed=sum(c['passed'] for c in result['checks']),checks=len(result['checks']),workflow_qualified=False)
        if result['status']!='passed':raise RuntimeError('Independent per-world body/geometry assignment audit failed')
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:
        if process is not None:
            if process.poll()is None:
                os.killpg(process.pid,signal.SIGINT)
                try:process.wait(timeout=30)
                except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=10)
            report['shutdown']=dict(pid=process.pid,stopped=process.poll()is not None,returncode=process.returncode)
        report['finished_utc']=datetime.now(timezone.utc).isoformat();save();lease.close()
    print('HETEROGENEOUS SCENE',report['status'],report['checks'],flush=True)


if __name__=='__main__':main()
