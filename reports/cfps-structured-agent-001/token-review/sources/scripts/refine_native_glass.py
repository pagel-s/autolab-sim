"""Fork a native frame's optical material; preserve every physical shape/property."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from pxr import Usd,UsdShade

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_detailed_room import physical_shapes


def refine(source,output):
    source=Path(source).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    stage=Usd.Stage.Open(Usd.Stage.Open(str(source/'native-room.usdc')).Flatten());before=physical_shapes(stage);changes=[]
    for prim in stage.Traverse():
        if prim.GetTypeName()!='Shader' or prim.GetParent().GetName()!='guardGlass':continue
        shader=UsdShade.Shader(prim)
        for name,value in [('opacity',.045),('roughness',.025)]:
            attribute=shader.GetInput(name)
            if not attribute:raise ValueError('Expected existing preview-surface optical input')
            changes.append(dict(path=str(prim.GetPath()),input=name,before=attribute.Get(),after=value));attribute.Set(value)
    if not changes or physical_shapes(stage)!=before:raise RuntimeError('Optical fork did not preserve physical primitives/material bindings')
    for path in source.iterdir():
        if path.is_file() and path.name not in ('native-room.usdc','station-network.json','build.json'):shutil.copyfile(path,output/path.name)
    network=json.loads((source/'station-network.json').read_text());network['room']['render_adaptation']='Lower-opacity, smoother preview-surface guard for mechanism visibility; physical collision/material bindings unchanged; native camera review required'
    (output/'station-network.json').write_text(json.dumps(network,indent=2)+'\n');stage.Flatten().Export(str(output/'native-room.usdc'))
    report=json.loads((source/'build.json').read_text());report.update(status='built_unqualified')
    report['source_sha256'][str(Path(__file__).relative_to(ROOT))]=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for name in ('native-room.usdc','station-network.json','build.json'):report['input_sha256'][str((source/name).relative_to(ROOT))]=hashlib.sha256((source/name).read_bytes()).hexdigest()
    report['output_sha256']={name:hashlib.sha256((output/name).read_bytes()).hexdigest() for name in ('native-room.usdc','station-network.json')}
    report['render_adaptation']=dict(parent=str(source.relative_to(ROOT)),changes=changes,all_physical_shapes_unchanged=True,
        scope='Optical preview-surface parameter fork only; no experimental calibration or native image-quality qualification from construction')
    (output/Path(__file__).name).write_bytes(Path(__file__).read_bytes());(output/'build.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    r=refine(a.source,a.output);print(r['status'],r['render_adaptation'])
