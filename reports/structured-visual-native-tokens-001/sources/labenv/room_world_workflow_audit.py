"""Complete heterogeneous room qualification, beyond scene initialization.

Reference public controllers, three actual handoffs, native 3D material jobs and
independent scientific scores. Declared-map navigation, not online perception.
"""
import hashlib
import json
import math
from pathlib import Path
from pxr import Usd
from .room_plan_audit import audit_run
from .room_worlds import load_bundle
from scripts.build_room_variant import obstacle_map


def audit(folder):
    folder=Path(folder).resolve();base=folder/'session/physical';result=audit_run(folder);checks=result['checks'];inputs=result['input_sha256']
    def bind(path):
        path=Path(path).resolve();inputs[str(path.relative_to(folder))]=hashlib.sha256(path.read_bytes()).hexdigest();return path.read_bytes()
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    data=json.loads(bind(base/'qualification.json'));bundle=load_bundle(folder/'session/frozen-worlds/worlds.json',data['num_envs'])
    samples=[json.loads(line) for line in bind(base/'trajectory.jsonl').splitlines() if line]
    for episode in data['completed_episodes']:
        i=episode['id'];network=bundle['networks'][i];events=episode['events'];routes=[network['transfer'],*network['subsequent_transfers']]
        commanded=[e['command']['goal'] for e in events if e.get('action')=='navigate'];wanted=[point for route in routes for point in route['waypoints_m']]
        arrived=[e for e in events if e.get('outcome')in('waypoint','docked')]
        check(f'world-{i}-own_room_routes_actually_delivered',commanded==wanted and len(arrived)==len(wanted) and all(e['error_m']<=.0051 for e in arrived))
        deposits=[e for e in events if e.get('outcome')=='verified_deposit']
        check(f'world-{i}-all_three_actual_handoffs',len(deposits)==3 and [e['station'] for e in deposits]==['measurement','compression','archive'])
        points=[w['base_m'][:2] for frame in samples for w in frame['worlds'] if w['id']==i]
        check(f'world-{i}-finite_observed_native_base_trajectory',len(points)>10 and all(len(p)==2 and all(type(v)in(int,float) and math.isfinite(v) for v in p) for p in points))
        geometry=obstacle_map(Usd.Stage.Open(str(bundle['templates'][i])))
        clearance=[]
        for obstacle in geometry:
            if '/LayoutObstacle_'not in obstacle['id']:continue
            x0,y0,x1,y1=obstacle['bounds_xy_m']
            clearance.append(min(math.hypot(max(x0-p[0],0,p[0]-x1),max(y0-p[1],0,p[1]-y1)) for p in points))
        check(f'world-{i}-sampled_path_clears_own_declared_obstacles',all(distance>=.4 for distance in clearance))
    check('every_distinct_room_closed_scientifically_valid',len(data['completed_episodes'])==data['num_envs']>=4 and result.get('scientific_valid_episodes')==data['num_envs'] and data.get('operations_completed')is True)
    result['heterogeneous_workflow_qualified']=all(c['passed'] for c in checks);result['status']='passed' if result['heterogeneous_workflow_qualified'] else 'failed';result['execution_integrity_passed']=all(c['passed'] for c in checks)
    result['scope']=__doc__;return result


def write_audit(folder):
    folder=Path(folder).resolve();result=audit(folder);root=Path(__file__).resolve().parents[1];dest=folder/'room-plan-auditor';dest.mkdir(exist_ok=True)
    sources=[Path(__file__),*(root/'labenv'/name for name in ('room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_control_audit.py','spatial_fem.py','architected_geometry.py','room_worlds.py')),root/'scripts/audit_room_world_scene.py',root/'scripts/build_room_variant.py']
    for source in sources:(dest/source.name).write_bytes(source.read_bytes())
    result['audit_sources_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    (folder/'room-plan-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result
