"""Compile translated device/port geometry and declared-obstacle native routes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from pxr import Gf,Usd,UsdGeom,UsdPhysics,UsdShade

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_layout import PORTS,validate_layout,translated_network,compile_routes
from labenv.room_scientific import validate_room_network

ROOTS={'preparation':['Bench0','PickSample'],'measurement':['Bench1','TargetTray','DiagnosticSupport'],
       'compression':['Bench3','CompressionPad','CompressionCrosshead','CompressionGuard'],
       'archive':['Bench2','TransferPad1']}


def bounds(prim):
    matrix=UsdGeom.XformCache().GetLocalToWorldTransform(prim)
    if prim.IsA(UsdGeom.Cube):half=[UsdGeom.Cube(prim).GetSizeAttr().Get()/2]*3
    elif prim.IsA(UsdGeom.Cylinder):
        shape=UsdGeom.Cylinder(prim);half=[shape.GetRadiusAttr().Get()]*3
        half['XYZ'.index(shape.GetAxisAttr().Get())]=shape.GetHeightAttr().Get()/2
    else:raise ValueError('Unqualified navigation collider primitive '+str(prim.GetTypeName()))
    points=[matrix.Transform(Gf.Vec3d(x,y,z)) for x in (-half[0],half[0]) for y in (-half[1],half[1]) for z in (-half[2],half[2])]
    return [min(p[k] for p in points) for k in range(3)],[max(p[k] for p in points) for k in range(3)]


def translate(stage,path,delta):
    prim=stage.GetPrimAtPath(path)
    if not prim:raise ValueError('Missing physical port root '+path)
    xform=UsdGeom.Xformable(prim);op=next((o for o in xform.GetOrderedXformOps() if o.GetOpType()==UsdGeom.XformOp.TypeTranslate),None)
    if op is None:op=xform.AddTranslateOp();op.Set(Gf.Vec3d(0,0,0))
    op.Set(op.Get()+Gf.Vec3d(delta[0],delta[1],0))


def obstacle_map(stage):
    records=[]
    for name in [*(f'Bench{i}' for i in range(8)),'RoomShell']:
        shapes=[]
        for prim in Usd.PrimRange(stage.GetPrimAtPath('/World/'+name)):
            if prim.HasAPI(UsdPhysics.CollisionAPI):
                low,high=bounds(prim)
                if high[2]>.03 and low[2]<.65:shapes.append((str(prim.GetPath()),low,high))
        if name=='RoomShell':
            records.extend(dict(id=path,bounds_xy_m=[low[0],low[1],high[0],high[1]]) for path,low,high in shapes)
        elif shapes:
            records.append(dict(id=name,bounds_xy_m=[min(s[1][0] for s in shapes),min(s[1][1] for s in shapes),max(s[2][0] for s in shapes),max(s[2][1] for s in shapes)]))
    return records


def build(source,config_path,output):
    source=Path(source).resolve();config_path=Path(config_path).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    config=validate_layout(json.loads(config_path.read_text()));network=json.loads((source/'station-network.json').read_text())
    stage=Usd.Stage.Open(Usd.Stage.Open(str(source/'native-room.usdc')).Flatten())
    original_network=network;network=translated_network(network,config)
    for name in PORTS:
        delta=config['offsets_xy_m'][name]
        for root in ROOTS[name]:translate(stage,'/World/'+root,delta)
        translate(stage,'/World/RoomVisual/Dock_'+name,delta)
    for obstacle in config['obstacles']:
        cube=UsdGeom.Cube.Define(stage,'/World/RoomShell/LayoutObstacle_'+obstacle['id']);cube.CreateSizeAttr(1.)
        cube.AddTranslateOp().Set(Gf.Vec3d(*obstacle['center_m']));cube.AddScaleOp().Set(Gf.Vec3f(*obstacle['size_m']))
        cube.CreateExtentAttr([Gf.Vec3f(-.5),Gf.Vec3f(.5)]);UsdPhysics.CollisionAPI.Apply(cube.GetPrim())
        UsdShade.MaterialBindingAPI.Apply(cube.GetPrim()).Bind(UsdShade.Material(stage.GetPrimAtPath('/World/RoomLooks/room_teal')))
    floor=bounds(stage.GetPrimAtPath('/World/RoomVisual/Floor'));rectangle=[floor[0][0],floor[0][1],floor[1][0],floor[1][1]]
    obstacles=obstacle_map(stage)
    for obstacle in obstacles:
        if obstacle['id'].startswith('Bench') or '/LayoutObstacle_'in obstacle['id']:
            box=obstacle['bounds_xy_m']
            if any(box[k]<rectangle[k]-1e-6 or box[k+2]>rectangle[k+2]+1e-6 for k in range(2)):
                raise ValueError('Workstation/obstacle footprint leaves the actual room floor')
    network=compile_routes(network,obstacles,rectangle);validate_room_network(network)
    # Moving a whole port must move the physical load pad and the actual
    # instrument assembly with it. No runtime robot/sample pose fix is added.
    original_stage=Usd.Stage.Open(str(source/'native-room.usdc'));checks=[]
    for name in PORTS:
        delta=config['offsets_xy_m'][name]
        for root in ROOTS[name]:
            before=UsdGeom.XformCache().GetLocalToWorldTransform(original_stage.GetPrimAtPath('/World/'+root)).ExtractTranslation()
            after=UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath('/World/'+root)).ExtractTranslation()
            checks.append(dict(name=root+'_exact_declared_translation',passed=all(abs(after[k]-before[k]-(delta[k] if k<2 else 0))<1e-8 for k in range(3))))
    checks.append(dict(name='preserved_robot_joint_and_source_sample_initialization',passed=all(stage.GetPrimAtPath('/World/'+root).GetAttribute('xformOp:translate').Get()==original_stage.GetPrimAtPath('/World/'+root).GetAttribute('xformOp:translate').Get() for root in ('Mobile','Arm','PickSample'))))
    if not all(c['passed'] for c in checks):raise RuntimeError('Port geometry/configuration translation mismatch')
    stage.Flatten().Export(str(output/'native-room.usdc'));(output/'station-network.json').write_text(json.dumps(network,indent=2)+'\n')
    shutil.copyfile(config_path,output/'layout.json')
    for path in [*source.glob('geometry-*.json'),*source.glob('nominal-specimens.json')]:shutil.copyfile(path,output/path.name)
    files=[Path(__file__),ROOT/'labenv/room_layout.py']
    for path in files:(output/path.name).write_bytes(path.read_bytes())
    report=dict(status='built_unqualified',scope=__doc__,checks=checks,configuration=config,obstacle_map=obstacles,navigation_bounds_m=rectangle,
        source_room=str(source.relative_to(ROOT)),original_port_count=len(original_network['stations']),route_compilation=network['room']['route_compilation'],
        source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        input_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (config_path,source/'native-room.usdc',source/'station-network.json')},
        output_sha256={name:hashlib.sha256((output/name).read_bytes()).hexdigest() for name in ('native-room.usdc','station-network.json','layout.json')})
    (output/'build.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=ROOT/'reports/native-detailed-room-template-003');p.add_argument('--layout',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=build(a.source,a.layout,a.output);print(r['status'],len(r['checks']),r['route_compilation']['routes'])
