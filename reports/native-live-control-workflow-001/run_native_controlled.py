"""Independent public-only reference controllers for native mobile laboratories.

Each CPU thread sees only its world's released observations and selects one
command at a time. This qualifies the live control interface, not LLM autonomy,
learned control, arbitrary resets or a Gym/Arena adapter.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor,as_completed
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.request import Request,urlopen
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.native_experiment_audit import audit


def decide(observation):
    actions=[c['action'] for c in observation['commands']]
    if not actions:return dict(action='weigh')
    if actions[-1]=='weigh' and 'inspect_support' not in actions:return dict(action='inspect_support')
    if actions[-1]=='inspect_support':
        sensor=[o for o in observation['observations'] if o['type']=='external_support_sensor'][-1]
        if sensor['force_N']>.001:return dict(action='withdraw_support')
    if actions[-1]=='withdraw_support':return dict(action='weigh')
    if 'elastic_test' not in actions:return dict(action='elastic_test',force_N=-10.*(observation['id']+1))
    return dict(action='accept_result')


def control_world(endpoint,world,output,process,deadline):
    trace=[];seen=None
    def fetch(path,body=None):
        request=Request(endpoint+path,data=json.dumps(body).encode() if body is not None else None,
            headers={'Content-Type':'application/json'})
        with urlopen(request,timeout=5) as response:return json.load(response)
    while time.monotonic()<deadline:
        if process.poll() is not None:raise RuntimeError('Native worker exited before terminal command submission')
        try:observation=fetch('/world/'+str(world))
        except OSError:time.sleep(.2);continue
        if observation['status']=='closed':raise RuntimeError('Native control channel closed')
        if observation['status']!='awaiting_action' or observation['revision']==seen:time.sleep(.1);continue
        # Distinct reference controllers run at independent wall-clock cadences.
        time.sleep(.03*world)
        command=decide(observation);response=fetch('/action',dict(world=world,revision=observation['revision'],command=command))
        trace.append(dict(observation=observation,command=command,response=response))
        (output/f'controller-world-{world}.json').write_text(json.dumps(dict(controller='public-only adaptive reference; not LLM',world=world,calls=trace),indent=2)+'\n')
        seen=observation['revision']
        if command['action']=='accept_result':return dict(world=world,terminal_command_submitted=True,commands=len(trace))
    raise TimeoutError('Public controller wall-clock budget exhausted')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--num-envs',type=int,default=4)
    parser.add_argument('--stage',choices=('balance','workflow'),default='workflow')
    parser.add_argument('--physical-cases',type=Path,help='Declared frozen per-world fixture variations; never supplied to the controllers')
    parser.add_argument('--port',type=int,default=8794);parser.add_argument('--cameras',action='store_true')
    a=parser.parse_args();a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=False)
    if not 1<=a.num_envs<=16:parser.error('num-envs must be 1..16')
    sources=[Path(__file__),ROOT/'labenv/native_experiment_audit.py',ROOT/'labenv/native_numeric_audit.py',ROOT/'labenv/native_scientific_plan.py']
    report=dict(status='running',scope=__doc__,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    for p in sources:(a.output/p.name).write_bytes(p.read_bytes())
    if a.physical_cases:
        raw=a.physical_cases.read_bytes()
        from labenv.native_scientific_plan import validate_physical_cases
        validate_physical_cases(json.loads(raw),a.num_envs)
        (a.output/'frozen-physical-cases.json').write_bytes(raw)
        report['physical_cases_sha256']=hashlib.sha256(raw).hexdigest()
    def save():(a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True);process=None
    def interrupt(signum,frame):raise KeyboardInterrupt('Owned native controller qualification interrupted')
    signal.signal(signal.SIGTERM,interrupt)
    try:
        save();lease.acquire()
        command=[str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'),str(ROOT/'scripts/qualify_native_labs.py'),
            '--num-envs',str(a.num_envs),'--stage',a.stage,'--start-docked','--control-port',str(a.port),'--output',str(a.output/'physical')]
        if a.cameras:command+=['--cameras']
        if a.physical_cases:command+=['--physical-cases',str(a.output/'frozen-physical-cases.json')]
        with (a.output/'physical.log').open('w') as log:
            process=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                **lease.child_options({**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'}))
            report['owned_pid']=process.pid;save()
            deadline=time.monotonic()+3600
            with ThreadPoolExecutor(max_workers=a.num_envs) as pool:
                futures=[pool.submit(control_world,f'http://127.0.0.1:{a.port}',i,a.output,process,deadline) for i in range(a.num_envs)]
                try:report['controllers']=[f.result() for f in as_completed(futures)];save()
                except BaseException:
                    if process.poll() is None:os.killpg(process.pid,signal.SIGINT)
                    raise
            process.wait(timeout=max(1,deadline-time.monotonic()))
        raw=(a.output/'physical/qualification.json').read_bytes();physical=json.loads(raw)
        assessed=audit(physical);assessed['qualification_sha256']=hashlib.sha256(raw).hexdigest()
        assessed['audit_source_sha256']=report['source_sha256']['native_experiment_audit.py']
        (a.output/'physical/experiment-audit.json').write_text(json.dumps(assessed,indent=2)+'\n')
        report.update(status='passed' if process.returncode==0 and assessed['status']=='passed' else 'failed',
            native_returncode=process.returncode,audit=assessed)
        if report['status']!='passed':raise RuntimeError('Native public control qualification failed its independent physical/scientific audit')
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:
        if process is not None and process.poll() is None:
            os.killpg(process.pid,signal.SIGINT)
            try:process.wait(timeout=30)
            except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
        lease.close();save()


if __name__=='__main__':main()
