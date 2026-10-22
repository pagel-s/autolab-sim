"""Independent range/unknown-obstacle evidence layered on room science audits.

Native ray returns are checked analytically against the actual private cart
collider. The planner is checked against released endpoint occupancy, while
physical custody/contact/archive science remain separate requirements.
"""
import hashlib
import json
import math
from pathlib import Path
from pxr import Usd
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
    for i in range(q['num_envs']):
        rows=[json.loads(line) for line in bind(base/f'range-scans-world-{i}.jsonl').read_text().splitlines() if line];valid=bool(rows);unknown=0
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
        check(f'world-{i}-real_range_returns_match_physical_cart',valid and unknown>=5)
        check(f'world-{i}-latest_observer_scan_matches_actual_journal',read(base/f'range-scan-world-{i}.json')==rows[-1])
        check(f'world-{i}-no_invented_initial_map_pose',math.dist(rows[0]['origin_m'][:2],network['stations'][0]['dock_xy_m'])<.01)
        if scene_only:continue
        episode=next(e for e in q['completed_episodes'] if e['id']==i);replans=[e for e in episode['events'] if e.get('outcome')=='range_replanned'];memory=OnlineMap(cfg)
        states={}
        # Scan 1 is the private initialization probe, not a planner update.
        for row in rows[1:]:
            memory.update([r['hit']['point_m'] for r in row['rays'] if r['hit']]);states[row['scan_id']]=[list(c) for c in sorted(memory.cells)]
        qualified=bool(replans)
        for event in replans:
            cells=states.get(event['scan_id']);path=event['waypoints_m'];scan=next((r for r in rows if r['scan_id']==event['scan_id']),None)
            qualified=qualified and cells==event['occupied_cells'] and scan is not None and scan['step']<=event['step'] and path[0]==event['start_m'] and path[-1]==event['goal_m']
            snapshot=OnlineMap(cfg);snapshot.cells={tuple(c) for c in event['occupied_cells']}
            qualified=qualified and len(path)>2 and all(not segment_hits(a,b,r) for a,b in zip(path,path[1:]) for r in snapshot.blockers())
        check(f'world-{i}-online_replans_use_only_prior_measured_occupancy',qualified)
        samples=[r['origin_m'][:2] for r in rows]
        distances=[math.hypot(max(low[0]-p[0],0,p[0]-high[0]),max(low[1]-p[1],0,p[1]-high[1])) for p in samples]
        check(f'world-{i}-sampled_base_clearance_from_actual_unmapped_cart',min(distances)>=.5)
        check(f'world-{i}-whole_experiment_validly_archived_after_recovery',episode['terminal_evaluation'].get('scientifically_valid')is True and episode['terminal_evaluation'].get('status')=='archived')
    if not scene_only:check('two_valid_complete_labs_with_range_recovery',result.get('scientific_valid_episodes')==2 and q.get('operations_completed')is True)
    result.update(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,input_sha256=inputs,scope=__doc__,online_range_workflow_qualified=(not scene_only and all(c['passed'] for c in checks)),scene_only=scene_only)
    return result


def write_audit(folder,scene_only=False):
    folder=Path(folder).resolve();result=assess(folder,scene_only);root=Path(__file__).resolve().parents[1];dest=folder/('range-scene-auditor' if scene_only else 'room-plan-auditor');dest.mkdir(exist_ok=True)
    names=['native_range_audit.py','range_navigation.py','room_layout.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_control_audit.py','spatial_fem.py','architected_geometry.py']
    sources=[*(root/'labenv'/name for name in names),root/'scripts/build_room_variant.py']
    for source in sources:(dest/source.name).write_bytes(source.read_bytes())
    result['audit_sources_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    (folder/('range-scene-audit.json' if scene_only else 'room-plan-audit.json')).write_text(json.dumps(result,indent=2)+'\n');return result
