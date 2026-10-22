"""Qualify actual regrasp/recentering against a physically misplaced control.

Four engineering cases pair clear/overhanging placement with explicit supplied
procedures. The direct overhang case may refuse/truncate; other worlds continue.
This validates environment/robot capabilities, not model reasoning or visual use.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_placement import validate_placement_cases
from labenv.native_session_client import NativeLabSession
from labenv.native_session_audit import write_audit


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--stage',choices=('balance','workflow'),default='balance')
    parser.add_argument('--no-cameras',action='store_true')
    parser.add_argument('--interface',choices=('native','gym'),default='native')
    args=parser.parse_args();output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    cases=ROOT/'configs/native-placement-development-cases.json'
    validate_placement_cases(json.loads(cases.read_text()),4)
    sources=[Path(__file__),ROOT/'labenv/native_placement.py']
    if args.interface=='gym':sources.append(ROOT/'labenv/native_gym.py')
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    report=dict(status='starting',controller='reference',profile='placement',stage=args.stage,
        num_worlds=4,episodes_per_world=1,command_budget=6,interface=args.interface,
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},scope=__doc__)
    direct=[dict(action='withdraw_support'),dict(action='weigh'),dict(action='elastic_test',force_N=-30.),dict(action='accept_result')]
    recovery=[dict(action='recenter_on_balance'),*direct]
    procedures=[direct,direct,recovery,recovery]
    report['supplied_procedures']=procedures
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned native placement qualification interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    session=NativeLabSession(output/'session',num_worlds=4,command_budget=6,stage=args.stage,
        cameras=not args.no_cameras,diagnostic_views=not args.no_cameras,port=0,placement_cases=cases)
    def policy(world):
        client=session.client(world);env=None;actions=[];observations=[]
        if args.interface=='gym':
            from labenv.native_gym import NativeScientificEnv
            env=NativeScientificEnv(client,recovery=True)
        try:
            initial,_=(env.reset() if env else client.reset());index=0
            def encoded(obs):return {key:value.tolist() if hasattr(value,'tolist') else value for key,value in obs.items()}
            if env:observations.append(encoded(initial))
            while True:
                # Repeating acceptance after a refused supplied protocol is an
                # explicit bad reference policy, not an automatic science repair.
                command=procedures[world][min(index,len(procedures[world])-1)];index+=1
                if env:
                    action=env.actions.index(command);actions.append(action)
                    public,reward,terminated,truncated,info=env.step(action)
                    observations.append(encoded(public))
                else:public,reward,terminated,truncated,info=client.step(command)
                if terminated or truncated:
                    return dict(world=world,terminal_evaluation=info['terminal_evaluation'],
                        **(dict(gym_action_schema=env.action_schema,gym_actions=actions,gym_encoded_observations=observations,gym_observation_spaces_checked=True) if env else {}))
        finally:
            if env:env.close()
    try:
        save();session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures=[pool.submit(policy,i) for i in range(4)]
            try:report['controllers']=[f.result() for f in futures]
            except BaseException:
                if session.process.poll() is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    audit=write_audit(output)
    print('PLACEMENT',audit['status'],audit['scientific_valid_episodes'],audit['scientific_unscored_episodes'],flush=True)
    if not audit['execution_integrity_passed']:raise RuntimeError('Native placement evidence failed integrity checks')
    if audit['scientific_valid_episodes']!=3 or audit['scientific_unscored_episodes']!=1:
        raise RuntimeError('Expected direct overhang refusal and three valid recovered/clear outcomes')
    if args.interface=='gym':
        from labenv.native_placement_gym_audit import write_audit as write_gym_audit
        gym_audit=write_gym_audit(output)
        if not gym_audit['execution_integrity_passed']:raise RuntimeError('Actual Gym action/observation bridge failed audit')


if __name__=='__main__':main()
