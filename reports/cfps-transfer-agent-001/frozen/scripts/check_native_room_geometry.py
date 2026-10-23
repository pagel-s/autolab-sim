"""Static room/actuator clearance checks; not dynamic workflow qualification."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from pxr import Usd,UsdGeom,UsdPhysics,Gf

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.physical_facility import validate_station_network


def check(room,output):
    room=Path(room).resolve();out=Path(output).resolve();out.mkdir(parents=True,exist_ok=False)
    (out/'source.py').write_bytes(Path(__file__).read_bytes())
    template=room/'native-room.usdc';network_path=room/'station-network.json'
    network=validate_station_network(json.loads(network_path.read_text()));stage=Usd.Stage.Open(str(template))
    backend_path=ROOT/'configs/facilities/native-mobile-backend.json';backend=json.loads(backend_path.read_text())
    # Apply the pinned runtime's authored load-port placement to this in-memory
    # check stage. Do not rewrite the frozen room asset or a physical run.
    measurement=next(s for s in network['stations'] if s['id']=='measurement')['sample_position_m']
    for name,position in [('TargetTray',[measurement[0]+backend['balance_pan_center_offset_x_m'],measurement[1],measurement[2]-.025]),
                           ('DiagnosticSupport',[measurement[0]+backend['external_support_offset_x_m'],measurement[1],measurement[2]-.025+backend['external_support_height_offset_m']])]:
        stage.GetPrimAtPath('/World/'+name).GetAttribute('xformOp:translate').Set(Gf.Vec3d(*position))
    stage.GetPrimAtPath('/World/TargetTray').GetAttribute('xformOp:scale').Set(Gf.Vec3d(backend['balance_pan_width_m'],.12,.01))
    bbox=UsdGeom.BBoxCache(Usd.TimeCode.Default(),[UsdGeom.Tokens.default_]);transforms=UsdGeom.XformCache()
    def bounds(prim):
        # Analytic collision geometry is defined by Cube.size and xform, not
        # an inherited display extent hint (the original template contains
        # stale hints). Evaluate the actual transformed cube's eight corners.
        if prim.IsA(UsdGeom.Cube):
            half=UsdGeom.Cube(prim).GetSizeAttr().Get()/2;matrix=transforms.GetLocalToWorldTransform(prim)
            corners=[matrix.Transform(Gf.Vec3d(x,y,z)) for x in (-half,half) for y in (-half,half) for z in (-half,half)]
            return [min(p[i] for p in corners) for i in range(3)],[max(p[i] for p in corners) for i in range(3)]
        r=bbox.ComputeWorldBound(prim).ComputeAlignedRange();return list(r.GetMin()),list(r.GetMax())
    support=stage.GetPrimAtPath('/World/DiagnosticSupport');lo,hi=bounds(support);swept=(lo.copy(),hi.copy());swept[0][2]-=.03
    def intersects(a,b):return all(a[0][i]<b[1][i]-1e-6 and b[0][i]<a[1][i]-1e-6 for i in range(3))
    interfering=[]
    for p in Usd.PrimRange(stage.GetPrimAtPath('/World/Bench1')):
        if p.HasAPI(UsdPhysics.CollisionAPI) and intersects(swept,bounds(p)):interfering.append(str(p.GetPath()))
    pan_bounds=bounds(stage.GetPrimAtPath('/World/TargetTray'));pedestal_bounds=bounds(stage.GetPrimAtPath('/World/Bench1/LoadcellPedestal'))
    collider_count=sum(p.HasAPI(UsdPhysics.CollisionAPI) for p in stage.Traverse())
    checks=[('self_contained_usd_composition',set(stage.GetUsedLayers())=={stage.GetRootLayer(),stage.GetSessionLayer()}),
        ('all_furniture_groups_have_physical_collision_geometry',all(stage.GetPrimAtPath('/World/'+name).HasAPI(UsdPhysics.RigidBodyAPI) and any(p.HasAPI(UsdPhysics.CollisionAPI) for p in Usd.PrimRange(stage.GetPrimAtPath('/World/'+name))) for name in network['contact_partners'])),
        ('full_support_withdrawal_has_clear_swept_volume',not interfering),
        ('loadcell_pedestal_meets_measured_pan',abs(pedestal_bounds[1][2]-pan_bounds[0][2])<1e-6),
        ('pan_top_matches_sample_bottom',abs(pan_bounds[1][2]-(measurement[2]-.02))<1e-6),
        ('arm_fixed_joint_matches_authored_elevation',abs(stage.GetPrimAtPath('/World/Arm').GetAttribute('xformOp:translate').Get()[2]-(.18+stage.GetPrimAtPath('/World/ArmMount').GetAttribute('physics:localPos0').Get()[2]))<1e-6),
        ('distinct_world_bounds_and_full_monitor_coverage',network['environment_spacing_m']>max(network['room']['size_m']) and len(network['contact_partners'])==9)]
    report=dict(status='passed' if all(p for _,p in checks) else 'failed',scope=__doc__,checks=[dict(name=n,passed=bool(p)) for n,p in checks],
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),inputs_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (template,network_path,backend_path)},
        collider_count=collider_count,support_swept_bounds_m=swept,interfering_colliders=interfering,pan_bounds_m=pan_bounds,pedestal_bounds_m=pedestal_bounds,
        bounds_scope='Analytic collision bounds from Cube.size and transforms; inherited visual extent hints are not physical collision dimensions. The earlier geometry-001 check incorrectly used those hints and counted the empty USD session layer as an external dependency.')
    (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--room',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=check(args.room,args.output);print(json.dumps(result,indent=2));raise SystemExit(0 if result['status']=='passed' else 1)
