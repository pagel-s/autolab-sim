"""Verify browser geometry and snapshots against frozen USD/native readbacks.

Observer correspondence only; this does not establish new workflow success,
scientific validity, material calibration or a running simulation.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
from pxr import Usd,UsdGeom

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))


def assess(bundle):
    bundle=Path(bundle).resolve();manifest=json.loads((bundle/'manifest.json').read_text());checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def read(path):return json.loads(Path(path).read_text())
    def exact(a,b):return np.array_equal(np.asarray(a),np.asarray(b))
    check('manifest_schema',manifest['schema_version']=='native-room-observer-1')
    for name,digest in manifest['input_sha256'].items():
        path=(ROOT/name).resolve();check('frozen_input_'+name,path.is_relative_to(ROOT/'reports') and sha(path)==digest)
    for name,digest in manifest['files_sha256'].items():
        path=(bundle/name).resolve();check('exported_bytes_'+name,path.is_relative_to(bundle) and sha(path)==digest)
    physical=ROOT/manifest['physical_run'];q=read(physical/'qualification.json');folder=physical.parent.parent
    native_audit=read(ROOT/manifest['room_audit']['path'].lstrip('/'));check('bound_original_audit',sha(ROOT/manifest['room_audit']['path'].lstrip('/'))==manifest['room_audit']['sha256'] and native_audit['status']=='passed')
    check('world_identity',manifest['num_worlds']==q['num_envs'] and [w['world'] for w in manifest['worlds']]==list(range(q['num_envs'])))
    frozen=read(physical/'station-network.json')
    bundle_worlds=read(physical.parent/'frozen-worlds/worlds.json') if q.get('world_bundle') else None
    original_frames=[json.loads(line) for line in (physical/'trajectory.jsonl').read_text().splitlines() if line]
    for world in manifest['worlds']:
        i=world['world'];prefix=f'world-{i}-';scene=read(bundle/world['scene']);evidence=read(bundle/world['evidence']);path=ROOT/world['template'].lstrip('/')
        if bundle_worlds:
            row=bundle_worlds['worlds'][i];expected_template=physical.parent/'frozen-worlds'/row['template'];network=read(physical.parent/'frozen-worlds'/row['network'])
        else:expected_template=physical.parent/'frozen-template.usdc';network=frozen
        check(prefix+'actual_frozen_template_and_network',path.resolve()==expected_template.resolve() and sha(path)==world['template_sha256'] and world['network']==network)
        stage=Usd.Stage.Open(str(path));cache=UsdGeom.XformCache();valid=True
        for obj in scene['objects']:
            prim=stage.GetPrimAtPath(obj['path']);g=obj['geometry'];matrix=cache.GetLocalToWorldTransform(prim)
            valid=valid and prim.IsValid() and exact(obj['matrix'],[matrix[r][c] for r in range(4) for c in range(4)])
            if g['kind']=='box':valid=valid and prim.IsA(UsdGeom.Cube) and g['size']==UsdGeom.Cube(prim).GetSizeAttr().Get()
            elif g['kind']=='sphere':valid=valid and prim.IsA(UsdGeom.Sphere) and g['radius']==UsdGeom.Sphere(prim).GetRadiusAttr().Get()
            elif g['kind']=='cylinder':
                cylinder=UsdGeom.Cylinder(prim);valid=valid and g['radius']==cylinder.GetRadiusAttr().Get() and g['height']==cylinder.GetHeightAttr().Get() and g['axis']==cylinder.GetAxisAttr().Get()
            elif g['kind']=='mesh':valid=valid and exact(g['points'],[list(p) for p in UsdGeom.Mesh(prim).GetPointsAttr().Get()])
            else:valid=False
        check(prefix+'geometry_and_native_affine_transforms',valid and len(scene['objects'])>100 and not scene['unsupported'])
        check(prefix+'no_invented_robot_articulation',all(not o['path'].startswith(('/World/Arm/','/World/Mobile/','/World/PickSample')) for o in scene['objects']))
        want=[dict(steps=f['steps'],boundary=f.get('boundary'),world=next(w for w in f['worlds'] if w['id']==i)) for f in original_frames]
        check(prefix+'exact_recorded_position_samples_and_boundaries',evidence['frames']==want and evidence['trajectory_sha256']==sha(physical/'trajectory.jsonl'))
        episodes=[e for e in q['completed_episodes'] if e['id']==i];check(prefix+'original_episode_events_and_outcomes',evidence['episodes']==episodes)
        for job in evidence['jobs']:
            episode=next(e for e in episodes if e['epoch']==job['epoch']);trace=read(ROOT/job['trace'].lstrip('/'));captures={c['frame']:c for c in episode['spatial_camera_records'] if c['job_id']==job['job_id']}
            check(prefix+job['job_id']+'-actual_solver_topology',job['triangles']==trace['surface_triangles'] and job['trace_sha256']==sha(ROOT/job['trace'].lstrip('/')))
            check(prefix+job['job_id']+'-six_native_snapshots',[s['frame'] for s in job['snapshots']]==sorted(captures)==[0,21,27,32,48,60])
            for snapshot in job['snapshots']:
                capture=captures[snapshot['frame']];state=read(physical/capture['state_path']);f=trace['frames'][snapshot['frame']]
                check(prefix+job['job_id']+'-native-readback-'+str(snapshot['frame']),exact(snapshot['points_m'],state['mesh_points_m']) and exact(snapshot['crosshead_pose_m'],state['crosshead_pose_m'])
                    and snapshot['step']==state['step'] and snapshot['provider_time_s']==state['provider_time_s'] and snapshot['force_N']==f['upper_reaction_N'][2] and snapshot['height_m']==f['height_m'] and snapshot['energy_J']==f['energy_J']
                    and snapshot['image']=='/'+str((physical/capture['path']).relative_to(ROOT)) and snapshot['image_sha256']==capture['image_sha256']==sha(physical/capture['path']))
    return dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,scope=__doc__,workflow_qualification_inferred=False,
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'labenv/room_observer.py',ROOT/'scripts/export_room_observer.py',ROOT/'viewer/room.html',ROOT/'viewer/room.js',ROOT/'viewer/room.css']},manifest_sha256=sha(bundle/'manifest.json'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    try:result=assess(a.bundle)
    except Exception as exc:result=dict(status='failed',error=repr(exc),scope=__doc__)
    (a.output/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(result.get('checks',[])),'checks')
    if result['status']!='passed':raise SystemExit(1)
