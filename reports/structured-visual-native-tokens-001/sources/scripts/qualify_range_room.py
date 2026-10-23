"""Own native range-scene probes or complete labs with online obstacle recovery."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent
from labenv.native_session_client import NativeLabSession
from labenv.native_range_audit import write_audit
from scripts.qualify_spatial_room import choose


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--room',type=Path,default=ROOT/'reports/native-range-room-template-001');p.add_argument('--stage',choices=('scene','workflow'),required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--scene-qualification',type=Path,default=ROOT/'reports/native-range-room-scene-003/range-scene-audit.json');a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    if a.stage=='workflow':
        gate=json.loads(a.scene_qualification.read_text())
        if gate['status']!='passed' or gate['scene_only']is not True or not all(c['passed'] for c in gate['checks']):raise ValueError('Passed native sensor scene required')
        prior=a.scene_qualification.parent/'session/physical';q=json.loads((prior/'qualification.json').read_text())
        if q['template_sha256']!=hashlib.sha256((a.room/'native-room.usdc').read_bytes()).hexdigest() or (prior/'station-network.json').read_bytes()!=(a.room/'station-network.json').read_bytes():raise ValueError('Range scene inputs changed since qualification')
        for name,digest in q['source_sha256'].items():
            source=ROOT/('scripts' if name in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/name
            if hashlib.sha256(source.read_bytes()).hexdigest()!=digest:raise ValueError('Native sources changed since passed range probe')
    sources=[Path(__file__),ROOT/'scripts/qualify_spatial_room.py',ROOT/'labenv/native_range_audit.py',ROOT/'labenv/range_navigation.py']
    for source in sources:(out/source.name).write_bytes(source.read_bytes())
    (out/'builder.json').write_bytes((a.room/'build.json').read_bytes());report=dict(status='starting',controller='reference_public_room_devices',profile='range_scene' if a.stage=='scene' else 'room_plan',stage=a.stage,num_worlds=2,scope=__doc__,source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources})
    def save():
        tmp=out/'qualification.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'qualification.json')
    def interrupted(*_):raise KeyboardInterrupt('Owned range qualification interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent()
    if a.stage=='scene':
        folder=out/'session';folder.mkdir()
        for src,dst in [('native-room.usdc','frozen-template.usdc'),('station-network.json','frozen-station-network.json')]: (folder/dst).write_bytes((a.room/src).read_bytes())
        lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True);worker=None
        try:
            report['status']='waiting_for_gpu_lease';save();lease.acquire();command=[str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'),'-u',str(ROOT/'scripts/qualify_native_labs.py'),'--stage','scene','--num-envs','2','--start-docked','--process-provider','spatial','--cameras','--template',str(folder/'frozen-template.usdc'),'--network',str(folder/'frozen-station-network.json'),'--output',str(folder/'physical')]
            with (out/'native.log').open('w') as log:
                worker=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,**lease.child_options({**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes','PYTHONFAULTHANDLER':'1'}));report.update(status='running',command=command,owned_pid=worker.pid);save();code=worker.wait()
            if code:raise RuntimeError('Native range sensor probe failed')
            report['status']='executed'
        except BaseException as exc:report.update(status='failed',error=repr(exc));raise
        finally:
            if worker is not None:
                if worker.poll()is None:
                    os.killpg(worker.pid,signal.SIGINT)
                    try:worker.wait(timeout=30)
                    except subprocess.TimeoutExpired:os.killpg(worker.pid,signal.SIGKILL);worker.wait(timeout=10)
                report['shutdown']=dict(pid=worker.pid,stopped=worker.poll()is not None,returncode=worker.returncode)
            save();lease.close()
    else:
        session=NativeLabSession(out/'session',num_worlds=2,stage='workflow',command_budget=12,port=0,cameras=True,process_provider='spatial',template=a.room/'native-room.usdc',network=a.room/'station-network.json')
        station=json.loads((a.room/'station-network.json').read_text())['spatial_instrument']['station']
        def controller(i):
            client=session.client(i,timeout=1800.);public,initial=client.reset()
            if initial.get('terminal_evaluation')is not None:return dict(world=i,evaluation=initial['terminal_evaluation'])
            while True:
                public,_,terminated,truncated,info=client.step(choose(public,.08,station,True))
                if terminated or truncated:return dict(world=i,evaluation=info['terminal_evaluation'])
        try:
            save();session.start();report['status']='running';save()
            with ThreadPoolExecutor(max_workers=2) as pool:
                futures=[pool.submit(controller,i) for i in range(2)]
                try:report['controllers']=[f.result() for f in futures]
                except BaseException:
                    if session.process.poll()is None:os.killpg(session.process.pid,signal.SIGINT)
                    raise
            session.wait();report['status']='executed'
        except BaseException as exc:report.update(status='failed',error=repr(exc));raise
        finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    result=write_audit(out,scene_only=a.stage=='scene');print('NATIVE RANGE',a.stage,result['status'],len(result['checks']),flush=True)
    if result['status']!='passed':raise RuntimeError('Independent native range qualification failed')


if __name__=='__main__':main()
