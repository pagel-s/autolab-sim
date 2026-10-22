"""Operate qualified heterogeneous furnished rooms with independent local agents.

Each world/epoch receives a fresh public-only model context. Reference robot
skills execute the model's chosen device/transfer commands. No scientific repair,
forced acceptance, inference retry or fallback model is supplied.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import watch_owning_parent
from labenv.native_session_client import NativeLabSession
from labenv.owned_local_model import OwnedLocalModel
from labenv.owned_job_dependency import wait_for_owner
from labenv.remote_model import RemoteTextModel
from labenv.room_agent import NativeRoomScientificAgent
from labenv.room_agent_audit import task_outcomes
from labenv.room_worlds import load_bundle
from labenv.room_decision_workspace import PRESENTATIONS
from scripts.run_native_session_agents import CHECKPOINTS


def qualified_bundle(bundle_path,qualification):
    """An old single-epoch/fixture pass cannot authorize a full-room actor run."""
    bundle=load_bundle(bundle_path);qualification=Path(qualification).resolve()
    audit=json.loads((qualification/'room-episode-audit.json').read_text())
    physical=json.loads((qualification/'session/physical/qualification.json').read_text())
    if (audit.get('execution_integrity_passed')is not True or not audit.get('checks') or not all(c['passed'] for c in audit['checks'])
            or audit.get('scientific_valid_episodes')!=7 or audit.get('scientific_invalid_episodes')!=0 or audit.get('scientific_unscored_episodes')!=1
            or physical.get('num_envs')!=4 or physical.get('episodes_per_world')!=2 or physical.get('requested_stage')!='workflow'):
        raise ValueError('Passed four-room/two-epoch reset qualification required')
    if not audit.get('input_sha256'):raise ValueError('Bound physical qualification inputs required')
    for name,digest in audit['input_sha256'].items():
        p=(qualification/name).resolve()
        if not p.is_relative_to(qualification) or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Changed physical qualification evidence')
    for name,digest in audit.get('audit_sources_sha256',{}).items():
        p=ROOT/('scripts' if name=='audit_room_world_scene.py' else 'labenv')/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Episode auditor sources changed')
    if not audit.get('audit_sources_sha256',{}).get('room_episode_audit.py'):raise ValueError('Independent room episode auditor required')
    for name,digest in physical.get('source_sha256',{}).items():
        p=ROOT/('scripts' if name in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/name
        if hashlib.sha256(p.read_bytes()).hexdigest()!=digest:raise ValueError('Native runtime sources changed since room qualification')
    prior=load_bundle(qualification/'session/frozen-worlds/worlds.json')
    if bundle['sha256']!=prior['sha256'] or physical.get('physical_cases')is not None:raise ValueError('Exact qualified bundle/default physical cases required')
    return bundle,hashlib.sha256((qualification/'room-episode-audit.json').read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--require-episode-qualification',type=Path,default=ROOT/'reports/native-room-episodes-001')
    p.add_argument('--after-owner-record',type=Path,help='Wait for this exact recorded owner to exit before validating the physical gate')
    p.add_argument('--checkpoint',choices=CHECKPOINTS,default='4b');p.add_argument('--model-port',type=int,default=8790)
    p.add_argument('--episodes-per-world',type=int,default=2);p.add_argument('--command-budget',type=int,default=12)
    p.add_argument('--public-presentation',choices=PRESENTATIONS,default='structured-json-1')
    a=p.parse_args()
    if not 2<=a.episodes_per_world<=64 or not 1<=a.command_budget<=20 or not 1<=a.model_port<=65535:p.error('At least two epochs and valid command/model-port budgets required')
    bundle=load_bundle(a.bundle);count=len(bundle['networks'])
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),ROOT/'scripts/run_native_session_agents.py',ROOT/'scripts/serve_local_quantized_agent.py',*(ROOT/'labenv'/name for name in
        ('room_agent.py','room_agent_audit.py','room_decision_workspace.py','native_agent.py','room_planning.py','remote_model.py','owned_local_model.py','owned_job_dependency.py','model_choice.py'))]
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    model,_,revision=CHECKPOINTS[a.checkpoint]
    report=dict(status='starting',controller='local_model_room',profile='room_episodes',episode_profile='model',stage='workflow',
        num_worlds=count,episodes_per_world=a.episodes_per_world,command_budget=a.command_budget,local_models_only=True,
        model=model,model_revision=revision,coordinator_pid=os.getpid(),bundle_sha256=bundle['sha256'],public_presentation=a.public_presentation,
        inference_scheduling='One shared stateless local model service; separate world/epoch contexts and serialized inference. Native physics is batched.',
        source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},scope=__doc__)
    def save():
        t=output/'qualification.tmp';t.write_text(json.dumps(report,indent=2)+'\n');t.replace(output/'qualification.json')
    def interrupted(signum,_frame):report['interruption_signal']=signum;raise KeyboardInterrupt('Owned independent room agents interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent();save()
    session=None
    started=time.monotonic()
    try:
        if a.after_owner_record:
            report['status']='waiting_for_dependency';save()
            def observed(value):report['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observed)
        report['status']='validating_physical_gate';save()
        bundle,gate_digest=qualified_bundle(a.bundle,a.require_episode_qualification)
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('Room-agent sources changed while waiting for qualification')
        gate_bytes=(a.require_episode_qualification/'room-episode-audit.json').read_bytes()
        if hashlib.sha256(gate_bytes).hexdigest()!=gate_digest:raise RuntimeError('Physical gate changed before freeze')
        (output/'frozen-qualification-gate.json').write_bytes(gate_bytes);report['qualification_gate_sha256']=gate_digest;save()
        session=NativeLabSession(output/'session',num_worlds=count,episodes_per_world=a.episodes_per_world,command_budget=a.command_budget,
            stage='workflow',port=0,cameras=True,process_provider='spatial',world_bundle=a.bundle)
        report['status']='starting_native_session';save()
        session.start()
        # Recheck the physical gate after waiting for GPU ownership, before any
        # model decision. Source/scene changes cannot silently authorize actors.
        _,fresh_digest=qualified_bundle(a.bundle,a.require_episode_qualification)
        if fresh_digest!=gate_digest:raise RuntimeError('Physical episode qualification changed while queued')
        report['status']='loading_local_model';save()
        with OwnedLocalModel(output/'model',session.lease,checkpoint=a.checkpoint,port=a.model_port) as owned:
            report.update(status='running',owned_model_pid=owned.process.pid);save()
            def policy(world):
                client=session.client(world,timeout=1800.);terminals=[]
                for epoch in range(a.episodes_per_world):
                    agent=NativeRoomScientificAgent(RemoteTextModel(f'http://127.0.0.1:{a.model_port}/v1',model,key_environment='AUTOLAB_LOCAL_NO_KEY'),
                        revision,world,output/f'agent-world-{world}-epoch-{epoch}.json',network=bundle['networks'][world],max_actions=a.command_budget,presentation=a.public_presentation)
                    observation,info=client.reset()
                    if info['epoch']!=epoch:raise RuntimeError('Wrong independent model epoch')
                    while True:
                        try:command=agent.act(observation)
                        except Exception:
                            terminals.append(client.abort('policy_error'));break
                        observation,_,terminated,truncated,info=client.step(command)
                        if terminated or truncated:terminals.append(info['terminal_evaluation']);break
                return dict(world=world,episodes=terminals)
            with ThreadPoolExecutor(max_workers=count) as pool:
                futures=[pool.submit(policy,i) for i in range(count)]
                try:report['controllers']=[f.result() for f in futures]
                except BaseException:
                    for process in (session.process,owned.process):
                        if process.poll()is None:os.killpg(process.pid,signal.SIGINT)
                    raise
            session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:
        if session is not None:session.close()
        report.update(seconds=time.monotonic()-started,shutdown=session.report.get('shutdown') if session else None);save()
    physical=json.loads((output/'session/physical/qualification.json').read_text());report['task_outcomes']=task_outcomes(physical);save()
    if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):
        report.update(status='failed',error='Room-agent sources changed during execution');save();raise RuntimeError(report['error'])
    from labenv.room_agent_audit import write_audit
    result=write_audit(output);print('ROOM AGENTS',result['status'],result['task_valid_episodes'],'task-valid episodes',flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Independent room model/physics audit failed')


if __name__=='__main__':main()
