"""Bind a completed native room workflow to its compiled layout and actual detour.

Trajectory clearance is sampled evidence; the native workflow's per-step contact
monitoring is separate. This is declared-map navigation, not unexpected-obstacle
perception, learned control, or a guarantee for arbitrary room configurations.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
from pxr import Usd

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_room_variant import obstacle_map


def point_distance(point,rectangle):
    return math.hypot(max(rectangle[0]-point[0],0.,point[0]-rectangle[2]),
                      max(rectangle[1]-point[1],0.,point[1]-rectangle[3]))


def audit(run,template,output):
    run=Path(run).resolve();template=Path(template).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    inputs={};checks=[]
    def raw(path):
        path=Path(path);data=path.read_bytes();inputs[str(path.relative_to(ROOT))]=hashlib.sha256(data).hexdigest();return data
    def read(path):return json.loads(raw(path))
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    base=run/'session/physical';root=read(run/'qualification.json');owner=read(run/'session/session.json');physical=read(base/'qualification.json')
    core=read(run/'spatial-room-audit.json');build=read(template/'build.json');network=read(base/'station-network.json')
    check('full_native_variant_workflow_and_core_audit_passed',root.get('status')=='executed' and root.get('stage')=='workflow'
        and owner.get('status')=='completed' and owner.get('returncode')==0 and owner.get('shutdown',{}).get('stopped') is True
        and physical.get('status')=='evaluated' and physical.get('gpu_dynamics_enabled') is True
        and core.get('status')=='passed' and bool(core.get('checks')) and all(c.get('passed')is True for c in core['checks'])
        and core.get('scientific_valid_episodes')==physical.get('num_envs') and physical.get('num_envs',0)>=2)
    bound=bool(core.get('input_sha256'))
    for name,sha in core.get('input_sha256',{}).items():bound=bound and hashlib.sha256(raw(run/name)).hexdigest()==sha
    for name,sha in core.get('audit_sources_sha256',{}).items():bound=bound and hashlib.sha256(raw(run/'spatial-room-auditor'/name)).hexdigest()==sha
    check('independent_core_audit_bound_to_original_evidence',bound)
    for source_name,frozen in [('native-room.usdc','frozen-template.usdc'),('station-network.json','frozen-station-network.json')]:
        expected=build['output_sha256'][source_name]
        check(source_name+'_actual_native_input_matches_compiled_scene',hashlib.sha256(raw(template/source_name)).hexdigest()==expected
            and hashlib.sha256(raw(run/'session'/frozen)).hexdigest()==expected and owner['scene_input_sha256'][frozen]==expected)
    config=read(template/'layout.json');check('compiled_layout_configuration_preserved',config==build['configuration']==network.get('room',{}).get('layout_configuration'))
    check('executed_builder_sources_preserved',all(hashlib.sha256(raw(template/Path(name).name)).hexdigest()==sha for name,sha in build['source_sha256'].items()))
    stage=Usd.Stage.Open(str(run/'session/frozen-template.usdc'));actual_map=obstacle_map(stage)
    check('declared_navigation_map_is_actual_frozen_physical_geometry',actual_map==build['obstacle_map'])
    named={s['id']:s for s in network['stations']};routes=[network['transfer'],*network['subsequent_transfers']]
    track=[json.loads(line) for line in raw(base/'trajectory.jsonl').splitlines() if line]
    summaries=[]
    for episode in physical.get('completed_episodes',[]):
        i=episode['id'];events=episode['events'];prefix=f'world-{i}-'
        expected=[point for route in routes for point in route['waypoints_m']]
        commands=[e['command'] for e in events if e.get('action')=='navigate']
        actual=[command['goal'] for command in commands]
        check(prefix+'every_commanded_waypoint_matches_compiled_route',actual==expected)
        reached=[e for e in events if e.get('outcome') in ('waypoint','docked')]
        check(prefix+'actual_navigation_reached_each_waypoint',len(reached)==len(commands) and all(e['error_m']<=.0051 for e in reached))
        deposits=[e for e in events if e.get('outcome')=='verified_deposit']
        check(prefix+'moved_instrument_ports_received_actual_specimen',len(deposits)==3 and {e['station'] for e in deposits}=={'measurement','compression','archive'}
            and all(e['error_m']<=.01 and e['support_force_N']>.005 for e in deposits))
        points=[(frame['steps'],world['base_m'][:2],world.get('command',{})) for frame in track for world in frame['worlds'] if world['id']==i and world.get('epoch',0)==episode['epoch']]
        check(prefix+'actual_native_sampled_trajectory_present',len(points)>10 and len({tuple(point) for _,point,_ in points})>10)
        obstacle_clearance={}
        for obstacle in actual_map:
            if '/LayoutObstacle_'not in obstacle['id']:continue
            distance=min(point_distance(point,obstacle['bounds_xy_m']) for _,point,_ in points)
            obstacle_clearance[obstacle['id']]=distance
        check(prefix+'sampled_base_path_clears_declared_cart_proxy',all(distance>=.4 for distance in obstacle_clearance.values()))
        detours=[r for r in network['room']['route_compilation']['routes'] if r['straight_transit_blocked'] and (r['source'],r['destination']) in {(x['source'],x['destination']) for x in routes}]
        check(prefix+'declared_detour_was_not_only_planning_metadata',all(all(any(math.dist(point,waypoint)<.06 for _,point,_ in points) for waypoint in next(x['waypoints_m'] for x in routes if x['source']==r['source'] and x['destination']==r['destination'])) for r in detours))
        check(prefix+'per_step_native_workstation_contact_monitor_passed',0<=physical['peak_workstation_contact_N'][i]<=1. and 'RoomShell'in physical['contact_monitoring']['partners'])
        summaries.append(dict(world=i,sampled_base_positions=len(points),cart_clearance_m=obstacle_clearance,compiled_detours=len(detours),scientifically_valid=episode['terminal_evaluation']['scientifically_valid']))
    check('all_requested_worlds_covered',len(summaries)==physical['num_envs'])
    source_network=read(ROOT/build['source_room']/'station-network.json')
    check('same_sample_and_process_contract_across_layouts',set(named)=={'preparation','measurement','compression','archive'}
        and network['spatial_instrument']==source_network['spatial_instrument'] and network['spatial_architectures']==source_network['spatial_architectures'])
    files=[Path(__file__),ROOT/'scripts/build_room_variant.py',ROOT/'labenv/room_layout.py']
    for path in files:(output/path.name).write_bytes(path.read_bytes())
    report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,worlds=summaries,input_sha256=inputs,
        audit_sources_sha256={path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in files},scope=__doc__)
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--template',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit(a.run,a.template,a.output);print(result['status'],len(result['checks']));raise SystemExit(0 if result['status']=='passed' else 1)
