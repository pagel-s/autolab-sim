"""Explicit per-world room geometry/contracts for one native GPU simulation.

Bundle validation is not physical qualification. Files remain inside their frozen
owning directory and world order is explicit, matching sequential native cloning.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .room_scientific import validate_room_network
from .room_architectures import validate_architectures


def shared_contract(network):
    """Remove only supported XY/layout/route differences from device semantics."""
    result=deepcopy(network);result.pop('id',None)
    for key in ('layout_configuration','layout_qualification','route_compilation'):result.get('room',{}).pop(key,None)
    for station in result['stations']:
        for key in ('bench_center_m','sample_position_m'):station[key]=station[key][2:]
        station.pop('dock_xy_m',None)
    for route in [result['transfer'],*result.get('subsequent_transfers',[]),*result.get('additional_transfers',[])]:route.pop('waypoints_m',None)
    return result


def validate_networks(networks,count):
    if type(count)is not int or not 1<=count<=16 or not isinstance(networks,list) or len(networks)!=count:raise ValueError('One explicit native room network per world required')
    for network in networks:
        validate_room_network(network);validate_architectures(network.get('spatial_architectures'),count)
    contract=shared_contract(networks[0])
    if any(shared_contract(network)!=contract for network in networks[1:]):raise ValueError('Room worlds must retain common device, sensor, material and robot contracts')
    return networks


def load_bundle(path,count=None):
    path=Path(path).resolve();base=path.parent;manifest=json.loads(path.read_text())
    if not isinstance(manifest,dict) or set(manifest)!={'schema_version','worlds','files_sha256'} or manifest['schema_version']!='native-room-worlds-1':raise ValueError('Explicit native room-world bundle required')
    rows=manifest['worlds']
    if not isinstance(rows,list) or not 1<=len(rows)<=16 or count is not None and len(rows)!=count:raise ValueError('One frozen room assignment per requested native world required')
    if any(not isinstance(row,dict) or set(row)!={'world','template','network'} or type(row['world'])is not int or row['world']!=i for i,row in enumerate(rows)):raise ValueError('World ids must be explicit and ordered 0..N-1')
    files={};templates=[];networks=[]
    for row in rows:
        resolved={}
        for key in ('template','network'):
            name=row[key]
            if not isinstance(name,str) or Path(name).is_absolute() or '..'in Path(name).parts:raise ValueError('Bundle file paths must be relative and contained')
            file=(base/name).resolve()
            if not file.is_relative_to(base) or not file.is_file():raise ValueError('Frozen room file is missing or escaped its bundle')
            files[name]=hashlib.sha256(file.read_bytes()).hexdigest();resolved[key]=file
        templates.append(resolved['template']);networks.append(json.loads(resolved['network'].read_text()))
    if files!=manifest['files_sha256']:raise ValueError('Frozen room-world bundle file hashes changed')
    validate_networks(networks,len(rows))
    return dict(manifest=manifest,templates=templates,networks=networks,sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def freeze_bundle(path,destination,count=None):
    path=Path(path).resolve();data=load_bundle(path,count);destination=Path(destination).resolve();destination.mkdir(parents=True,exist_ok=False)
    for name in data['manifest']['files_sha256']:
        target=destination/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((path.parent/name).read_bytes())
    (destination/'worlds.json').write_bytes(path.read_bytes())
    return load_bundle(destination/'worlds.json',count)


def world_context(network,backend,stage):
    stations={s['id']:s for s in network['stations']};source=stations[network['transfer']['source']];measurement=stations[network['transfer']['destination']]
    initial=measurement if stage in ('balance','archive') else source
    return dict(network=network,stations=stations,source=source,measurement=measurement,
        archive=stations[network['spatial_instrument']['archive_station']],initial_station=initial,
        sample_initial_position=(measurement if stage in ('balance','archive') else source)['sample_position_m'],
        support_position=[measurement['sample_position_m'][0]+backend['external_support_offset_x_m'],measurement['sample_position_m'][1],
            measurement['sample_position_m'][2]-.025+backend['external_support_height_offset_m']])
