"""Add a physical unmapped cart after freezing the nominal room map.

Construction only. The private build manifest records the cart geometry; the
runtime planner receives only nominal map geometry and measured ray endpoints.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from pxr import Usd,UsdGeom,UsdPhysics,UsdShade,Gf
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_room_variant import obstacle_map,bounds
from labenv.range_navigation import validate_config
from labenv.room_scientific import validate_room_network
from labenv.room_layout import compile_routes


def build(source,output):
    source=Path(source).resolve();output=Path(output).resolve();network=json.loads((source/'station-network.json').read_text())
    stage=Usd.Stage.Open(Usd.Stage.Open(str(source/'native-room.usdc')).Flatten());nominal=obstacle_map(stage);low,high=bounds(stage.GetPrimAtPath('/World/RoomVisual/Floor'))
    compression=next(s for s in network['stations'] if s['id']=='compression');old_dock=list(compression['dock_xy_m']);compression['dock_xy_m'][0]-=.02
    # The corrected dock deposited accurately, but the 180 mm retract target
    # was outside the current arm/controller workspace. Reuse the 140 mm
    # loading approach clearance, already reached in that execution.
    compression['placement_retract_offset_m']=.14
    compression['pickup_approach_offset_m']=.14
    # The former port left only ~35 mm at a stabilizer against the pedestal.
    # Retain the 40 mm guard and yaw envelope by moving the actual commanded
    # port 20 mm backward, not by reducing clearance or changing the cart.
    from scripts.build_room_variant import translate
    translate(stage,'/World/RoomVisual/Dock_compression',[-.02,0.])
    network=compile_routes(network,nominal,[low[0],low[1],high[0],high[1]])
    known=[]
    for name in [*(f'Bench{i}' for i in range(8)),'RoomShell']:
        for prim in Usd.PrimRange(stage.GetPrimAtPath('/World/'+name)):
            if prim.HasAPI(UsdPhysics.CollisionAPI):
                a,b=bounds(prim);known.append(dict(path=str(prim.GetPath()),bounds_xyz_m=[*a,*b]))
    network['online_navigation']=validate_config(dict(schema_version='native-range-navigation-4',
        nominal_map=dict(bounds_xy_m=[low[0],low[1],high[0],high[1]],rectangles_xy_m=[r['bounds_xy_m'] for r in nominal],colliders_xyz_m=[r['bounds_xyz_m'] for r in known]),
        sensor=dict(range_m=3.,height_m=.38,angular_step_degrees=2,period_steps=80,min_range_m=.05),
        planner=dict(grid_m=.1,robot_radius_m=.55,guard_margin_m=.04,max_replans=16,lookahead_m=1.3,endpoint_grid_m=.01,aligned_yaw_rad=.02)))
    cart=dict(path='/World/RoomShell/UnmappedServiceCart',center_m=[3.1,2.,.45],size_m=[.5,.45,.9])
    shape=UsdGeom.Cube.Define(stage,cart['path']);shape.CreateSizeAttr(1.);shape.AddTranslateOp().Set(Gf.Vec3d(*cart['center_m']));shape.AddScaleOp().Set(Gf.Vec3f(*cart['size_m']))
    shape.CreateExtentAttr([Gf.Vec3f(-.5),Gf.Vec3f(.5)]);UsdPhysics.CollisionAPI.Apply(shape.GetPrim());UsdShade.MaterialBindingAPI.Apply(shape.GetPrim()).Bind(UsdShade.Material(stage.GetPrimAtPath('/World/RoomLooks/room_teal')))
    # GPU filtered contact views support a kinematic rigid body, not this
    # otherwise identical static shape. Its transform remains fixed throughout.
    UsdPhysics.RigidBodyAPI.Apply(shape.GetPrim()).CreateKinematicEnabledAttr(True)
    UsdPhysics.MassAPI.Apply(shape.GetPrim()).CreateMassAttr(30.)
    network['contact_partners'].append('RoomShell/UnmappedServiceCart')
    validate_room_network(network);output.mkdir(parents=True,exist_ok=False);stage.Flatten().Export(str(output/'native-room.usdc'));(output/'station-network.json').write_text(json.dumps(network,indent=2)+'\n')
    paths=[Path(__file__),ROOT/'labenv/range_navigation.py',ROOT/'labenv/room_layout.py',source/'native-room.usdc',source/'station-network.json'];result=dict(status='built_unqualified',scope=__doc__,unmapped_obstacle=cart,nominal_collider_sources=known,
        compression_dock_adjustment=dict(original_xy_m=old_dock,qualified_target_xy_m=compression['dock_xy_m'],reason='Former port cannot certify the preserved 40 mm own-collider/yaw guard against the fixed pedestal. Commanded dock and visual marker moved 20 mm backward; instrument/sample targets and cart unchanged. New physical qualification required.'),
        compression_retraction_adjustment=dict(offset_m=.14,prior_offset_m=.18,reason='Attempt 006 deposited at the correct target but failed the higher arm retraction. Reuse the reached 140 mm loading approach; specimen target, instrument geometry and contact requirements unchanged. Needs new physical qualification.'),
        compression_pickup_approach_adjustment=dict(offset_m=.14,prior_offset_m=.18,reason='Apply the same declared reachable hover clearance during subsequent archive pickup; no sample relocation or custody bypass. Needs full workflow qualification.'),
        cart_physics='Fixed kinematic rigid body; unchanged geometry, no scripted cart movement. Engineering mass 30 kg, inactive for kinematic response.',
        input_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths},output_sha256={name:hashlib.sha256((output/name).read_bytes()).hexdigest() for name in ('native-room.usdc','station-network.json')})
    (output/'build.json').write_text(json.dumps(result,indent=2)+'\n');return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=ROOT/'reports/native-room-variant-compact-template-004');p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(build(a.source,a.output)['status'])
