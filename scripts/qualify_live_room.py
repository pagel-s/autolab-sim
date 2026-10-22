"""Check live observer correspondence, not experiment or scientific success."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.request import urlopen

import numpy as np
from pxr import Usd,UsdGeom

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_runtime_observer import room_runtime
from labenv.room_pose_records import owned
from labenv.room_procedure_evidence import evidence_input


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--bundle',required=True);parser.add_argument('--port',type=int,default=8788);parser.add_argument('--output',type=Path,required=True);a=parser.parse_args()
    if not 1<=a.port<=65535:parser.error('Local observer port required')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);folder=owned(ROOT/'reports'/a.bundle,ROOT/'reports');manifest=json.loads((folder/'manifest.json').read_text());physical=owned(ROOT/manifest['physical_run'],ROOT/'reports');checks=[];inputs={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(path):
        path=evidence_input(ROOT,str(Path(path).relative_to(ROOT)));inputs[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
    check('explicit_live_scope_without_workflow_promotion',manifest['schema_version']=='native-live-room-observer-1')
    bind(folder/'manifest.json')
    for name,digest in manifest['files_sha256'].items():
        path=owned(folder/name,folder);check('asset-'+name,hashlib.sha256(path.read_bytes()).hexdigest()==digest);bind(path)
    for name,digest in manifest['input_sha256'].items():
        path=evidence_input(ROOT,name);check('frozen-'+name,hashlib.sha256(path.read_bytes()).hexdigest()==digest);bind(path)
    from labenv.room_procedure_evidence import export_procedure,client_boundaries
    expected_procedure=None
    if manifest.get('procedure_evidence')is not None:
        expected_procedure,bindings=export_procedure(ROOT,physical)
        check('procedure_asset_exact_actual_model_and_bound_plan',expected_procedure is not None
            and json.loads((folder/manifest['procedure_evidence']).read_text())==expected_procedure
            and all(manifest['input_sha256'].get(name)==digest for name,digest in bindings.items()))
    for w in manifest['worlds']:
        i=w['world'];scene=json.loads((folder/w['scene']).read_text());stage=Usd.Stage.Open(str(ROOT/w['template']));cache=UsdGeom.XformCache();valid=True
        for obj in scene['objects']:
            prim=stage.GetPrimAtPath(obj['path']);m=cache.GetLocalToWorldTransform(prim);g=obj['geometry']
            valid=valid and prim.IsValid() and obj['matrix']==[m[r][c] for r in range(4) for c in range(4)]
            if g['kind']=='mesh':valid=valid and np.array_equal(g['points'],[list(p) for p in UsdGeom.Mesh(prim).GetPointsAttr().Get()])
            elif g['kind']=='box':valid=valid and g['size']==UsdGeom.Cube(prim).GetSizeAttr().Get()
            elif g['kind']=='sphere':valid=valid and g['radius']==UsdGeom.Sphere(prim).GetRadiusAttr().Get()
            elif g['kind']=='cylinder':valid=valid and g['radius']==UsdGeom.Cylinder(prim).GetRadiusAttr().Get() and g['height']==UsdGeom.Cylinder(prim).GetHeightAttr().Get()
            else:valid=False
        check(f'world-{i}-frozen-native-room-correspondence',valid and len(scene['objects'])>100)
        with urlopen(f'http://127.0.0.1:{a.port}/api/room-live?bundle={a.bundle}&world={i}',timeout=5) as response:data=json.load(response)
        (out/f'world-{i}-observation.json').write_text(json.dumps(data)+'\n')
        runtime=room_runtime(ROOT,physical)
        check(f'world-{i}-matching-live-owner-independent-of-progress',runtime['both_processes_verified'] and data['runtime']==runtime)
        check(f'world-{i}-own-epoch-and-no-inferred-workflow-success',data['world']==i and data['pose']['epoch']==data['epoch'] and data['workflow_qualification_inferred']is False)
        # The native writer appends this same record immediately after its
        # atomic progress replacement. Retry a transient incomplete final line.
        candidates=[]
        for _ in range(5):
            try:
                rows=[json.loads(line) for line in (physical/'trajectory.jsonl').read_text().splitlines() if line]
                candidates=[v for r in rows if r['steps']==data['steps'] for v in r['worlds'] if v['id']==i and v.get('epoch')==data['epoch']]
                if candidates:break
            except ValueError:pass
            time.sleep(.05)
        check(f'world-{i}-exact-actual-pose-command-and-sample-record',any(v['command']==data['pose']['command'] and v.get('articulation')=={k:data['pose'][k] for k in ('root_pose_m_xyzw','body_poses_m_xyzw','sample_pose_m_xyzw')} for v in candidates))
        check(f'world-{i}-separate-observation-timestamps',type(data['event_evidence_step'])is int and type(data['steps'])is int and data['pose_age_s']>=0)
        if expected_procedure is not None:
            check(f'world-{i}-exact_shared_recorded_model_procedure',data.get('procedure')==expected_procedure)
            client_raw=(physical.parent/f'client-world-{i}.json').read_bytes();client_digest=hashlib.sha256(client_raw).hexdigest()
            (out/f'client-world-{i}.json').write_bytes(client_raw)
            expected_client=client_boundaries(json.loads(client_raw),expected_procedure,i,data['epoch'])
            expected_client['client_snapshot_sha256']=client_digest
            check(f'world-{i}-exact_own_world_client_request_and_native_result_projection',data.get('procedure_execution')==expected_client)
        camera=data.get('native_image')
        if camera:
            raw=base64.b64decode(camera['png_base64'],validate=True);(out/f'world-{i}-native-camera.png').write_bytes(raw)
            check(f'world-{i}-actual-native-png-transport',raw.startswith(b'\x89PNG\r\n\x1a\n') and hashlib.sha256(raw).hexdigest()==camera['sha256'] and type(camera['step'])is int)
        else:check(f'world-{i}-actual-native-png-transport',False)
    sources=[Path(__file__),ROOT/'labenv/room_live_observer.py',ROOT/'labenv/room_pose_records.py',ROOT/'labenv/native_runtime_observer.py',ROOT/'labenv/room_procedure_evidence.py',ROOT/'viewer/room.js',ROOT/'viewer/room-evidence.js',ROOT/'viewer/room.html']
    for source in sources:(out/source.name).write_bytes(source.read_bytes())
    result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',scope=__doc__,workflow_qualification_inferred=False,checks=checks,input_sha256=inputs,source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    (out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print('LIVE OBSERVER',result['status'],len(checks),'checks')
    return 0 if result['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
