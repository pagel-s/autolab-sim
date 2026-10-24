"""Build the opt-in two-specimen BCC/Schwarz-P furnished-room configuration.

Retains the previously qualified room's physical layout/colliders. New specimen
mass, inertia, visual geometry and process behavior require fresh qualification.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_architectures import prepare
from labenv.room_scientific import validate_room_network


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--resolution',type=int,default=24);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);source=ROOT/'reports/native-spatial-room-template-002'
    shutil.copyfile(source/'native-room.usdc',out/'native-room.usdc')
    network=json.loads((source/'station-network.json').read_text());network['id']='materials-architected-four-port-room-v1'
    network['spatial_architectures']=[dict(id=kind+'-porous-001',geometry=dict(type=kind,unit_cells=2,resolution=a.resolution,cap_layers=1,**params),solid_density_kg_m3=500.)
        for kind,params in [('bcc',dict(relative_radius=.16)),('schwarz_p',dict(level_band=.65))]]
    network['room']['process_limits']='Capped voxel-resolved synthetic elastic architectures, <=10% strain; rigid envelope handling collider, separate spatial process; no self-contact/fracture/plasticity calibration'
    validate_room_network(network);data=prepare(network,2,[.035,.03,.04])
    (out/'station-network.json').write_text(json.dumps(network,indent=2)+'\n')
    (out/'nominal-specimens.json').write_text(json.dumps(data['specimens'],indent=2)+'\n')
    for i,mesh in enumerate(data['meshes']):(out/f'geometry-{i}.json').write_text(json.dumps(mesh,separators=(',',':'))+'\n')
    paths=[Path(__file__),ROOT/'labenv/architected_geometry.py',ROOT/'labenv/room_architectures.py',ROOT/'labenv/room_scientific.py']
    for path in paths:(out/path.name).write_bytes(path.read_bytes())
    report=dict(status='built_unqualified',scope=__doc__,template_sha256=hashlib.sha256((out/'native-room.usdc').read_bytes()).hexdigest(),
        source_sha256={path.name:hashlib.sha256(path.read_bytes()).hexdigest() for path in paths},base_room=str(source.relative_to(ROOT)),
        specimens=data['specimens'],architecture_mesh_sha256=[m['mesh_sha256'] for m in data['meshes']],
        relative_density=[m['relative_density'] for m in data['meshes']])
    (out/'build.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))


if __name__=='__main__':main()
