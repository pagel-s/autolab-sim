"""Physically qualify independent episodes/resets in heterogeneous furnished labs.

Reference control is explicit. The reset profile spends world 0's first budget
on refused premature acceptance, then physically resets that room while other
rooms continue. Every other episode attempts its full scientific workflow.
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
from labenv.room_episode_policy import reference_command
from labenv.room_worlds import load_bundle


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--profile',choices=('reference','reset'),default='reset')
    p.add_argument('--episodes-per-world',type=int,default=2);p.add_argument('--command-budget',type=int,default=12)
    p.add_argument('--physical-cases',type=Path);p.add_argument('--cameras',action='store_true')
    a=p.parse_args();bundle=load_bundle(a.bundle);count=len(bundle['networks'])
    if not 2<=count<=16 or not 2<=a.episodes_per_world<=64 or not 8<=a.command_budget<=20:p.error('At least two rooms/epochs and 8..20 commands required')
    if not a.cameras:p.error('Native room assignment and instrument-image qualification require --cameras')
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),*(ROOT/'labenv'/name for name in ('room_episode_policy.py','room_episode_audit.py'))]
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    report=dict(status='starting',profile='room_episodes',episode_profile=a.profile,stage='workflow',num_worlds=count,episodes_per_world=a.episodes_per_world,
        command_budget=a.command_budget,controller='independent_public_sensor_reference',coordinator_pid=os.getpid(),
        bundle_sha256=bundle['sha256'],source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},scope=__doc__)
    def save():
        tmp=output/'qualification.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(output/'qualification.json')
    def interrupted(signum,_frame):
        report['interruption_signal']=signum;raise KeyboardInterrupt('Owned furnished-room episode qualification interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent()
    save();session=NativeLabSession(output/'session',num_worlds=count,episodes_per_world=a.episodes_per_world,
        command_budget=a.command_budget,stage='workflow',port=0,cameras=a.cameras,physical_cases=a.physical_cases,
        process_provider='spatial',world_bundle=a.bundle)
    def policy(world):
        client=session.client(world,timeout=1800.);terminals=[]
        for epoch in range(a.episodes_per_world):
            observation,info=client.reset()
            if info['epoch']!=epoch:raise RuntimeError('Wrong independent room episode identity')
            while True:
                command=dict(action='accept_result') if a.profile=='reset' and world==0 and epoch==0 else reference_command(observation,bundle['networks'][world])
                observation,_,terminated,truncated,info=client.step(command)
                if terminated or truncated:terminals.append(info['terminal_evaluation']);break
        return dict(world=world,episodes=terminals)
    started=time.monotonic()
    try:
        session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=count) as pool:
            futures=[pool.submit(policy,i) for i in range(count)]
            try:report['controllers']=[f.result() for f in futures]
            except BaseException:
                if session.process.poll()is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:session.close();report.update(seconds=time.monotonic()-started,shutdown=session.report.get('shutdown'));save()
    if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('Executed episode qualification sources changed')
    from labenv.room_episode_audit import write_audit
    result=write_audit(output);print('ROOM EPISODES',result['status'],len(result['checks']),flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Independent furnished-room episode audit failed')


if __name__=='__main__':main()
