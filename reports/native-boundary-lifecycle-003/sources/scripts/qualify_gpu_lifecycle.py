"""Real native GPU parent-death/lease/cleanup qualification; not workflow success."""
import argparse
import hashlib
import json
import os
import select
import subprocess
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease


def controller(out):
    with GpuLease(ROOT/'reports/.lab-gpu-owner.lock') as lease:
        command=[str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'),str(ROOT/'scripts/qualify_native_labs.py'),
                 '--stage','workflow','--start-docked','--num-envs','2','--output',str(out/'worker')]
        with (out/'native.log').open('w') as log:
            child=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                **lease.child_options({**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'}))
            (out/'worker-process.json').write_text(json.dumps(dict(pid=child.pid,command=command,lease=lease.metadata()),indent=2)+'\n')
            deadline=time.monotonic()+180
            while child.poll() is None and time.monotonic()<deadline:
                try:progress=json.loads((out/'worker/progress.json').read_text())
                except (OSError,ValueError):progress={}
                if progress.get('steps',0)>=720:
                    (out/'controller-exit.json').write_text(json.dumps(dict(reason='Deliberate owning coordinator exit after native physics advanced',steps=progress['steps'],pid=os.getpid()),indent=2)+'\n')
                    os._exit(0)  # Deliberately skip finally to test descriptor inheritance.
                time.sleep(.1)
            if child.poll() is None:child.terminate();child.wait(timeout=30)
            raise RuntimeError('Native worker did not reach the declared interruption point')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--controller',action='store_true',help=argparse.SUPPRESS);a=p.parse_args();out=a.output.resolve()
    if a.controller:return controller(out)
    out.mkdir(parents=True,exist_ok=False)
    sources={f.name:f.read_bytes() for f in (Path(__file__),ROOT/'labenv/gpu_lease.py')}
    for name,raw in sources.items():(out/name).write_bytes(raw)
    report=dict(status='running',scope=__doc__,checks=[],source_sha256={k:hashlib.sha256(v).hexdigest() for k,v in sources.items()})
    def save():(out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    save()
    with (out/'controller.log').open('w') as log:
        owner=subprocess.Popen([sys.executable,str(Path(__file__).resolve()),'--controller','--output',str(out)],
                               cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    try:
        # The coordinator may queue behind an existing qualified GPU owner.
        # This harness remains detached and observes a concrete child handle.
        while owner.poll() is None:
            process_file=out/'worker-process.json'
            if process_file.exists() and 'worker_pid' not in report:
                process=json.loads(process_file.read_text());report['worker_pid']=process['pid'];save()
            time.sleep(.2)
        if owner.returncode!=0:raise RuntimeError('Owning coordinator did not reach its deliberate exit')
        process=json.loads((out/'worker-process.json').read_text());pid=process['pid']
        try:descriptor=os.pidfd_open(pid)
        except ProcessLookupError:descriptor=None
        if descriptor is not None:
            poll=select.poll();poll.register(descriptor,select.POLLIN)
            if not poll.poll(30000):raise RuntimeError('Native GPU worker survived owning-parent death')
            os.close(descriptor)
        raw=(out/'worker/qualification.json').read_bytes();r=json.loads(raw)
        checks=[dict(name='physics_advanced_before_fault',passed=json.loads((out/'controller-exit.json').read_text())['steps']>=720 and r.get('gpu_dynamics_enabled') is True and r.get('num_envs')==2),
            dict(name='child_inherited_kernel_lease',passed=r.get('gpu_lease',{}).get('inherited') is True),
            dict(name='parent_death_cancelled_native_loop',passed=r.get('status')=='failed' and r.get('cancellation_reason')=='owning_parent_exited'),
            dict(name='failure_path_sources_preserved',passed=bool(r.get('source_sha256')) and all((out/'worker'/name).exists() and hashlib.sha256((out/'worker'/name).read_bytes()).hexdigest()==sha for name,sha in r.get('source_sha256',{}).items()))]
        probe=GpuLease(ROOT/'reports/.lab-gpu-owner.lock').acquire(blocking=False);probe.close()
        checks.append(dict(name='kernel_lease_released_after_worker_exit',passed=True))
        report.update(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,
            native_qualification_sha256=hashlib.sha256(raw).hexdigest(),native_worker_cancelled=True,
            limitation='One deliberate coordinator failure; does not prove complete-lab success or all OS failure modes')
    except BaseException as exc:
        report.update(status='failed',error=repr(exc));raise
    finally:save()
    print(report['status'],len(report['checks']),'GPU lifecycle checks',flush=True)
    if report['status']!='passed':raise SystemExit(1)


if __name__=='__main__':main()
