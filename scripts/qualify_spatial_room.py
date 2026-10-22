"""Physically execute independent four-port room spatial instrument workflows.

Reference public device controller, explicit transfers and a wrong-port refusal
probe. No LLM-success claim. The balance fixture is not a full workflow pass.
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
from labenv.room_spatial_audit import write_audit
from labenv.gpu_lease import watch_owning_parent


def choose(public,strain=.25,station='compression',probe_limits=False):
    commands=public['commands'];observations=public['observations']
    if not commands:return dict(action='spatial_compression',strain=strain)
    if not any(c['action']=='weigh' for c in commands):return dict(action='weigh')
    state=next(o for o in reversed(observations) if o['type']=='instrument_state')
    if not state['support_revision']:
        return dict(action='withdraw_support') if any(c['action']=='inspect_support' for c in commands) else dict(action='inspect_support')
    if not state['mass_current']:return dict(action='weigh')
    if not any(o['type']=='external_support_sensor' and o.get('revision')==state['support_revision'] for o in observations):return dict(action='inspect_support')
    if state['assay_current']:return dict(action='accept_result')
    location=next(o for o in reversed(observations) if o['type']=='sample_location')
    if probe_limits and location['station']==station and not any(c['action']=='spatial_compression' and c['strain']>.1 for c in commands):return dict(action='spatial_compression',strain=.3)
    return dict(action='spatial_compression',strain=strain) if location['station']==station else dict(action='move_sample',destination=station)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--room',type=Path,default=ROOT/'reports/native-spatial-room-template-002');p.add_argument('--num-worlds',type=int,default=1)
    p.add_argument('--stage',choices=('balance','workflow'),default='workflow');p.add_argument('--strain',type=float,default=.25);p.add_argument('--probe-limits',action='store_true');a=p.parse_args()
    network=json.loads((a.room/'station-network.json').read_text());station=network['spatial_instrument']['station']
    if a.probe_limits and not network.get('spatial_architectures'):p.error('Limit probe requires an architected specimen profile')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    def interrupted(*_):raise KeyboardInterrupt('Owned spatial room experiment interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent()
    source=Path(__file__).read_bytes();(out/Path(__file__).name).write_bytes(source)
    report=dict(status='starting',controller='reference_public_room_devices',profile='spatial_room',stage=a.stage,num_worlds=a.num_worlds,strain=a.strain,probe_limits=a.probe_limits,
        scope=__doc__,source_sha256={Path(__file__).name:hashlib.sha256(source).hexdigest()})
    def save():
        tmp=out/'qualification.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'qualification.json')
    session=NativeLabSession(out/'session',num_worlds=a.num_worlds,stage=a.stage,command_budget=12,port=0,cameras=True,process_provider='spatial',
        template=a.room/'native-room.usdc',network=a.room/'station-network.json')
    def policy(i):
        client=session.client(i,timeout=1800.);public,_=client.reset()
        while True:
            public,reward,terminated,truncated,info=client.step(choose(public,a.strain,station,a.probe_limits))
            if terminated or truncated:return dict(world=i,evaluation=info['terminal_evaluation'])
    try:
        save();session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=a.num_worlds) as pool:
            futures=[pool.submit(policy,i) for i in range(a.num_worlds)]
            try:report['controllers']=[f.result() for f in futures]
            except BaseException:
                if session.process.poll() is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    audit=write_audit(out);print('SPATIAL ROOM',audit['status'],len(audit['checks']),flush=True)
    if audit['status']!='passed':raise RuntimeError('Independent spatial room qualification failed')


if __name__=='__main__':main()
