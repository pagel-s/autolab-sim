"""Build a self-contained detailed native frame; dynamic qualification is separate."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from pxr import Usd,UsdGeom,UsdPhysics

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_instrument_detail import add_detail
from labenv.room_scientific import validate_room_network


def physical_shapes(stage):
    result={}
    for prim in stage.Traverse():
        if not prim.HasAPI(UsdPhysics.CollisionAPI):continue
        attrs={a.GetName():str(a.Get()) for a in prim.GetAttributes()
               if a.GetName().startswith(('physics:','physx','xformOp:')) or a.GetName() in ('size','radius','height','axis')}
        result[str(prim.GetPath())]=dict(type=prim.GetTypeName(),attributes=attrs,
            physics_material=[str(p) for p in prim.GetRelationship('material:binding:physics').GetTargets()])
    return result


def build(source,out):
    source=Path(source).resolve();out=Path(out).resolve();out.mkdir(parents=True,exist_ok=False)
    stage=Usd.Stage.Open(Usd.Stage.Open(str(source/'native-room.usdc')).Flatten());before=physical_shapes(stage)
    detail=add_detail(stage);after=physical_shapes(stage)
    added=sorted(set(after)-set(before));changed=[p for p in before if before[p]!=after.get(p)]
    if changed or len(added)!=2 or any(not p.startswith('/World/Bench3/Device/Base/Detail/') for p in added):
        raise RuntimeError('Detailed frame changed undeclared physical collision geometry')
    network=json.loads((source/'station-network.json').read_text());network['id']='materials-detailed-architected-room-v1'
    network['instrument_detail']=dict(schema_version='native-instrument-detail-1',monitor='compression_frame',live_readout=True)
    network['observer_camera']['eye_m']=[-6.,-3.,8.]
    network['room']['geometry_status']='Original unbranded detailed compression frame, two added monitored housing colliders; dynamic qualification required'
    validate_room_network(network)
    stage.Flatten().Export(str(out/'native-room.usdc'))
    (out/'station-network.json').write_text(json.dumps(network,indent=2)+'\n')
    for path in source.glob('geometry-*.json'):shutil.copyfile(path,out/path.name)
    if (source/'nominal-specimens.json').exists():shutil.copyfile(source/'nominal-specimens.json',out/'nominal-specimens.json')
    files=[Path(__file__),ROOT/'labenv/native_instrument_detail.py']
    for path in files:(out/path.name).write_bytes(path.read_bytes())
    report=dict(status='built_unqualified',scope=__doc__,detail=detail,source_room=str(source.relative_to(ROOT)),
        original_collision_shapes_unchanged=not changed,added_monitored_colliders=added,
        source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
        input_sha256={str((source/name).relative_to(ROOT)):hashlib.sha256((source/name).read_bytes()).hexdigest() for name in ('native-room.usdc','station-network.json')},
        output_sha256={name:hashlib.sha256((out/name).read_bytes()).hexdigest() for name in ('native-room.usdc','station-network.json')},
        references=[dict(url='https://www.instron.com/en/products/testing-systems/universal-testing-systems/6800-series/',scope='Frame, ball screws, crosshead, load cell and controls; authored original geometry, no manufacturer CAD/textures/logos'),
                    dict(url='https://www.instron.com/en/resources/literature/68tm-5-dual-column-table-model-preinstallation-manual/',scope='Web-extracted component/layout information; PDF pixel fetch unavailable, no full visual review claim')])
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,default=ROOT/'reports/native-architected-room-template-001');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    print(json.dumps(build(a.source,a.output),indent=2))
