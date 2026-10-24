"""Run real mobile/contact/scientific execution inside a furnished native room.

First route: prepared specimen -> force balance -> archive. Other furnished
workstations are collision-monitored but their process jobs remain unconnected.
Reference odometry/IK and public device feedback; no learned manipulation claim.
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
from labenv.native_session_client import NativeLabSession
from labenv.native_session_audit import write_audit
from scripts.qualify_native_session import reference_command


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--room',type=Path,default=ROOT/'reports/native-room-template-006')
    parser.add_argument('--num-worlds',type=int,default=1)
    args=parser.parse_args()
    if not 1<=args.num_worlds<=4:parser.error('Provision 1..4 furnished rooms for qualification')
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),ROOT/'scripts/qualify_native_session.py']
    for path in sources:(output/path.name).write_bytes(path.read_bytes())
    report=dict(status='starting',controller='reference',profile='room',stage='workflow',
        num_worlds=args.num_worlds,episodes_per_world=1,command_budget=12,scope=__doc__,
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    def interrupted(*_):raise KeyboardInterrupt('Owned room qualification interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    session=NativeLabSession(output/'session',num_worlds=args.num_worlds,command_budget=12,stage='workflow',port=0,cameras=True,
        template=args.room/'native-room.usdc',network=args.room/'station-network.json')
    def policy(world):
        client=session.client(world);public,_=client.reset()
        while True:
            command=reference_command(public)
            public,reward,terminated,truncated,info=client.step(command)
            if terminated or truncated:return dict(world=world,terminal_evaluation=info['terminal_evaluation'])
    try:
        save();session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=args.num_worlds) as pool:
            futures=[pool.submit(policy,i) for i in range(args.num_worlds)]
            try:report['controllers']=[future.result() for future in futures]
            except BaseException:
                if session.process.poll() is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    result=write_audit(output)
    print('NATIVE FURNISHED ROOM',result['status'],result['scientific_valid_episodes'],flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Room execution evidence failed independent audit')


if __name__=='__main__':main()
