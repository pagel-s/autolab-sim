"""Execute complete heterogeneous furnished rooms in one native GPU simulation.

Reference public scientific controllers; no model-selected rehearsal, learned
control or empirical material-prediction claim. All four-port handoffs are real.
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
from labenv.room_worlds import load_bundle
from labenv.room_world_workflow_audit import write_audit
from labenv.gpu_lease import watch_owning_parent
from scripts.qualify_spatial_room import choose


def qualified_scene(path,bundle):
    result=json.loads(Path(path).read_text())
    if result.get('status')!='passed' or result.get('workflow_qualified')is not False or not result.get('checks') or not all(c['passed'] for c in result['checks']):raise ValueError('Passed independent heterogeneous scene/body audit required')
    for name,digest in result['input_sha256'].items():
        file=(ROOT/name).resolve()
        if not file.is_relative_to(ROOT) or hashlib.sha256(file.read_bytes()).hexdigest()!=digest:raise ValueError('Changed scene qualification evidence')
    for name,digest in result['source_sha256'].items():
        source=ROOT/('scripts' if name=='audit_room_world_scene.py' else 'labenv')/name
        if hashlib.sha256(source.read_bytes()).hexdigest()!=digest or hashlib.sha256((Path(path).parent/name).read_bytes()).hexdigest()!=digest:raise ValueError('Changed independent scene auditor source')
    raw=next((ROOT/name for name in result['input_sha256'] if name.endswith('session/physical/qualification.json')),None)
    native=json.loads(raw.read_text())
    if native['world_bundle']['sha256']!=bundle['sha256']:raise ValueError('Selected bundle differs from qualified native scene')
    for name,digest in native['source_sha256'].items():
        current=ROOT/('scripts' if name in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/name
        if hashlib.sha256(current.read_bytes()).hexdigest()!=digest:raise ValueError('Native execution changed since scene qualification')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--scene-qualification',type=Path,default=ROOT/'reports/native-room-spatial-heterogeneous-scene-004/scene-audit/qualification.json');a=p.parse_args()
    bundle=load_bundle(a.bundle);n=len(bundle['templates']);qualified_scene(a.scene_qualification,bundle)
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    def interrupted(*_):raise KeyboardInterrupt('Owned heterogeneous workflow interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent()
    sources=[Path(__file__),ROOT/'scripts/qualify_spatial_room.py',ROOT/'labenv/room_world_workflow_audit.py',ROOT/'labenv/room_plan_audit.py',ROOT/'scripts/audit_room_world_scene.py']
    for source in sources:(out/source.name).write_bytes(source.read_bytes())
    report=dict(status='starting',controller='reference_public_room_devices',profile='room_worlds',stage='workflow',num_worlds=n,
        scope=__doc__,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    def save():
        temp=out/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(out/'qualification.json')
    session=NativeLabSession(out/'session',num_worlds=n,stage='workflow',command_budget=12,port=0,cameras=True,process_provider='spatial',world_bundle=a.bundle)
    def controller(i):
        client=session.client(i,timeout=1800.);public,_=client.reset();station=bundle['networks'][i]['spatial_instrument']['station']
        while True:
            public,_,terminated,truncated,info=client.step(choose(public,.08,station,True))
            if terminated or truncated:return dict(world=i,evaluation=info['terminal_evaluation'])
    try:
        save();session.start();report['status']='running';save()
        with ThreadPoolExecutor(max_workers=n) as pool:
            futures=[pool.submit(controller,i) for i in range(n)]
            try:report['controllers']=[f.result() for f in futures]
            except BaseException:
                if session.process.poll()is None:os.killpg(session.process.pid,signal.SIGINT)
                raise
        session.wait();report['status']='executed'
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:session.close();report['shutdown']=session.report.get('shutdown');save()
    result=write_audit(out);print('HETEROGENEOUS WORKFLOW',result['status'],len(result['checks']),flush=True)
    if result['status']!='passed':raise RuntimeError('Independent full heterogeneous laboratory qualification failed')


if __name__=='__main__':main()
