"""Launch a fresh owned native published-source qualification in this checkout.

Returns after source admission and real process-generation capture. It starts no
model, bypasses no owner/GPU lease, and makes no physical qualification claim.
Use the existing owner124 output instead of launching a duplicate casually.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1]
ENTRY='integrations/arena/qualify_native_source_workflow_v1.py'
_DETACHED_OWNERS=[]


def reap_finished_launches():
    """Reap only this launcher's completed direct children; never stop a job."""
    _DETACHED_OWNERS[:]=[process for process in _DETACHED_OWNERS if process.poll()is None]


def save(path,value):
    temporary=Path(path).with_suffix('.tmp')
    temporary.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    temporary.replace(path)


def observe(pid,expected_command,root,*,parent=None):
    proc=Path('/proc')/str(pid)
    before=(proc/'stat').read_text();command=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
    cwd=str((proc/'cwd').resolve());after=(proc/'stat').read_text()
    a,b=before.rsplit(')',1)[1].split(),after.rsplit(')',1)[1].split()
    if (a[19]!=b[19] or a[0]in('Z','X') or b[0]in('Z','X') or command!=expected_command or cwd!=str(root)
            or (parent is not None and (int(a[1])!=parent or int(b[1])!=parent))):
        raise RuntimeError('Actual owned process generation/command/workspace/parent differs')
    return dict(pid=pid,start_ticks=int(a[19]),command=command,cwd=cwd,
                stat_before=before,stat_after=after,observed_live=True)


