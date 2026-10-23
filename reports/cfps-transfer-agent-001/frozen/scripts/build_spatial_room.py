"""Build a four-port furnished room for actual spatial compression integration.

Preparation, force balance, guarded compression and archive occupy reachable
ports along one circulation aisle. Three instruments on the opposite side and
quarantine remain available geometry. Construction is not physical qualification.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from pxr import Usd,UsdGeom,UsdPhysics,UsdShade,Gf,Sdf

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_scientific import validate_room_network


def build(output):
    out=Path(output).resolve();out.mkdir(parents=True,exist_ok=False)
    (out/'builder-source.py').write_bytes(Path(__file__).read_bytes())
    source=ROOT/'reports/native-room-template-006/native-room.usdc'
    stage=Usd.Stage.Open(Usd.Stage.Open(str(source)).Flatten())
    def translate(path,offset):
        p=stage.GetPrimAtPath(path);x=UsdGeom.Xformable(p)
        op=next((op for op in x.GetOrderedXformOps() if op.GetOpType()==UsdGeom.XformOp.TypeTranslate),None)
        if op is None:x.AddTranslateOp().Set(Gf.Vec3d(*offset))
        else:op.Set(op.Get()+Gf.Vec3d(*offset))
    for i,delta in [(0,(1.3,0,0)),(1,(1.3,0,0)),(2,(1.3,2.,0)),(4,(0,-2.,0)),(5,(0,-1.,0)),(6,(-6.,6.,0)),(7,(2.,0,0))]:translate(f'/World/Bench{i}',delta)
    for name,delta in [('PickSample',(1.3,0,0)),('TargetTray',(1.3,0,0)),('DiagnosticSupport',(1.3,0,0)),('TransferPad1',(1.3,2.,0))]:translate('/World/'+name,delta)
    def body(path,mass=100.):
        p=UsdGeom.Xform.Define(stage,path).GetPrim();UsdPhysics.RigidBodyAPI.Apply(p).CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(p).CreateMassAttr(mass);p.AddAppliedSchema('PhysxContactReportAPI')
        p.CreateAttribute('physxContactReport:threshold',Sdf.ValueTypeNames.Float).Set(0.)
        return p
    def box(path,pos,size,material='room_steel',collision=True):
        c=UsdGeom.Cube.Define(stage,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size))
        UsdShade.MaterialBindingAPI.Apply(c.GetPrim()).Bind(UsdShade.Material(stage.GetPrimAtPath('/World/RoomLooks/'+material)))
        if collision:UsdPhysics.CollisionAPI.Apply(c.GetPrim())
        return c.GetPrim()
    stage.RemovePrim('/World/Bench3');body('/World/Bench3')
    # The compression frame stands on an engineering pedestal. Its loading bed
    # is 0.824 m high; the arm can approach from the same clear aisle as benches.
    box('/World/Bench3/Pedestal',(4.15,5.,.275),(.70,.779,.55),'room_dark')
    device=UsdGeom.Xform.Define(stage,'/World/Bench3/Device')
    device.GetPrim().GetReferences().AddReference(str(ROOT/'assets/compression_guarded.usda'))
    device.AddTranslateOp().Set(Gf.Vec3d(4.15,5.,.55));device.AddRotateZOp().Set(-90.)
    joints=[]
    for p in Usd.PrimRange(device.GetPrim()):
        if p.IsA(UsdPhysics.Joint):joints.append(p.GetPath())
        for api in (UsdPhysics.RigidBodyAPI,UsdPhysics.MassAPI):
            if p.HasAPI(api):p.RemoveAPI(api)
    for path in joints:stage.RemovePrim(path)
    stage.GetPrimAtPath('/World/Bench3/Device/Base/lowerPlaten').SetActive(False)
    stage=Usd.Stage.Open(stage.Flatten())
    # Split real actuator/guard geometry out of the furniture compound body.
    for name,source_name,position,mass in [('CompressionCrosshead','Crosshead',(4.15,5.,1.75),15.),
                                          ('CompressionGuard','Guard',(3.72,5.,1.99),3.)]:
        old=f'/World/Bench3/Device/{source_name}';new='/World/'+name
        Sdf.CopySpec(stage.GetRootLayer(),old,stage.GetRootLayer(),new);stage.RemovePrim(old)
        p=stage.GetPrimAtPath(new);body(new,mass)
        x=UsdGeom.Xformable(p);next(op for op in x.GetOrderedXformOps() if op.GetOpType()==UsdGeom.XformOp.TypeTranslate).Set(Gf.Vec3d(*position));x.AddRotateZOp().Set(-90.)
    stage.RemovePrim('/World/CompressionCrosshead/upperPlaten')
    box('/World/CompressionCrosshead/upperPlaten',(0.,-.0975,-.16),(.07,.07,.006))
    # Only the duplicate rigid specimen proxy is filtered from the process
    # crosshead. Robot and guard contacts remain physical and monitored.
    UsdPhysics.FilteredPairsAPI.Apply(stage.GetPrimAtPath('/World/CompressionCrosshead')).CreateFilteredPairsRel().SetTargets(['/World/PickSample'])
    pad=box('/World/CompressionPad',(4.0525,5.,.821),(.07,.07,.006));UsdPhysics.RigidBodyAPI.Apply(pad).CreateKinematicEnabledAttr(True)
    UsdPhysics.MassAPI.Apply(pad).CreateMassAttr(10.);pad.AddAppliedSchema('PhysxContactReportAPI');pad.CreateAttribute('physxContactReport:threshold',Sdf.ValueTypeNames.Float).Set(0.)
    box('/World/Bench3/LoadcellPedestal',(4.0525,5.,.7965),(.05,.05,.043))
    stage.RemovePrim('/World/RoomShell');body('/World/RoomShell')
    box('/World/RoomShell/BackWall',(3.,9.,1.6),(12.,.12,3.2),'room_white')
    box('/World/RoomShell/LeftWall',(-3.,4.,1.6),(.12,10.,3.2),'room_white')
    for k in range(7):box(f'/World/RoomShell/Cabinet{k}',(-2.+1.65*k,8.86,2.25),(1.45,.22,.9),'room_dark')
    stage.RemovePrim('/World/RoomVisual')
    box('/World/RoomVisual/Floor',(3.,4.,-.049),(12.,10.,.1),'room_floor',False)
    for k in range(13):box(f'/World/RoomVisual/TileX{k}',(-3.+k,4.,.002),(.006,10.,.002),'room_steel',False)
    for k in range(11):box(f'/World/RoomVisual/TileY{k}',(3.,-1.+k,.002),(12.,.006,.002),'room_steel',False)
    stations=[]
    for name,y,target,height in [('preparation',1.,[3.85,.9,.856],.82),('measurement',3.,[3.85,3.2,.936],.82),
                                  ('compression',5.,[4.0525,5.,.844],.824),('archive',7.,[3.85,7.2,.856],.82)]:
        stations.append(dict(id=name,bench_center_m=[4.3,y,height/2],bench_size_m=[1.,1.4,height],sample_position_m=target,dock_xy_m=[3.3,y]))
        box('/World/RoomVisual/Dock_'+name,(3.3,y,.003),(.7,.85,.003),'room_teal',False)
    def route(a,b):
        first=next(s for s in stations if s['id']==a);last=next(s for s in stations if s['id']==b)
        y0=first['dock_xy_m'][1];y1=last['dock_xy_m'][1]
        return dict(source=a,destination=b,waypoints_m=[[3.,y0],[2.8,y0],[2.8,y1-.5 if y1>y0 else y1+.5],[3.15,y1],[3.3,y1]])
    network=dict(schema_version='physical-station-network-1',id='materials-spatial-four-port-room-v1',stations=stations,
        transfer=route('preparation','measurement'),subsequent_transfers=[route('measurement','compression'),route('compression','archive')],
        additional_transfers=[route('compression','measurement'),route('measurement','archive')],
        transport_tcp_offset_m=[.3,0.,.95],environment_spacing_m=14.,dock_staging_clearance_m=.3,
        contact_partners=[f'Bench{i}' for i in range(8)]+['RoomShell','CompressionPad','CompressionCrosshead','CompressionGuard','TargetTray','DiagnosticSupport','TransferPad1'],
        observer_camera=dict(eye_m=[12.,-6.,9.],target_m=[2.5,4.,.75],resolution_px=[1200,900]),
        spatial_instrument=dict(station='compression',archive_station='archive',pad_prim='CompressionPad',crosshead_prim='CompressionCrosshead',
            lower_surface_z_m=.824,open_crosshead_z_m=1.75,upper_offset_z_m=-.16,
            material=dict(young_pa=50000.,poisson=.3,cells=5),representation='rigid_handling_proxy_with_separate_spatial_process'),
        compression_guard=dict(prim='CompressionGuard',open_z_m=1.99,closed_z_m=1.09),
        room=dict(size_m=[12.,10.],physical_route=['preparation','measurement','compression','archive'],
            workstations=[dict(id=name,process_connected=name in {'preparation','measurement','compression','archive'}) for name in ['preparation','measurement','compression','archive','printer_a','printer_b','supplies','quarantine']],
            geometry_status='Reference-inspired engineering room and instrument loading adaptation; not calibrated hardware',
            process_limits='Separate rigid handling and spatial FEM process representations; no deformable grasping, printing, plasticity or fracture'))
    validate_room_network(network)
    for prim in stage.Traverse():
        if prim.IsA(UsdGeom.Cube):
            c=UsdGeom.Cube(prim);h=c.GetSizeAttr().Get()/2;c.GetExtentAttr().Set([Gf.Vec3f(-h,-h,-h),Gf.Vec3f(h,h,h)])
    path=out/'native-room.usdc';stage.Flatten().Export(str(path));(out/'station-network.json').write_text(json.dumps(network,indent=2)+'\n')
    report=dict(status='built_unqualified',scope=__doc__,template_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),source,ROOT/'assets/compression_guarded.usda',ROOT/'labenv/room_scientific.py']},
        room=network['room'],collider_count=sum(p.HasAPI(UsdPhysics.CollisionAPI) for p in stage.Traverse()))
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(build(a.output),indent=2))
