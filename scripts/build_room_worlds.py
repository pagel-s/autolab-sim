"""Freeze distinct translated rooms and explicit specimen assignments for native batching.

This is configuration construction only. Native instancing, sensor isolation,
physical custody, deformation and scientific completion require fresh execution.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_worlds import load_bundle,validate_networks


def build(rooms,indices,output):
    output=Path(output).resolve()
    if not isinstance(rooms,list) or not 1<=len(rooms)<=16 or len(indices)!=len(rooms):raise ValueError('One room and explicit architecture index per world required')
    rooms=[Path(room).resolve() for room in rooms];networks=[json.loads((room/'station-network.json').read_text()) for room in rooms]
    architectures=[]
    for i,(network,index) in enumerate(zip(networks,indices)):
        if type(index)is not int or not 0<=index<len(network.get('spatial_architectures',[])):raise ValueError('Architecture index not available in selected source room')
        row=deepcopy(network['spatial_architectures'][index]);row['id']=f'world-{i}-'+row['id'];architectures.append(row)
    for network in networks:network['spatial_architectures']=deepcopy(architectures)
    validate_networks(networks,len(rooms));output.mkdir(parents=True,exist_ok=False)
    manifest=dict(schema_version='native-room-worlds-1',worlds=[],files_sha256={});inputs={}
    for i,(room,network) in enumerate(zip(rooms,networks)):
        dest=output/f'world-{i}';dest.mkdir();(dest/'native-room.usdc').write_bytes((room/'native-room.usdc').read_bytes())
        (dest/'station-network.json').write_text(json.dumps(network,indent=2)+'\n')
        row=dict(world=i,template=f'world-{i}/native-room.usdc',network=f'world-{i}/station-network.json');manifest['worlds'].append(row)
        for key in ('template','network'):manifest['files_sha256'][row[key]]=hashlib.sha256((output/row[key]).read_bytes()).hexdigest()
        for name in ('native-room.usdc','station-network.json'):inputs[str((room/name).relative_to(ROOT))]=hashlib.sha256((room/name).read_bytes()).hexdigest()
    (output/'worlds.json').write_text(json.dumps(manifest,indent=2)+'\n');load_bundle(output/'worlds.json',len(rooms))
    sources=[Path(__file__),ROOT/'labenv/room_worlds.py']
    for path in sources:(output/path.name).write_bytes(path.read_bytes())
    report=dict(status='built_unqualified',scope=__doc__,assignments=[dict(world=i,source_room=str(room.relative_to(ROOT)),source_architecture_index=indices[i],layout_id=network['id'],specimen_id=architectures[i]['id']) for i,(room,network) in enumerate(zip(rooms,networks))],
        input_sha256=inputs,source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},output_sha256={**manifest['files_sha256'],'worlds.json':hashlib.sha256((output/'worlds.json').read_bytes()).hexdigest()})
    (output/'build.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--rooms',type=Path,nargs='+',required=True);p.add_argument('--architecture-indices',type=int,nargs='+',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=build(a.rooms,a.architecture_indices,a.output);print(result['status'],len(result['assignments']))
