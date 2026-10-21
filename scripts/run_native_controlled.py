"""Independent public-only controllers for native mobile laboratories.

Each CPU thread sees only its world's released observations and selects one
command at a time. --controller model owns a pinned local NF4 model alongside
the simulator, with separate contexts, disclosed grammar and costed explanations.
Results require independent audits; no learned manipulation, arbitrary reset,
comparative rehearsal benefit or Gym/Arena compatibility is assumed.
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
from urllib.error import HTTPError
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.native_experiment_audit import audit
from labenv.native_agent import NativeScientificAgent
from labenv.remote_model import RemoteTextModel
from labenv.native_visual_agent import NativeVisualScientificAgent


def assert_unused_port(port):
    import socket
    with socket.socket() as probe:
        # Recently closed HTTP connections can remain in TIME_WAIT. Reuse does
        # not permit binding over a live listener (SO_REUSEPORT is not enabled).
        probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1)
        probe.bind(('127.0.0.1',port))


def decide(observation):
    actions=[c['action'] for c in observation['commands']]
    masses=[k for k,o in enumerate(observation['observations']) if o['type']=='balance' and o['revision']==actions.count('withdraw_support')]
    refusals=[k for k,o in enumerate(observation['observations']) if o['type']=='measurement_refused']
    current_mass=bool(masses) and (not refusals or masses[-1]>refusals[-1])
    if not actions:return dict(action='weigh')
    if actions[-1]=='weigh' and not current_mass:return dict(action='inspect_support')
    if actions[-1]=='weigh' and 'inspect_support' not in actions:return dict(action='inspect_support')
    if actions[-1]=='inspect_support':
        sensor=[o for o in observation['observations'] if o['type']=='external_support_sensor'][-1]
        if sensor['force_N']>.001:return dict(action='withdraw_support')
        if not current_mass:return dict(action='weigh')
    if actions[-1]=='withdraw_support':return dict(action='weigh')
    if 'elastic_test' not in actions:return dict(action='elastic_test',force_N=-10.*(observation['id']+1))
    return dict(action='accept_result')


def control_world(endpoint,world,output,process,deadline,policy=None):
    trace=[];seen=None
    def fetch(path,body=None):
        request=Request(endpoint+path,data=json.dumps(body).encode() if body is not None else None,
            headers={'Content-Type':'application/json'})
        try:
            with urlopen(request,timeout=5) as response:return json.load(response)
        except HTTPError as error:
            body=error.read(4096).decode(errors='replace');error.close()
            raise RuntimeError('Native control rejected request: '+body) from error
    while time.monotonic()<deadline:
        if process.poll() is not None:raise RuntimeError('Native worker exited before terminal command submission')
        try:observation=fetch('/world/'+str(world))
        except OSError:time.sleep(.2);continue
        if observation['status']=='closed':raise RuntimeError('Native control channel closed')
        if observation['status']!='awaiting_action' or observation['revision']==seen:time.sleep(.1);continue
        # Distinct reference controllers run at independent wall-clock cadences.
        time.sleep(.03*world)
        command=decide(observation) if policy is None else policy.act(observation)
        response=fetch('/action',dict(world=world,revision=observation['revision'],command=command))
        trace.append(dict(observation=observation,command=command,response=response))
        (output/f'controller-world-{world}.json').write_text(json.dumps(dict(controller='public-only adaptive reference; not LLM' if policy is None else 'actual live model; independent context',world=world,calls=trace),indent=2)+'\n')
        seen=observation['revision']
        if command['action']=='accept_result':return dict(world=world,terminal_command_submitted=True,commands=len(trace))
    raise TimeoutError('Public controller wall-clock budget exhausted')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);parser.add_argument('--num-envs',type=int,default=4)
    parser.add_argument('--stage',choices=('balance','workflow'),default='workflow')
    parser.add_argument('--physical-cases',type=Path,help='Declared frozen per-world fixture variations; never supplied to the controllers')
    parser.add_argument('--controller',choices=('reference','model','cosmos'),default='reference')
    parser.add_argument('--visual-description',action='store_true',help='Cosmos first describes only its current images, then selects an action using that public description and readings')
    parser.add_argument('--model-path',type=Path)
    parser.add_argument('--model');parser.add_argument('--model-revision')
    parser.add_argument('--model-port',type=int,default=8790)
    parser.add_argument('--model-endpoint',help='Explicit external OpenAI-compatible text endpoint; uses AUTOLAB_AGENT_API_KEY and does not start a local model')
    parser.add_argument('--thinking',action='store_true',help='Enable bounded reasoning for the explicit text checkpoint; changes the declared decision budget')
    parser.add_argument('--thought-token-cap',type=int,default=768)
    parser.add_argument('--port',type=int,default=8794);parser.add_argument('--cameras',action='store_true')
    a=parser.parse_args();a.output=a.output.resolve()
    if not 1<=a.num_envs<=16:parser.error('num-envs must be 1..16')
    if not 0<=a.thought_token_cap<=1024:parser.error('thought-token-cap must be 0..1024')
    if a.visual_description and a.controller!='cosmos':parser.error('visual-description requires controller=cosmos')
    if a.model_endpoint:
        endpoint=urlparse(a.model_endpoint)
        if a.controller!='model' or not a.model or not a.model_revision or a.thinking:parser.error('External endpoint requires controller=model, explicit model/revision labels and no local thinking flag')
        if endpoint.scheme not in ('http','https') or not endpoint.hostname or endpoint.username or endpoint.password or endpoint.query:
            parser.error('Use a credential-free HTTP(S) endpoint; keep keys in AUTOLAB_AGENT_API_KEY')
    if a.controller=='cosmos':
        checkpoint=json.loads((ROOT/'reports/cosmos-native-checkpoint.json').read_text())
        a.model_path=a.model_path or ROOT/checkpoint['path'];a.model=a.model or checkpoint['model'];a.model_revision=a.model_revision or checkpoint['revision']
        if not a.cameras:parser.error('Cosmos requires actual camera observations')
    else:
        a.model_path=a.model_path or ROOT/'.cache/models/models--Qwen--Qwen3-4B-Instruct-2507/snapshots/cdbee75f17c01a7cc42f958dc650907174af0554'
        a.model=a.model or 'qwen3-4b-instruct-nf4';a.model_revision=a.model_revision or 'cdbee75f17c01a7cc42f958dc650907174af0554'
    case_raw=None
    if a.physical_cases:
        from labenv.native_scientific_plan import validate_physical_cases
        try:
            case_raw=a.physical_cases.read_bytes()
            validate_physical_cases(json.loads(case_raw),a.num_envs)
        except (OSError,ValueError) as exc:parser.error('Invalid physical cases: '+str(exc))
    # Invalid launch arguments must not consume an output identity or leave a
    # directory that resembles a queued/running physical experiment.
    a.output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),ROOT/'labenv/native_experiment_audit.py',ROOT/'labenv/native_numeric_audit.py',ROOT/'labenv/native_scientific_plan.py',
        ROOT/'labenv/native_agent.py',ROOT/'labenv/native_visual_agent.py',ROOT/'labenv/remote_model.py',ROOT/'labenv/model_choice.py',ROOT/'labenv/gpu_lease.py',ROOT/'labenv/cosmos_prompt.py']
    report=dict(status='waiting_for_gpu_lease',scope=__doc__,controller=a.controller,visual_description=a.visual_description,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    for p in sources:(a.output/p.name).write_bytes(p.read_bytes())
    if a.physical_cases:
        (a.output/'frozen-physical-cases.json').write_bytes(case_raw)
        report['physical_cases_sha256']=hashlib.sha256(case_raw).hexdigest()
    def save():(a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True);process=None;model_process=None;model_log=None
    def interrupt(signum,frame):raise KeyboardInterrupt('Owned native controller qualification interrupted')
    signal.signal(signal.SIGTERM,interrupt)
    try:
        save();lease.acquire();report.update(status='running',gpu_lease=lease.metadata());save()
        policies=[None]*a.num_envs
        if a.model_endpoint:
            report.update(external_model_endpoint=a.model_endpoint,model=a.model,model_revision=a.model_revision,model_revision_verified=False,
                deployment_scope='Operator-declared external model. HTTP responses are recorded; checkpoint weights are not inspected or claimed locally pinned.')
            policies=[NativeScientificAgent(RemoteTextModel(a.model_endpoint,a.model),a.model_revision,i,a.output/f'agent-world-{i}.json') for i in range(a.num_envs)]
            save()
        elif a.controller in ('model','cosmos'):
            from scripts.qualify_parallel_facilities import gpu_memory
            assert_unused_port(a.model_port)
            report['initial_gpu_memory']=gpu_memory()
            if report['initial_gpu_memory']['free_mib']<13000:raise RuntimeError('Compound local-model/native-simulator job requires 13 GiB initial headroom')
            service_script='serve_native_visual_agent.py' if a.controller=='cosmos' else 'serve_local_quantized_agent.py'
            model_command=[str(ROOT/'.venv-cosmos3/bin/python'),str(ROOT/'scripts'/service_script),
                '--model-path',str(a.model_path),'--model-id',a.model,'--revision',a.model_revision,
                '--port',str(a.model_port),'--output',str(a.output/'model')]
            if a.controller=='cosmos':model_command+=['--thinking','on','--thought-token-cap','768','--decoding','sampled']
            elif a.thinking:model_command+=['--thinking','--thought-token-cap',str(a.thought_token_cap),'--max-output-tokens','2048']
            model_log=(a.output/'model.log').open('w')
            model_process=subprocess.Popen(model_command,cwd=ROOT,stdout=model_log,stderr=subprocess.STDOUT,
                start_new_session=True,**lease.child_options())
            report.update(owned_model_pid=model_process.pid,model_command=model_command,model=a.model,model_revision=a.model_revision,
                compound_gpu_scope='One owning campaign intentionally runs its own local model and native simulator concurrently under the same inherited kernel lease; foreign GPU jobs remain excluded')
            save();ready_deadline=time.monotonic()+240
            while True:
                if model_process.poll() is not None:raise RuntimeError('Owned live model exited before readiness')
                try:
                    with urlopen(f'http://127.0.0.1:{a.model_port}/health',timeout=2) as response:health=json.load(response)
                    if health.get('model')!=a.model or health.get('revision')!=a.model_revision:raise RuntimeError('Wrong pinned model service')
                    if health.get('status')=='ready':break
                except OSError:pass
                if time.monotonic()>ready_deadline:raise TimeoutError('Owned live model startup timed out')
                time.sleep(.5)
            report['model_health']=health;save()
            policies=[(NativeVisualScientificAgent if a.controller=='cosmos' else NativeScientificAgent)(
                RemoteTextModel(f'http://127.0.0.1:{a.model_port}/v1',a.model,key_environment='AUTOLAB_LOCAL_NO_KEY',temperature=.6 if a.controller=='cosmos' else 0),
                a.model_revision,i,a.output/f'agent-world-{i}.json',
                **(dict(camera_endpoint=f'http://127.0.0.1:{a.port}',describe=a.visual_description) if a.controller=='cosmos' else dict(explain=not a.thinking,choice_token_cap=1536 if a.thinking else 64))) for i in range(a.num_envs)]
        command=[str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'),str(ROOT/'scripts/qualify_native_labs.py'),
            '--num-envs',str(a.num_envs),'--stage',a.stage,'--start-docked','--control-port',str(a.port),'--output',str(a.output/'physical')]
        if a.cameras:command+=['--cameras']
        if a.controller=='cosmos':command+=['--diagnostic-views']
        if a.physical_cases:command+=['--physical-cases',str(a.output/'frozen-physical-cases.json')]
        with (a.output/'physical.log').open('w') as log:
            process=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,
                **lease.child_options({**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'}))
            report['owned_pid']=process.pid;save()
            deadline=time.monotonic()+3600
            with ThreadPoolExecutor(max_workers=a.num_envs) as pool:
                futures=[pool.submit(control_world,f'http://127.0.0.1:{a.port}',i,a.output,process,deadline,policies[i]) for i in range(a.num_envs)]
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
        if model_process is not None:
            if model_process.poll() is None:
                os.killpg(model_process.pid,signal.SIGINT)
                try:model_process.wait(timeout=20)
                except subprocess.TimeoutExpired:os.killpg(model_process.pid,signal.SIGKILL);model_process.wait(timeout=5)
            report['owned_model_shutdown']=dict(pid=model_process.pid,stopped=model_process.poll() is not None,returncode=model_process.returncode)
        if model_log is not None:model_log.close()
        lease.close();save()


if __name__=='__main__':main()
