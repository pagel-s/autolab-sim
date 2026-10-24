"""Independently bind heterogeneous room bundles to actual source USD geometry.

This is a static construction check. It does not qualify native clone assignment,
contact sensor isolation, robot execution or material-process completion.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys
from pxr import Usd,UsdGeom

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_worlds import load_bundle
from scripts.check_room_variant import check as check_source


def check(bundle,output):
    bundle=Path(bundle).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    data=load_bundle(bundle);build=json.loads((bundle.parent/'build.json').read_text());checks=[];inputs={}
    def record(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(path):
        path=Path(path);digest=hashlib.sha256(path.read_bytes()).hexdigest();inputs[str(path.relative_to(ROOT))]=digest;return digest
    bind(bundle.parent/'build.json')
    record('executed_builder_sources_preserved',all(bind(bundle.parent/name)==digest for name,digest in build['source_sha256'].items()))
    record('original_input_bytes_intact',all(bind(ROOT/name)==digest for name,digest in build['input_sha256'].items()))
    record('frozen_bundle_output_bytes_intact',all(bind(bundle.parent/name)==digest for name,digest in build['output_sha256'].items()))
    source_checks={};desired=[]
    for row in build['assignments']:
        room=ROOT/row['source_room'];network=json.loads((room/'station-network.json').read_text());architecture=deepcopy(network['spatial_architectures'][row['source_architecture_index']]);architecture['id']=f'world-{row["world"]}-'+architecture['id'];desired.append(architecture)
        if room not in source_checks:source_checks[room]=check_source(room,output/f'source-{len(source_checks)}')
    record('source_rooms_pass_actual_geometry_route_checks',all(r['status']=='passed' and all(c['passed'] for c in r['checks']) for r in source_checks.values()))
    positions=[]
    for i,(template,network,row) in enumerate(zip(data['templates'],data['networks'],build['assignments'])):
        source=ROOT/row['source_room'];original=json.loads((source/'station-network.json').read_text());original['spatial_architectures']=desired
        record(f'world-{i}-exact_source_scene_and_derived_network',bind(template)==bind(source/'native-room.usdc') and network==original)
        record(f'world-{i}-explicit_specimen_assignment',network['spatial_architectures']==desired and network['spatial_architectures'][i]['id']==row['specimen_id'])
        stage=Usd.Stage.Open(str(template));record(f'world-{i}-self_contained_usd_layer',set(stage.GetUsedLayers())=={stage.GetRootLayer(),stage.GetSessionLayer()})
        pad=UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath('/World/CompressionPad')).ExtractTranslation();positions.append(list(pad))
    record('actual_workstation_geometry_differs_between_worlds',len({tuple(p) for p in positions})>=2)
    record('all_world_ids_explicit_and_distinct',[r['world'] for r in data['manifest']['worlds']]==list(range(len(positions))))
    files=[Path(__file__),ROOT/'labenv/room_worlds.py']
    for p in files:(output/p.name).write_bytes(p.read_bytes())
    result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',runtime_qualified=False,scope=__doc__,checks=checks,world_compression_pad_positions_m=positions,
        input_sha256=inputs,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    (output/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bundle',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=check(a.bundle,a.output);print(r['status'],len(r['checks']));raise SystemExit(0 if r['status']=='passed' else 1)
