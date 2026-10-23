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
from pxr import Usd,UsdGeom,UsdPhysics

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
    native_audit=read(ROOT/manifest['room_audit']['path'].lstrip('/'));negative=manifest.get('evidence_kind')=='unsuccessful_terminal_record'
    incomplete=manifest.get('evidence_kind')=='audited_incomplete_workflow_record'
    status_ok=native_audit['status']=='failed' if negative else native_audit['status']in('passed','qualified_with_truncations','invalid_science') if incomplete else native_audit['status']=='passed'
    check('bound_original_audit',sha(ROOT/manifest['room_audit']['path'].lstrip('/'))==manifest['room_audit']['sha256'] and status_ok and manifest['room_audit'].get('status',native_audit['status'])==native_audit['status'])
    if negative:check('unsuccessful_workflow_explicitly_not_promoted',not q.get('operations_completed') and any('audit FAILED' in limit for limit in manifest['limits']))
    def summary(episodes):
        terminals=[e['terminal_evaluation'] for e in episodes]
        return dict(episodes=len(terminals),operational_success=sum(t.get('operational_success')is True for t in terminals),
            scientific_valid=sum(t.get('scientifically_valid')is True for t in terminals),scientific_invalid=sum(t.get('scientifically_valid')is False for t in terminals),scientific_unscored=sum(t.get('scientifically_valid')is None for t in terminals))
    if 'outcome_summary'in manifest:check('separate_original_operational_valid_invalid_unscored_counts',manifest['outcome_summary']==summary(q['completed_episodes']))
    if incomplete:check('incomplete_episodes_not_promoted_by_execution_integrity',all(c['passed'] for c in native_audit['checks']) and
        (summary(q['completed_episodes'])['scientific_valid']<len(q['completed_episodes']) or summary(q['completed_episodes'])['operational_success']<len(q['completed_episodes']) or native_audit.get('task_valid_episodes',len(q['completed_episodes']))<len(q['completed_episodes'])) and any('incomplete, invalid or unscored'in limit for limit in manifest['limits']))
    if manifest.get('agent'):
        source=read(folder/'qualification.json');agent=manifest['agent']
        check('actual_model_identity_and_original_audited_task_outcome',native_audit['execution_integrity_passed']is True and agent['model']==source['model'] and agent['model_revision']==source['model_revision'] and agent['controller']==source['controller']
            and agent['contexts']==native_audit['independent_model_contexts'] and agent['task_valid_episodes']==native_audit['task_valid_episodes'] and agent['inference_cost']==native_audit['inference_cost'])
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
        if 'outcome_summary'in world:check(prefix+'separate_original_outcome_counts',world['outcome_summary']==summary(episodes))
        if manifest.get('agent'):
            expected=[]
            for episode in episodes:
                epoch=episode['epoch'];name=f'agent-world-{i}-epoch-{epoch}.json';path=folder/name;record=read(path)
                check(prefix+f'epoch-{epoch}-original_audited_model_context',sha(path)==native_audit['input_sha256'][name] and manifest['input_sha256'].get(str(path.relative_to(ROOT)))==sha(path))
                for index,decision in enumerate(record['decisions']):
                    attempt=f'world-{i}-epoch-{epoch}-command-{index+1}';events=[e for e in episode['events'] if e.get('outcome')=='operation_finished' and e.get('attempt_id')==attempt]
                    observation=decision['observation'];ep=[r for r in observation['observations'] if r.get('type')=='episode']
                    check(prefix+attempt+'-own_observation_delivered_command_and_result',record['world']==i and observation['id']==i and len(ep)==1 and ep[0]['epoch']==epoch and observation['commands']==episode['requested_commands'][:index]
                        and decision['status']=='selected' and decision['command']==episode['requested_commands'][index] and len(events)==1)
                    expected.append(dict(world=i,epoch=epoch,decision=index,attempt_id=attempt,observation=observation,explanation=decision.get('explanation'),command=decision['command'],operation_result=events[0],
                        clock_scope='Native operation completion step only. Decision wall-clock and simultaneous pose are not recorded here.'))
            check(prefix+'exact_model_statements_commands_public_observations_and_native_result_steps',evidence.get('agent_decisions')==expected)
            check(prefix+'no_invented_synchronized_inference_or_pose_clock',all(set(row)=={'world','epoch','decision','attempt_id','observation','explanation','command','operation_result','clock_scope'} for row in evidence.get('agent_decisions',[])) and 'Statements may be wrong'in evidence.get('agent_scope',''))
        if world.get('robot'):
            robot=read(bundle/world['robot'])
            want=[]
            if evidence.get('robot_sample_source')=='trajectory_progress':
                for index,frame in enumerate(original_frames):
                    own=next(w for w in frame['worlds'] if w['id']==i);p=own['articulation']
                    want.append(dict(step=frame['steps'],trajectory_index=index,epoch=own.get('epoch'),command=own['command'],boundary=frame.get('boundary'),**p))
                check(prefix+'articulation_covers_every_recorded_phase_and_boundary',len(want)==len(original_frames) and any(s['command']['kind']!='navigate' for s in want))
            else:
                rows=[json.loads(line) for line in (physical/f'range-scans-world-{i}.jsonl').read_text().splitlines() if line]
                for row in rows:
                    e=row.get('robot_collision_envelope')
                    if e:want.append(dict(step=row['step'],scan_id=row['scan_id'],root_pose_m_xyzw=e['root_pose_m_xyzw'],body_poses_m_xyzw=e['body_poses_m_xyzw'],sample_pose_m_xyzw=e['sample_pose_m_xyzw']))
            check(prefix+'exact_recorded_articulation_without_interpolation',bool(want) and evidence['robot_samples']==want and robot['body_names']==q['robot_bodies'])
            check(prefix+'source_matched_sample_and_runtime_wheel_dimensions',robot['sample_dimensions_m']==q['specimen_dynamics']['dimensions_m'] and robot['runtime_geometry_overrides']=={key:q['backend_config'][key] for key in ('wheel_radius_m','caster_radius_m')})
            for name in ('left','right'):UsdGeom.Cylinder(stage.GetPrimAtPath('/World/Mobile/'+name)).GetRadiusAttr().Set(q['backend_config']['wheel_radius_m'])
            for name in ('caster0','caster1'):UsdGeom.Sphere(stage.GetPrimAtPath('/World/Mobile/'+name)).GetRadiusAttr().Set(q['backend_config']['caster_radius_m'])
            valid=True
            for obj in robot['objects']:
                prim=stage.GetPrimAtPath(obj['path']);body=prim
                while body and not body.HasAPI(UsdPhysics.RigidBodyAPI):body=body.GetParent()
                if not body:valid=False;continue
                matrix=cache.GetLocalToWorldTransform(prim)*cache.GetLocalToWorldTransform(body).GetInverse();g=obj['geometry']
                valid=valid and obj['body']==body.GetName() and obj['body_index']==q['robot_bodies'].index(body.GetName()) and exact(obj['matrix'],[matrix[r][c] for r in range(4) for c in range(4)])
                if g['kind']=='mesh':valid=valid and exact(g['points'],[list(p) for p in UsdGeom.Mesh(prim).GetPointsAttr().Get()])
                elif g['kind']=='cylinder':valid=valid and g['radius']==UsdGeom.Cylinder(prim).GetRadiusAttr().Get() and g['height']==UsdGeom.Cylinder(prim).GetHeightAttr().Get() and g['axis']==UsdGeom.Cylinder(prim).GetAxisAttr().Get()
                elif g['kind']=='sphere':valid=valid and g['radius']==UsdGeom.Sphere(prim).GetRadiusAttr().Get()
                elif g['kind']=='box':valid=valid and g['size']==UsdGeom.Cube(prim).GetSizeAttr().Get()
                else:valid=False
            check(prefix+'source_visual_geometry_in_actual_link_frames',valid and len(robot['objects'])>=22)
        else:check(prefix+'absent_articulation_is_not_invented',not evidence.get('robot_samples'))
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
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'labenv/room_observer.py',ROOT/'labenv/room_pose_records.py',ROOT/'labenv/room_agent_observer.py',ROOT/'scripts/export_room_observer.py',ROOT/'viewer/room.html',ROOT/'viewer/room.js',ROOT/'viewer/room-evidence.js',ROOT/'viewer/room.css']},manifest_sha256=sha(bundle/'manifest.json'))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    try:result=assess(a.bundle)
    except Exception as exc:result=dict(status='failed',error=repr(exc),scope=__doc__)
    (a.output/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],len(result.get('checks',[])),'checks')
    if result['status']!='passed':raise SystemExit(1)
