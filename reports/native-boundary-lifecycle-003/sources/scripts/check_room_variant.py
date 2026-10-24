"""Independent static binding/route checks; not a native workflow qualification."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from pxr import Usd,UsdGeom

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_layout import expanded,segment_hits
from scripts.build_room_variant import bounds,obstacle_map
from scripts.build_detailed_room import physical_shapes


def check(room,output):
    room=Path(room).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    build=json.loads((room/'build.json').read_text());network=json.loads((room/'station-network.json').read_text());config=json.loads((room/'layout.json').read_text())
    stage=Usd.Stage.Open(str(room/'native-room.usdc'));source=Usd.Stage.Open(str(ROOT/build['source_room']/'native-room.usdc'))
    checks=[]
    def record(name,passed):checks.append(dict(name=name,passed=bool(passed)))
    for group,base in [('source_sha256',ROOT),('input_sha256',ROOT),('output_sha256',room)]:
        record(group+'_intact',all(hashlib.sha256((base/name).read_bytes()).hexdigest()==sha for name,sha in build[group].items()))
    record('self_contained_stage',set(stage.GetUsedLayers())=={stage.GetRootLayer(),stage.GetSessionLayer()})
    before=physical_shapes(source);after=physical_shapes(stage);unchanged=True
    moved={('/World/'+root):xy for name,xy in config['offsets_xy_m'].items() for root in {'preparation':['Bench0','PickSample'],'measurement':['Bench1','TargetTray','DiagnosticSupport'],'compression':['Bench3','CompressionPad','CompressionCrosshead','CompressionGuard'],'archive':['Bench2','TransferPad1']}[name]}
    for name,old in before.items():
        new=after.get(name)
        if new is None:unchanged=False;continue
        old=json.loads(json.dumps(old));new=json.loads(json.dumps(new))
        if name in moved:
            old['attributes'].pop('xformOp:translate',None);new['attributes'].pop('xformOp:translate',None)
        unchanged=unchanged and old==new
    record('all_prior_collision_shapes_and_materials_preserved',unchanged)
    record('only_declared_monitored_obstacle_shapes_added',set(after)-set(before)=={'/World/RoomShell/LayoutObstacle_'+o['id'] for o in config['obstacles']})
    obstacles=obstacle_map(stage);record('declared_route_map_matches_actual_stage',obstacles==build['obstacle_map'])
    limits=build['navigation_bounds_m']
    record('workstation_and_obstacle_footprints_remain_inside_floor',all(all(o['bounds_xy_m'][k]>=limits[k]-1e-6 and o['bounds_xy_m'][k+2]<=limits[k+2]+1e-6 for k in range(2)) for o in obstacles if o['id'].startswith('Bench') or '/LayoutObstacle_'in o['id']))
    ports={s['id']:s for s in network['stations']};backend=json.loads((ROOT/'configs/facilities/native-mobile-backend.json').read_text())
    def center(name):return list(UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath('/World/'+name)).ExtractTranslation())
    target=ports['measurement']['sample_position_m'];pan=center('TargetTray');support=center('DiagnosticSupport')
    record('native_balance_sensor_binding_matches_moved_port',all(abs(a-b)<1e-7 for a,b in zip(pan,[target[0]+backend['balance_pan_center_offset_x_m'],target[1],target[2]-.025])))
    record('native_independent_support_matches_moved_port',all(abs(a-b)<1e-7 for a,b in zip(support,[target[0]+backend['external_support_offset_x_m'],target[1],target[2]-.025+backend['external_support_height_offset_m']])))
    low,high=bounds(stage.GetPrimAtPath('/World/CompressionPad'));port=ports['compression']['sample_position_m']
    record('compression_pad_top_and_position_match_loading_port',abs((low[0]+high[0])/2-port[0])<1e-7 and abs((low[1]+high[1])/2-port[1])<1e-7 and abs(high[2]-network['spatial_instrument']['lower_surface_z_m'])<1e-7)
    low,high=bounds(stage.GetPrimAtPath('/World/TransferPad1'));port=ports['archive']['sample_position_m']
    record('archive_support_matches_sample_bottom',abs((low[0]+high[0])/2-port[0])<1e-7 and abs((low[1]+high[1])/2-port[1])<1e-7 and abs(high[2]-(port[2]-.02))<1e-7)
    radius=network['room']['route_compilation']['transit_radius_m'];half=network['room']['route_compilation']['straight_docking_half_extent_m']
    for route in [network['transfer'],*network['subsequent_transfers'],*network['additional_transfers']]:
        a=ports[route['source']]['dock_xy_m'];b=ports[route['destination']]['dock_xy_m'];points=route['waypoints_m']
        clear=points[0]==[a[0]-.3,a[1]] and points[-2:]==[[b[0]-.3,b[1]],b]
        clear=clear and all(not segment_hits(x,y,expanded(o['bounds_xy_m'],radius)) for x,y in zip(points[:-2],points[1:-1]) for o in obstacles)
        clear=clear and all(not segment_hits(x,y,expanded(o['bounds_xy_m'],half)) for x,y in ((a,points[0]),(points[-2],b)) for o in obstacles)
        record(route['source']+'_to_'+route['destination']+'_continuous_geometry_clearance',clear)
    record('actual_robot_and_sample_initialization_unchanged',all(center(name)==list(UsdGeom.XformCache().GetLocalToWorldTransform(source.GetPrimAtPath('/World/'+name)).ExtractTranslation()) for name in ('Mobile','Arm','PickSample')))
    report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,scope=__doc__,build_sha256=hashlib.sha256((room/'build.json').read_bytes()).hexdigest(),source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),runtime_qualified=False)
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');(output/Path(__file__).name).write_bytes(Path(__file__).read_bytes());return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--room',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=check(a.room,a.output);print(r['status'],len(r['checks']));raise SystemExit(0 if r['status']=='passed' else 1)
