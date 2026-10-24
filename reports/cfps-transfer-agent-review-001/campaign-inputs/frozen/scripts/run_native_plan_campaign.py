"""Local-model initial planning, optional native rehearsal and separate evaluation.

The model chooses the initial plan and whether to spend its one rehearsal. Only
public development observations reach revision. Every final command is executed
unchanged; refused measurements/acceptance remain ordinary episode outcomes.
Model and simulator use the GPU sequentially. No external endpoint or fallback.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import sys
import time
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.native_plan_session import execute_plan
from labenv.native_scientific_plan import validate_physical_cases
from labenv.remote_model import RemoteTextModel
from scripts.plan_native_experiment import planning_messages,query_plan
from scripts.run_native_session_agents import CHECKPOINTS


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--checkpoint',choices=CHECKPOINTS,default='4b')
    parser.add_argument('--development-cases',type=Path,default=ROOT/'configs/native-session-development-cases.json')
    parser.add_argument('--final-cases',type=Path,default=ROOT/'configs/experiments/native-heldout-fixtures.json')
    parser.add_argument('--development-stage',choices=('balance','workflow'),default='balance')
    parser.add_argument('--final-stage',choices=('balance','workflow'),default='workflow')
    parser.add_argument('--model-port',type=int,default=8790)
    parser.add_argument('--cameras',action='store_true')
    parser.add_argument('--thinking',action='store_true')
    args=parser.parse_args()
    if not 1<=args.model_port<=65535:parser.error('Valid local model port required')
    model,name,revision=CHECKPOINTS[args.checkpoint]
    model_path=ROOT/f'.cache/models/models--Qwen--{name}/snapshots/{revision}'
    if not model_path.is_dir():parser.error('Pinned checkpoint unavailable; no download or fallback')
    cases={}
    for label,path in [('development',args.development_cases),('final',args.final_cases)]:
        cases[label]=json.loads(path.read_text());validate_physical_cases(cases[label],len(cases[label]['cases']))
        if not 1<=len(cases[label]['cases'])<=16:parser.error('Provision 1..16 cases per phase')
        if cases[label]['split']!=('evaluation' if label=='final' else label):parser.error('Explicit development/evaluation splits required')
    if set(c['id'] for c in cases['development']['cases']) & set(c['id'] for c in cases['final']['cases']):parser.error('Separate development and evaluation identities required')
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),ROOT/'labenv/native_plan_session.py',ROOT/'scripts/plan_native_experiment.py',ROOT/'scripts/run_native_session_agents.py',ROOT/'labenv/gpu_lease.py']
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    for label,data in cases.items():(output/f'frozen-{label}-cases.json').write_text(json.dumps(data,indent=2)+'\n')
    report=dict(status='waiting_for_gpu_lease',started_utc=datetime.now(timezone.utc).isoformat(),
        coordinator_pid=os.getpid(),model=model,model_revision=revision,local_models_only=True,
        initial_proposal_model_authored=True,development_stage=args.development_stage,final_stage=args.final_stage,
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},phases=[],owned_model_shutdowns=[],
        thinking=args.thinking,scope=__doc__)
    def save():
        temp=output/'campaign.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'campaign.json')
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned native plan campaign interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
    def start_phase(name):
        phase=dict(name=name,started_utc=datetime.now(timezone.utc).isoformat());report['phases'].append(phase);save();return phase
    def end_phase(phase):phase.update(status='completed',finished_utc=datetime.now(timezone.utc).isoformat());save()
    def plan(phase_name,public=None,previous=None):
        phase=start_phase(phase_name);folder=output/phase_name;folder.mkdir()
        messages=planning_messages(public,previous)
        (folder/'messages.json').write_text(json.dumps(messages,indent=2)+'\n')
        source_paths=[ROOT/'scripts/plan_native_experiment.py',ROOT/'labenv/native_scientific_plan.py',ROOT/'labenv/remote_model.py']
        for source in source_paths:(folder/source.name).write_bytes(source.read_bytes())
        planning=dict(status='requesting',model=model,model_revision=revision,review_rounds=0,
            source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source_paths})
        def record(calls):
            planning['calls']=calls;(folder/'planning.json').write_text(json.dumps(planning,indent=2)+'\n')
        # Refuse a preexisting listener; never silently use another service.
        with socket.socket() as probe:
            probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);probe.bind(('127.0.0.1',args.model_port))
        command=[str(ROOT/'.venv-cosmos3/bin/python'),str(ROOT/'scripts/serve_local_quantized_agent.py'),
            '--model-path',str(model_path),'--model-id',model,'--revision',revision,
            '--port',str(args.model_port),'--output',str(output/(phase_name+'-model')),'--max-output-tokens','2048']
        if args.thinking:command+=['--thinking','--thought-token-cap','512']
        process=None
        with (output/(phase_name+'-model.log')).open('w') as log:
            try:
                process=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,**lease.child_options())
                phase.update(owned_model_pid=process.pid,model_command=command);save()
                deadline=time.monotonic()+240
                while True:
                    if process.poll() is not None:raise RuntimeError('Owned local model exited before readiness')
                    try:
                        with urlopen(f'http://127.0.0.1:{args.model_port}/health',timeout=2) as response:health=json.load(response)
                        if health.get('model')!=model or health.get('revision')!=revision:raise RuntimeError('Local checkpoint identity mismatch')
                        if health.get('status')=='ready':break
                    except OSError:pass
                    if time.monotonic()>deadline:raise TimeoutError('Local model startup deadline')
                    time.sleep(.1)
                decision,calls=query_plan(RemoteTextModel(f'http://127.0.0.1:{args.model_port}/v1',model,key_environment='AUTOLAB_LOCAL_NO_KEY'),messages,max_tokens=2048,on_call=record)
                if public is not None and decision['request_rehearsal']:raise ValueError('Rehearsal credit exhausted')
                planning.update(status='planned',decision=decision)
                record(calls)
                (folder/'plan.json').write_text(json.dumps(decision['plan'],indent=2)+'\n')
            except BaseException as exc:
                planning.update(status='failed',error=repr(exc));(folder/'planning.json').write_text(json.dumps(planning,indent=2)+'\n');raise
            finally:
                if process is not None:
                    if process.poll() is None:
                        os.killpg(process.pid,signal.SIGINT)
                        try:process.wait(timeout=20)
                        except subprocess.TimeoutExpired:os.killpg(process.pid,signal.SIGKILL);process.wait(timeout=5)
                    report['owned_model_shutdowns'].append(dict(pid=process.pid,stopped=process.poll() is not None,returncode=process.returncode));save()
        end_phase(phase);return decision
    def physical(name,chosen,split,stage):
        phase=start_phase(name)
        result=execute_plan(output/name,chosen,output/f'frozen-{split}-cases.json',stage=stage,cameras=args.cameras)
        phase['audit_summary']={k:result[k] for k in ('status','scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')}
        end_phase(phase);return result
    try:
        save();lease.acquire();report.update(status='running',gpu_lease=lease.metadata());save()
        initial=plan('initial-planning');chosen=initial['plan'];report['rehearsal_requested']=initial['request_rehearsal'];save()
        if initial['request_rehearsal']:
            physical('development-rehearsal',chosen,'development',args.development_stage)
            public=json.loads((output/'development-rehearsal/public-observations.json').read_text())
            chosen=plan('revised-planning',public,chosen)['plan']
        final=physical('final-execution',chosen,'final',args.final_stage)
        report.update(status='completed',procedure_changed=initial['plan']!=chosen,
            final_summary={k:final[k] for k in ('status','scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes')})
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:
        report['finished_utc']=datetime.now(timezone.utc).isoformat();save();lease.close()
    from labenv.native_plan_campaign_audit import write_audit
    result=write_audit(output)
    print('NATIVE PLAN CAMPAIGN',result['status'],str(output),flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Independent plan campaign audit failed')


if __name__=='__main__':main()
