"""Compose a furnished room around the native mobile robot and working load ports.

The first physical route serves preparation, force balance and archive. The other
five workstations have collision geometry but their process jobs are not connected
yet. Asset construction is not qualification of reach, transport or science.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from pxr import Usd,UsdGeom,UsdPhysics,UsdShade,Gf,Sdf

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.physical_facility import validate_station_network


def build(output):
    output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    (output/'builder-source.py').write_bytes(Path(__file__).read_bytes())
    original=ROOT/'reports/native-lab-template-001/native-lab.usdc'
    scene=Usd.Stage.Open(str(original)).Flatten();stage=Usd.Stage.Open(scene)
    materials={}
    for name,color,rough,metal in [('room_floor',(.38,.44,.46),.65,0.),('room_white',(.78,.82,.83),.4,.05),
        ('room_dark',(.035,.07,.085),.4,.15),('room_steel',(.45,.53,.58),.25,.75),('room_teal',(.01,.33,.40),.35,.1)]:
        mat=UsdShade.Material.Define(stage,'/World/RoomLooks/'+name);shader=UsdShade.Shader.Define(stage,mat.GetPath().AppendChild('Shader'))
        shader.CreateIdAttr('UsdPreviewSurface');shader.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(color)
        shader.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(rough);shader.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(metal)
        mat.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(),'surface');materials[name]=mat
    def box(path,position,size,material='room_white',collision=True):
        shape=UsdGeom.Cube.Define(stage,path);shape.CreateSizeAttr(1)
        shape.AddTranslateOp().Set(Gf.Vec3d(*position));shape.AddScaleOp().Set(Gf.Vec3f(*size))
        UsdShade.MaterialBindingAPI.Apply(shape.GetPrim()).Bind(materials[material])
        if collision:UsdPhysics.CollisionAPI.Apply(shape.GetPrim())
        return shape
    def body(path):
        p=UsdGeom.Xform.Define(stage,path).GetPrim();UsdPhysics.RigidBodyAPI.Apply(p).CreateKinematicEnabledAttr(True)
        UsdPhysics.MassAPI.Apply(p).CreateMassAttr(100.)
        p.AddAppliedSchema('PhysxContactReportAPI')
        p.CreateAttribute('physxContactReport:threshold',Sdf.ValueTypeNames.Float).Set(0.)
        return p
    def reference(path,asset,position,yaw=-90):
        p=UsdGeom.Xform.Define(stage,path);p.GetPrim().GetReferences().AddReference(str(ROOT/'assets'/asset))
        p.AddTranslateOp().Set(Gf.Vec3d(*position));p.AddRotateZOp().Set(yaw)
        # Instrument geometry belongs to the workstation's static kinematic
        # compound collider; remove inherited rigid bodies and old anchor joints.
        remove=[]
        for child in Usd.PrimRange(p.GetPrim()):
            if child.IsA(UsdPhysics.Joint):remove.append(child.GetPath());continue
            for api in (UsdPhysics.RigidBodyAPI,UsdPhysics.MassAPI):
                if child.HasAPI(api):child.RemoveAPI(api)
            child.RemoveAppliedSchema('PhysxRigidBodyAPI')
        for path in remove:stage.RemovePrim(path)
    specs=[('preparation','cooling_transfer.usda',(3.,1.),True),('measurement','balance.usda',(3.,3.),True),
        ('archive','specimen_rack.usda',(3.,5.),True),('compression','compression_guarded.usda',(-1.,1.),False),
        ('printer_a','fdm_printer.usda',(-1.,3.),False),('printer_b','fdm_printer.usda',(-1.,5.),False),
        ('supplies','supply_rack.usda',(5.,1.),False),('quarantine','specimen_rack.usda',(5.,3.),False)]
    for i,(name,asset,(x,y),active) in enumerate(specs):
        path=f'/World/Bench{i}';stage.RemovePrim(path);body(path)
        box(path+'/Top',(x,y,.785),(1.,1.4,.07),'room_dark')
        for k,(dx,dy) in enumerate(((-.43,-.6),(.43,-.6),(-.43,.6),(.43,.6))):
            box(path+f'/Leg{k}',(x+dx,y+dy,.39),(.055,.055,.78),'room_steel')
        box(path+'/Cabinet',(x+.23,y-.25,.38),(.4,.72,.7))
        for k in range(3):
            box(path+f'/Drawer{k}',(x+.015,y-.25,.17+k*.2),(.015,.67,.17),'room_white')
            box(path+f'/Handle{k}',(x-.001,y-.25,.22+k*.2),(.025,.23,.018),'room_steel',False)
        if name=='preparation':
            reference(path+'/Device',asset,(3.08,1.05,.82))
            reference(path+'/ReleaseNest','release_nest.usda',(2.55,.9,.82))
        elif name=='measurement':
            reference(path+'/Device',asset,(2.85,3.2,.82))
            stage.GetPrimAtPath(path+'/Device/Base/pan').SetActive(False)
            # Separate loadcell pedestal under the measured pan. Keep its x-max
            # below the independent support's x-min throughout support lowering.
            box(path+'/LoadcellPedestal',(2.525,3.2,.863),(.03,.05,.086),'room_steel')
        elif name=='archive':
            reference(path+'/Device',asset,(2.55,5.2,.82))
            stage.GetPrimAtPath(path+'/Device/Base/floor').SetActive(False)
            for k in range(2):reference(path+f'/SpareNest{k}','specimen_rack.usda',(2.8,4.6+k*.3,.82))
        else:reference(path+'/Device',asset,(x,y,.82))
        box(f'/World/RoomVisual/Dock{i}',(x-.95,y,.003),(.70,.85,.003),'room_teal',False)
    shell='/World/RoomShell';body(shell)
    box(shell+'/BackWall',(2.,6.5,1.6),(10.,.12,3.2))
    box(shell+'/LeftWall',(-3.,3.,1.6),(.12,7.,3.2))
    for k in range(5):
        box(shell+f'/WallCabinet{k}',(-2.+k*1.65,6.36,2.25),(1.45,.22,.9),'room_dark')
        box(shell+f'/WallTrim{k}',(-2.+k*1.65,6.235,2.67),(1.45,.018,.025),'room_teal',False)
    box('/World/RoomVisual/Floor',(2.,3.,-.049),(10.,7.,.1),'room_floor',False)
    for k in range(11):box(f'/World/RoomVisual/TileX{k}',(-3.+k,3.,.002),(.006,7.,.002),'room_steel',False)
    for k in range(8):box(f'/World/RoomVisual/TileY{k}',(2.,-.5+k,.002),(10.,.006,.002),'room_steel',False)
    # Worktop-height arm mount. Change both authored pose and fixed-joint anchor;
    # no root/robot pose is injected during execution to obtain reachability.
    arm=stage.GetPrimAtPath('/World/Arm');ops=UsdGeom.Xformable(arm).GetOrderedXformOps()
    translation=next(op for op in ops if op.GetOpType()==UsdGeom.XformOp.TypeTranslate)
    p=translation.Get();translation.Set(Gf.Vec3d(p[0],p[1],p[2]+.32))
    anchor=stage.GetPrimAtPath('/World/ArmMount');anchor.GetAttribute('physics:localPos0').Set(Gf.Vec3f(0,0,.5))
    box('/World/Mobile/chassis/RoomPedestal',(0,0,.34),(.20,.20,.32),'room_steel')
    coordinates={'preparation':([3.,1.,.41],[2.55,.9,.856]),
        'measurement':([3.,3.,.41],[2.55,3.2,.936]),'archive':([3.,5.,.41],[2.55,5.2,.856])}
    network=dict(schema_version='physical-station-network-1',id='materials-furnished-native-room-v1',
        scope='Furnished 10 x 7 m room; first functional route is prepared specimen to balance to archive. Other process workstations remain unconnected.',
        stations=[dict(id=name,bench_center_m=coords[0],bench_size_m=[1.,1.4,.82],sample_position_m=coords[1],dock_xy_m=[2.,coords[0][1]]) for name,coords in coordinates.items()],
        transfer=dict(source='preparation',destination='measurement',waypoints_m=[[1.7,1.],[1.7,2.5],[1.85,3.],[2.,3.]]),
        subsequent_transfers=[dict(source='measurement',destination='archive',waypoints_m=[[1.7,3.],[1.7,4.5],[1.85,5.],[2.,5.]])],
        transport_tcp_offset_m=[.3,0.,.95],environment_spacing_m=12.,dock_staging_clearance_m=.3,
        contact_partners=[f'Bench{i}' for i in range(8)]+['RoomShell'],
        observer_camera=dict(eye_m=[9.,-5.,7.5],target_m=[1.2,3.,.7],resolution_px=[1200,900]),
        room=dict(size_m=[10.,7.],workstations=[dict(id=name,process_connected=active) for name,_,_,active in specs],
            physical_route=['preparation','measurement','archive'],arm_mount_height_m=.68,
            geometry_status='Reference-inspired simplified instruments; engineering dimensions, no hardware calibration',
            process_limits='No physical printing/cooling/deformation in this room qualification'))
    validate_station_network(network)
    # Source sample rests in the physical release nest. Archive pan is the
    # sensor-bound floor of its rack; no second hidden support is retained.
    for name,pos in [('PickSample',coordinates['preparation'][1]),('TransferPad1',[2.55,5.2,.831])]:
        stage.GetPrimAtPath('/World/'+name).GetAttribute('xformOp:translate').Set(Gf.Vec3d(*pos))
    backend_path=ROOT/'configs/facilities/native-mobile-backend.json';backend=json.loads(backend_path.read_text())
    measured=coordinates['measurement'][1]
    for name,position in [('TargetTray',[measured[0]+backend['balance_pan_center_offset_x_m'],measured[1],measured[2]-.025]),
                         ('DiagnosticSupport',[measured[0]+backend['external_support_offset_x_m'],measured[1],measured[2]-.025+backend['external_support_height_offset_m']])]:
        stage.GetPrimAtPath('/World/'+name).GetAttribute('xformOp:translate').Set(Gf.Vec3d(*position))
    stage.GetPrimAtPath('/World/TargetTray').GetAttribute('xformOp:scale').Set(Gf.Vec3d(backend['balance_pan_width_m'],.12,.01))
    for prim in stage.Traverse():
        if prim.IsA(UsdGeom.Cube):
            cube=UsdGeom.Cube(prim);half=cube.GetSizeAttr().Get()/2
            cube.GetExtentAttr().Set([Gf.Vec3f(-half,-half,-half),Gf.Vec3f(half,half,half)])
    stage.GetDefaultPrim().SetCustomDataByKey('autolab_room',json.dumps(network['room']))
    path=output/'native-room.usdc';stage.Flatten().Export(str(path))
    (output/'station-network.json').write_text(json.dumps(network,indent=2)+'\n')
    sources=[Path(__file__),original,backend_path,*[ROOT/'assets'/name for name in {row[1] for row in specs}|{'release_nest.usda'}]]
    report=dict(status='built_unqualified',scope=__doc__,template_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},room=network['room'],
        collider_count=sum(p.HasAPI(UsdPhysics.CollisionAPI) for p in stage.Traverse()))
    (output/'build.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    print(json.dumps(build(parser.parse_args().output),indent=2))