def launch(root,output,owner,specimens,qualifications,dependency,*,eula_accepted,startup_timeout_s=30.):
    root=Path(root).resolve()
    if eula_accepted is not True:
        raise ValueError('Explicit NVIDIA EULA acceptance flag is required for this installed runtime')
    if type(startup_timeout_s)not in(int,float) or not 1<=startup_timeout_s<=60:
        raise ValueError('Bounded1..60second source-admission wait required')
    output,owner=Path(output).resolve(),Path(owner).resolve()
    for path in(output,owner):
        if not path.is_relative_to(root/'reports') or path.exists():
            raise ValueError('Two fresh owned report directories inside this checkout are required')
    if output==owner or output.is_relative_to(owner) or owner.is_relative_to(output):
        raise ValueError('Separate nonnested source and owner report directories required')
    specimens,dependency=Path(specimens).resolve(),Path(dependency).resolve()
    qualifications=[Path(p).resolve()for p in qualifications]
    if len(qualifications)!=2 or len(set(qualifications))!=2:
        raise ValueError('Two distinct typed controls/isolation qualification paths required')
    for path in(specimens,dependency,*qualifications):
        if not path.is_relative_to(root/'reports') or not path.is_file():
            raise ValueError('Existing retained source/prerequisite/owner input required')
    child=[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',str(root/ENTRY),
           '--output',str(output),'--specimens',str(specimens)]
    for path in qualifications:child+=['--required-qualification',str(path)]
    child+=['--after-owner-record',str(dependency)]
    command=[str(root/'vendor/IsaacLab/.venv/bin/python'),'-X','faulthandler','-u',
        str(root/'scripts/run_owned_command.py'),'--output',str(owner/'command'),'--',*child]
    owner.mkdir(parents=True,exist_ok=False)
    env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'YES','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
    env.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID',None)
    record=dict(schema_version='native-source-launch-1',status='launching',created_utc=datetime.now(timezone.utc).isoformat(),
        output=str(output),owner=str(owner),source_admission_observed=False,physics_qualified=False,
        launcher_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    save(owner/'launcher.json',record)
    try:
        with(owner/'supervisor.log').open('wb')as stream:
            reap_finished_launches()
            process=subprocess.Popen(command,cwd=root,env=env,stdin=subprocess.DEVNULL,
                stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
            _DETACHED_OWNERS.append(process)
        record['launched_supervisor_pid']=process.pid;save(owner/'launcher.json',record)
        deadline=time.monotonic()+startup_timeout_s
        supervisor=None
        while time.monotonic()<deadline:
            if process.poll()is not None:
                raise RuntimeError('Supervisor exited before source admission; inspect preserved owned logs')
            try:supervisor=observe(process.pid,command,root)
            except (OSError,RuntimeError):time.sleep(.05);continue
            break
        if supervisor is None:
            raise RuntimeError('Real supervisor generation could not be captured; no admission inferred')
        launch_record=dict(jobs=[{k:supervisor[k]for k in('pid','start_ticks','command')}],output=str(output),
            created_utc=record['created_utc'],scope=__doc__,
            environment={k:env[k]for k in('OMNI_KIT_ACCEPT_EULA','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS')})
        save(owner/'launch.json',launch_record)
        while time.monotonic()<deadline:
            owner_file=owner/'command/owner.json'
            if owner_file.is_file()and(output/'admission.json').is_file():
                try:
                    receipt=json.loads(owner_file.read_bytes())
                    admission=json.loads((output/'admission.json').read_bytes())
                except (OSError,json.JSONDecodeError):
                    time.sleep(.1);continue
                if receipt.get('owned_pid'):
                    actual=observe(receipt['owned_pid'],child,root,parent=process.pid)
                    supervisor=observe(process.pid,command,root)
                    if supervisor['start_ticks']!=launch_record['jobs'][0]['start_ticks']:
                        raise RuntimeError('Supervisor generation changed after its launch record was captured')
                    if (actual['start_ticks']!=receipt.get('owned_start_ticks')
                            or receipt.get('status')!='running' or receipt.get('coordinator_pid')!=process.pid
                            or receipt.get('command')!=child):
                        raise RuntimeError('Owned child receipt differs from actual process generation/command/parent')
                    if (admission.get('schema_version')!='native-source-workflow-admission-1'
                            or admission.get('control_mode')!='reference' or admission.get('num_envs')!=2
                            or admission.get('native_source_retrieval_workflow_qualified')is not False):
                        raise RuntimeError('Expected preterminal reference source admission is absent')
                    save(owner/'preterminal-live-generations.json',dict(observed_utc=datetime.now(timezone.utc).isoformat(),
                        supervisor=supervisor,child=actual,child_owner_record=receipt,
                        scope='Actual preterminal host generations/argv/cwd/PPID; no future liveness, physics or scientific success inferred'))
                    record.update(status='source_admitted',source_admission_observed=True,
                        supervisor_pid=supervisor['pid'],supervisor_start_ticks=supervisor['start_ticks'],
                        coordinator_pid=actual['pid'],coordinator_start_ticks=actual['start_ticks'])
                    save(owner/'launcher.json',record)
                    return record
            if process.poll()is not None:
                raise RuntimeError('Supervisor exited before source admission; inspect preserved owned logs')
            time.sleep(.1)
        raise RuntimeError('Source admission not yet observed; launched owner is preserved, do not start a duplicate')
    except BaseException as exc:
        record.update(status='launch_observation_failed',error=repr(exc));save(owner/'launcher.json',record)
        # Preserve any started owner and its exact partial evidence. This CLI
        # never stops a job because a launch-observation deadline elapsed.
        raise


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    p.add_argument('--owner-output',type=Path,required=True)
    p.add_argument('--specimens',type=Path,default=ROOT/'reports/native-recorded-source-preflight-002/specimens.json')
    p.add_argument('--required-qualification',type=Path,action='append')
    p.add_argument('--after-owner-record',type=Path,default=ROOT/'reports/development-owned-qualification-116/launch.json')
    p.add_argument('--nvidia-eula-accepted',action='store_true')
    p.add_argument('--startup-timeout-s',type=float,default=30.)
    a=p.parse_args()
    prerequisites=a.required_qualification or [ROOT/'reports/native-furnished-manager-003/qualification.json',
        ROOT/'reports/native-furnished-manager-isolation-003/qualification.json']
    record=launch(ROOT,a.output,a.owner_output,a.specimens,prerequisites,a.after_owner_record,
                  eula_accepted=a.nvidia_eula_accepted,startup_timeout_s=a.startup_timeout_s)
    print(json.dumps(record,indent=2))
    return 0


if __name__=='__main__':raise SystemExit(main())
