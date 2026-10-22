"""Qualify the actual upstream Arena policy runner over furnished native rooms.

This is an external full-workflow Gym bridge. The native simulator remains an
owned GPU backend; it is not an Arena ManagerBasedRLEnv scene registration.
The launcher does not accept an SDK license or set acceptance variables.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import inspect
import json
import os
from pathlib import Path
import signal
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent
from labenv.native_session_client import NativeLabSession
from labenv.owned_job_dependency import wait_for_owner
from labenv.owned_command import watch_parent
from labenv.room_gym import NativeRoomEnv
from labenv.room_worlds import load_bundle
from scripts.run_room_session_agents import qualified_bundle


def main():
    watch_parent()
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--bundle',type=Path,required=True)
    p.add_argument('--require-episode-qualification',type=Path,default=ROOT/'reports/native-room-episodes-001');p.add_argument('--after-owner-record',type=Path)
    p.add_argument('--episodes-per-world',type=int,default=2);p.add_argument('--command-budget',type=int,default=12)
    p.add_argument('--profile',choices=('reset','reference'),default='reset');a=p.parse_args()
    if not 2<=a.episodes_per_world<=64 or not 8<=a.command_budget<=20:p.error('At least two epochs and 8..20 commands required')
    bundle=load_bundle(a.bundle);count=len(bundle['networks']);out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    names=('room_gym.py','room_gym_policy.py','room_arena_audit.py','room_episode_audit.py','room_plan_audit.py','native_gym.py','native_session_client.py','native_control_audit.py','native_scientific_plan.py','native_support_audit.py','room_scientific.py','room_worlds.py','gpu_lease.py','owned_job_dependency.py','owned_command.py','policy_trace.py')
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in names),ROOT/'integrations/arena/furnished_room.py',ROOT/'scripts/run_room_session_agents.py']
    for s in sources:(out/s.name).write_bytes(s.read_bytes())
    report=dict(status='waiting_for_dependency' if a.after_owner_record else 'validating_gate',profile='room_episodes',episode_profile=a.profile,stage='workflow',
        controller='public_sensor_reference',interface='arena_external_full_room_runner',native_action_manager_registration=False,policy_trace_checkpointing=True,num_worlds=count,
        episodes_per_world=a.episodes_per_world,command_budget=a.command_budget,coordinator_pid=os.getpid(),started_utc=datetime.now(timezone.utc).isoformat(),
        source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},scope=__doc__)
    def save():
        temp=out/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(out/'qualification.json')
    def interrupted(signum,_frame):report['interruption_signal']=signum;raise KeyboardInterrupt('Owned Arena room runner interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent();save()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True);session=None;env=None
    def source_guard():
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('Arena room runner sources changed while queued or executing')
    try:
        if a.after_owner_record:
            def observed(value):report['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observed)
        source_guard();qualified_bundle(a.bundle,a.require_episode_qualification)
        # Do not create acceptance settings here or trigger an interactive SDK
        # prompt. The operator must separately approve/configure that runtime.
        if os.environ.get('OMNI_KIT_ACCEPT_EULA','').upper()!='YES':raise RuntimeError('SDK license environment not configured; no Arena import or GPU work started')
        report['status']='waiting_for_gpu_lease';save();lease.acquire();source_guard();qualified_bundle(a.bundle,a.require_episode_qualification)
        sys.path.insert(0,str(ROOT/'vendor/IsaacLab-Arena'))
        from isaaclab_arena.evaluation.policy_runner import rollout_policy
        from isaaclab_arena.policy.policy_base import PolicyBase
        from isaaclab_arena.metrics import metric_data,metric_term_cfg,metrics_logger
        from integrations.arena.furnished_room import ArenaRoomBatch,FurnishedRoomReferencePolicy
        upstream=[Path(inspect.getfile(rollout_policy)),Path(inspect.getfile(PolicyBase)),*(Path(m.__file__) for m in (metric_data,metric_term_cfg,metrics_logger))]
        dest=out/'upstream';dest.mkdir();report['upstream_sources_sha256']={}
        for source in upstream:
            (dest/source.name).write_bytes(source.read_bytes());report['upstream_sources_sha256'][source.name]=hashlib.sha256(source.read_bytes()).hexdigest()
        report['runner_function']=rollout_policy.__module__+'.'+rollout_policy.__name__;report['runner_profile_events']=[]
        session=NativeLabSession(out/'session',num_worlds=count,episodes_per_world=a.episodes_per_world,command_budget=a.command_budget,
            stage='workflow',port=0,cameras=True,process_provider='spatial',world_bundle=a.bundle)
        report['status']='starting_native_session';save();session.start();source_guard();qualified_bundle(a.bundle,a.require_episode_qualification)
        env=ArenaRoomBatch([NativeRoomEnv(session.client(i,timeout=1800.),[s['id'] for s in network['stations']]) for i,network in enumerate(bundle['networks'])],
            a.episodes_per_world,output=out/'batch.json');policy=FurnishedRoomReferencePolicy(refusal_control=a.profile=='reset',output=out/'policy.json')
        report['status']='running';save()
        def profile(frame,event,arg):
            if frame.f_code is rollout_policy.__code__ and event in ('call','return'):report['runner_profile_events'].append(event)
        previous=sys.getprofile()
        try:
            sys.setprofile(profile);metrics=rollout_policy(env,policy,num_steps=None,num_episodes=count*a.episodes_per_world)
        finally:sys.setprofile(previous)
        policy.trace.save()
        report['controllers']=[dict(world=i,episodes=sorted([v for v in env._terminals if v['world']==i],key=lambda v:v['epoch'])) for i in range(count)]
        report['metrics']=metrics_logger.metrics_to_plain_python_types(metrics);session.wait();source_guard();report['status']='executed'
    except BaseException as exc:
        report.update(status='failed',error=repr(exc),traceback=traceback.format_exc())
        if session is not None and session.process is not None and session.process.poll()is None:os.killpg(session.process.pid,signal.SIGINT)
        raise
    finally:
        if session is not None:session.close()
        if env is not None:env.close()
        lease.close();report.update(finished_utc=datetime.now(timezone.utc).isoformat(),shutdown=session.report.get('shutdown') if session else None);save()
    from labenv.room_arena_audit import write_audit
    result=write_audit(out);print('ARENA FURNISHED ROOMS',result['status'],len(result['checks']),'checks',flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Independent Arena room bridge qualification failed')


if __name__=='__main__':main()
