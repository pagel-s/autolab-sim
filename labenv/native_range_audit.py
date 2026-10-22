"""Independent range/unknown-obstacle evidence layered on room science audits.

Native ray returns are checked analytically against the actual private cart
collider. The planner is checked against released endpoint occupancy, while
physical custody/contact/archive science remain separate requirements.
"""
import hashlib
import json
import math
from pathlib import Path
from pxr import Usd,UsdGeom,Gf
from .range_navigation import OnlineMap
from .room_layout import segment_hits,expanded
from scripts.build_room_variant import bounds,obstacle_map


def ray_distance(origin,direction,low,high):
    near=0.;far=math.inf
    for k in range(3):
        if abs(direction[k])<1e-12:
            if not low[k]<=origin[k]<=high[k]:return None
        else:
            a=(low[k]-origin[k])/direction[k];b=(high[k]-origin[k])/direction[k]
            near=max(near,min(a,b));far=min(far,max(a,b))
            if near>far:return None
    return near


def assess(folder,scene_only=False):
    folder=Path(folder).resolve();base=folder/'session/physical';inputs={};checks=[]
    if not scene_only:
        from .room_plan_audit import audit_run
        result=audit_run(folder);checks=result['checks'];inputs=result['input_sha256']
    else:result={}
    def bind(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Range audit evidence escaped its owned run')
        inputs[str(path.relative_to(folder))]=hashlib.sha256(path.read_bytes()).hexdigest();return path
    def read(path):return json.loads(bind(path).read_text())
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    root=read(folder/'qualification.json');q=read(base/'qualification.json');network=read(base/'station-network.json');builder=read(folder/'builder.json')
    template=bind(folder/'session/frozen-template.usdc');check('executed_frozen_scene_identity',hashlib.sha256(template.read_bytes()).hexdigest()==q['template_sha256'])
    stage=Usd.Stage.Open(str(template));low,high=bounds(stage.GetPrimAtPath(builder['unmapped_obstacle']['path']));rect=[low[0],low[1],high[0],high[1]]
    cfg=network['online_navigation'];nominal=cfg['nominal_map']['rectangles_xy_m'];centre=builder['unmapped_obstacle']['center_m']
    check('unmapped_physical_cart_absent_from_nominal_map',all(not(r[0]<=centre[0]<=r[2] and r[1]<=centre[1]<=r[3]) for r in nominal))
    route=network['transfer']['waypoints_m'];check('nominal_route_consequentially_blocked',any(segment_hits(a,b,expanded(rect,.55)) for a,b in zip(route,route[1:])))
    sdk=q.get('range_sensor_sdk',{});check('actual_native_scene_query_api',sdk.get('interface')=='omni.physx.PhysXSceneQuery.raycast_all' and sdk.get('scene_query_support')is True and hashlib.sha256(bind(base/'range-scene-query-api.pyi').read_bytes()).hexdigest()==sdk.get('source_sha256'))
    check('native_gpu_execution_mode',q.get('gpu_dynamics_enabled')is True and q.get('num_envs')==2)
    properties=q.get('specimen_property_provisioning',{});snapshots=properties.get('sdk_sources',{})
    check('explicit_native_model_property_provisioning_sources',set(snapshots)=={'rigid_object.py','tensor_api.py'} and all(hashlib.sha256(bind(base/'dynamics-sdk-sources'/name).read_bytes()).hexdigest()==entry['sha256'] for name,entry in snapshots.items()))
    dynamics=q.get('specimen_dynamics',{});masses=dynamics.get('body_mass_kg',[]);expected=[r['mass_kg'] for r in q['specimens']['specimens']]
    check('strict_actual_mass_and_finite_inertia_readbacks',len(masses)==len(expected)==2 and all(math.isfinite(x) and math.isclose(x,y,rel_tol=1e-5,abs_tol=1e-9) for x,y in zip(masses,expected)) and len(dynamics.get('body_inertia_kg_m2',[]))==2 and all(len(row)==9 and all(math.isfinite(v) for v in row) and all(row[k]>0 for k in (0,4,8)) for row in dynamics['body_inertia_kg_m2']))
    if scene_only:
        check('scene_owned_shutdown',root['status']=='executed' and root.get('shutdown',{}).get('stopped')is True and root['shutdown'].get('returncode')==0 and q['status']=='scene_passed' and q['workflow_qualified']is False)
    oriented=cfg['schema_version']!='native-range-navigation-1'
    models={};clearance=[]
    if cfg['schema_version'] in ('native-range-navigation-3','native-range-navigation-4'):
        from pxr import UsdPhysics
        known=[]
        for name in [*(f'Bench{k}' for k in range(8)),'RoomShell']:
            for prim in Usd.PrimRange(stage.GetPrimAtPath('/World/'+name)):
                if prim.HasAPI(UsdPhysics.CollisionAPI) and str(prim.GetPath())!=builder['unmapped_obstacle']['path']:
                    a,b=bounds(prim);known.append([*a,*b])
        check('frozen_known_collider_heights_complete_and_cart_excluded',known==cfg['nominal_map']['colliders_xyz_m'])
    if oriented:
        from .native_footprint import collision_model,capture
        for name in ('left','right'):UsdGeom.Cylinder(stage.GetPrimAtPath('/World/Mobile/'+name)).GetRadiusAttr().Set(q['backend_config']['wheel_radius_m'])
        expected_model=collision_model(stage,'/World',q['robot_bodies'])
        for entry in q.get('range_robot_collision_models',[]):
            path=bind(base/entry['path']);model=json.loads(path.read_text());models[entry['world']]=model
            geometry_matches={k:v for k,v in model.items() if k!='colliders'}=={k:v for k,v in expected_model.items() if k!='colliders'} and len(model['colliders'])==len(expected_model['colliders'])
            for actual,wanted in zip(model['colliders'],expected_model['colliders']):
                geometry_matches=geometry_matches and {k:v for k,v in actual.items() if k!='corners_body_m'}=={k:v for k,v in wanted.items() if k!='corners_body_m'} and len(actual['corners_body_m'])==8 and all(len(p)==3 for p in actual['corners_body_m'])
                # Removing a translated clone prefix changes roundoff at ~1e-15 m.
                # All identities remain exact; only double-precision transform
                # corner arithmetic has this explicit 1e-12 m absolute tolerance.
                geometry_matches=geometry_matches and all(math.isclose(a,b,rel_tol=0.,abs_tol=1e-12) for p,t in zip(actual['corners_body_m'],wanted['corners_body_m']) for a,b in zip(p,t))
            check(f"world-{entry['world']}-self-collision-model-matches-executed-geometry",geometry_matches and hashlib.sha256(path.read_bytes()).hexdigest()==entry['sha256'] and len(model['colliders'])>=22)
        check('explicit_unmapped_cart_contact_monitoring', 'RoomShell/UnmappedServiceCart' in q.get('contact_monitoring',{}).get('partners',[]))
        log=bind(folder/('native.log' if scene_only else 'session/physical.log')).read_text()
        check('no_unsupported_gpu_cart_contact_filter', 'GPU contact filter for collider' not in log)
    for i in range(q['num_envs']):
        rows=[json.loads(line) for line in bind(base/f'range-scans-world-{i}.jsonl').read_text().splitlines() if line];valid=bool(rows);unknown=0
        envelope_valid=True;minimum_clearance=math.inf
        for k,row in enumerate(rows):
            valid=valid and row['world']==i and row['scan_id']==k+1 and [r['degrees'] for r in row['rays']]==list(range(0,360,2)) and row['range_m']==3. and abs(row['origin_m'][2]-.38)<1e-7
            for ray in row['rays']:
                hit=ray['hit']
                if not hit:continue
                angle=math.radians(ray['degrees']);direction=[math.cos(angle),math.sin(angle),0.]
                valid=valid and .05<=hit['distance_m']<=3 and math.dist(hit['point_m'],[row['origin_m'][a]+hit['distance_m']*direction[a] for a in range(3)])<1e-4
                valid=valid and '/Mobile/'not in hit['collision'] and '/Arm/'not in hit['collision'] and '/PickSample'not in hit['collision']
                if hit['collision'].endswith('/UnmappedServiceCart'):
                    unknown+=1;expected=ray_distance(row['origin_m'],direction,low,high)
                    valid=valid and expected is not None and abs(expected-hit['distance_m'])<1e-4
            if oriented:
                envelope=row.get('robot_collision_envelope',{});model=models.get(i)
                if not model or not envelope:envelope_valid=False;continue
                recomputed=capture(model,envelope['root_pose_m_xyzw'],envelope['body_poses_m_xyzw'],envelope['sample_pose_m_xyzw'])
                if 'colliders_local_bounds_xyz_m'not in envelope:recomputed.pop('colliders_local_bounds_xyz_m',None)
                envelope_valid=envelope_valid and recomputed==envelope and math.dist(envelope['root_pose_m_xyzw'][:2],row['origin_m'][:2])<1e-6
                # Independent Gf transforms of actual link-local shape bounds.
                # This uses the private cart geometry only in the evaluator.
                for record in model['colliders']:
                    pose=envelope['body_poses_m_xyzw'][record['body_index']];matrix=Gf.Matrix4d(1.)
                    matrix.SetRotate(Gf.Quatd(pose[6],Gf.Vec3d(*pose[3:6])));matrix.SetTranslateOnly(Gf.Vec3d(*pose[:3]))
                    points=[matrix.Transform(Gf.Vec3d(*p)) for p in record['corners_body_m']]
                    a=[min(p[j] for p in points) for j in range(3)];b=[max(p[j] for p in points) for j in range(3)]
                    if b[2]<low[2] or a[2]>high[2]:continue
                    distance=math.hypot(*[max(low[j]-b[j],a[j]-high[j],0.) for j in range(2)])
                    minimum_clearance=min(minimum_clearance,distance)
        check(f'world-{i}-real_range_returns_match_physical_cart',valid and unknown>=5)
        check(f'world-{i}-latest_observer_scan_matches_actual_journal',read(base/f'range-scan-world-{i}.json')==rows[-1])
        check(f'world-{i}-no_invented_initial_map_pose',math.dist(rows[0]['origin_m'][:2],network['stations'][0]['dock_xy_m'])<.01)
        if oriented:
            check(f'world-{i}-collision-envelopes-bound-to-measured-link-poses',envelope_valid)
            check(f'world-{i}-sampled-actual-robot-envelope-cart-clearance',math.isfinite(minimum_clearance) and minimum_clearance>=cfg['planner']['guard_margin_m'])
            clearance.append(dict(world=i,minimum_sampled_robot_collider_clearance_m=minimum_clearance,guard_margin_m=cfg['planner']['guard_margin_m'],scope='Conservative per-shape bounds at actual range sampling instants; not continuous swept collision proof'))
        if scene_only:continue
        episode=next(e for e in q['completed_episodes'] if e['id']==i);replans=[e for e in episode['events'] if e.get('outcome')=='range_replanned'];memory=OnlineMap(cfg)
        states={}
        # Scan 1 is the private initialization probe, not a planner update.
        for row in rows[1:]:
            if oriented:memory.use_footprint(row['robot_collision_envelope'])
            memory.update([r['hit']['point_m'] for r in row['rays'] if r['hit']]);states[row['scan_id']]=[list(c) for c in sorted(memory.cells)]
        qualified=bool(replans)
        for event in replans:
            cells=states.get(event['scan_id']);path=event['waypoints_m'];scan=next((r for r in rows if r['scan_id']==event['scan_id']),None)
            qualified=qualified and cells==event['occupied_cells'] and scan is not None and scan['step']<=event['step'] and path[0]==event['start_m'] and path[-1]==event['goal_m']
            snapshot=OnlineMap(cfg);snapshot.cells={tuple(c) for c in event['occupied_cells']}
            if oriented:
                snapshot.use_footprint(scan['robot_collision_envelope']);snapshot.radius=event['rotation_radius_m']
                qualified=qualified and event['rotation_radius_m']>=scan['robot_collision_envelope']['rotation_radius_m'] and snapshot.footprint==event['aligned_bounds_xy_m']
            aligned=event.get('aligned_final_segment',False);departure=event.get('aligned_departure_segment',False);transit=path[1:] if departure else path
            if aligned:transit=transit[:-1]
            qualified=qualified and len(path)>=2 and all(not segment_hits(a,b,r) for a,b in zip(transit,transit[1:]) for r in snapshot.blockers())
            if departure:
                root_pose=scan['robot_collision_envelope']['root_pose_m_xyzw'];x,y,z,w=root_pose[3:];yaw=math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
                qualified=qualified and path[1][0]<path[0][0] and path[1][1]==path[0][1] and abs(yaw)<.008 and snapshot.clear(path[0],path[1],aligned=True) and snapshot.clear(path[1],path[1])
            if aligned:
                root_pose=scan['robot_collision_envelope']['root_pose_m_xyzw'];x,y,z,w=root_pose[3:];yaw=math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
                qualified=qualified and snapshot.clear(path[-2],path[-1],aligned=True) and (snapshot.clear(path[-2],path[-2]) or len(path)==2 and abs(yaw)<.008)
        check(f'world-{i}-online_replans_use_only_prior_measured_occupancy',qualified)
        if oriented:
            starts=[e for e in episode['events'] if e.get('outcome')=='range_alignment_started'];ends=[e for e in episode['events'] if e.get('outcome')=='range_alignment_completed']
            alignments=bool(starts) and len(starts)==len(ends)
            for start,end in zip(starts,ends):
                samples=[r['robot_collision_envelope']['root_pose_m_xyzw'][:2] for r in rows if start['step']<=r['step']<=end['step']]
                alignments=alignments and end['step']>start['step'] and abs(end['lateral_error_m'])<.0015 and abs(end['yaw_rad'])<.006 and bool(samples) and all(math.dist(p,start['base_m'])<=.05 for p in [*samples,end['base_m']])
                phases=[e for e in episode['events'] if e.get('outcome')=='range_alignment_phase' and start['step']<=e['step']<=end['step'] and e.get('corrections',0)>0]
                alignments=alignments and all(e['observed_turn_drift_y_m']is not None and abs(e['observed_turn_drift_y_m'])<=.02 and math.isclose(e['lateral_target_y_m'],start['goal_y_m']-e['observed_turn_drift_y_m'],rel_tol=0.,abs_tol=1e-12) for e in phases)
            check(f'world-{i}-bounded_observed_alignment_before_corridor',alignments)
            departures=[e for e in replans if e.get('aligned_departure_segment')];completed_departures=[e for e in episode['events'] if e.get('outcome')=='range_departure_completed']
            if departures:
                check(f'world-{i}-observed_reverse_departure_before_rotation',len(departures)==len(completed_departures) and all(end['step']>start['step'] and math.dist(end['base_m'],start['waypoints_m'][1])<.005 and abs(end['yaw_rad'])<cfg['planner']['aligned_yaw_rad'] for start,end in zip(departures,completed_departures)))
        samples=[r['origin_m'][:2] for r in rows]
        distances=[math.hypot(max(low[0]-p[0],0,p[0]-high[0]),max(low[1]-p[1],0,p[1]-high[1])) for p in samples]
        if not oriented:check(f'world-{i}-sampled_base_clearance_from_actual_unmapped_cart',min(distances)>=.5)
        check(f'world-{i}-whole_experiment_validly_archived_after_recovery',episode['terminal_evaluation'].get('scientifically_valid')is True and episode['terminal_evaluation'].get('status')=='archived')
    if not scene_only:check('two_valid_complete_labs_with_range_recovery',result.get('scientific_valid_episodes')==2 and q.get('operations_completed')is True)
    result.update(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,input_sha256=inputs,scope=__doc__,online_range_workflow_qualified=(not scene_only and all(c['passed'] for c in checks)),scene_only=scene_only,collision_clearance=clearance)
    return result


def write_audit(folder,scene_only=False):
    folder=Path(folder).resolve();result=assess(folder,scene_only);root=Path(__file__).resolve().parents[1];dest=folder/('range-scene-auditor' if scene_only else 'room-plan-auditor');dest.mkdir(exist_ok=True)
    names=['native_range_audit.py','native_footprint.py','range_navigation.py','room_layout.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_support_audit.py','native_control_audit.py','spatial_fem.py','architected_geometry.py']
    sources=[*(root/'labenv'/name for name in names),root/'scripts/build_room_variant.py']
    for source in sources:(dest/source.name).write_bytes(source.read_bytes())
    result['audit_sources_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    (folder/('range-scene-audit.json' if scene_only else 'room-plan-audit.json')).write_text(json.dumps(result,indent=2)+'\n');return result
