"""Extensible public specimen routing and spatial instrument commands.

The legacy scientific grammar remains unchanged. This opt-in room profile adds
explicit transfer and strain-controlled compression, without inserting diagnosis
or an evaluator-approved sequence. Wrong device states must be refused at runtime.
"""
from copy import deepcopy
import math
import re
from .native_scientific_plan import compile_plan,public_rehearsal_evidence
from .physical_facility import validate_station_network


def compile_room_plan(plan):
    if not isinstance(plan,dict) or set(plan)!={'schema_version','commands'} or plan['schema_version']!='native-scientific-plan-1':raise ValueError('Explicit native scientific plan required')
    commands=plan['commands']
    if not isinstance(commands,list) or not 1<=len(commands)<=20 or any(not isinstance(c,dict) for c in commands):raise ValueError('Room plan needs 1..20 command objects')
    if commands[-1].get('action')!='accept_result' or sum(c.get('action')=='accept_result' for c in commands)!=1:raise ValueError('One terminal acceptance command required')
    result=[]
    for command in commands:
        if not isinstance(command,dict):raise ValueError('Command object required')
        action=command.get('action')
        if action=='move_sample':
            if set(command)!={'action','destination'} or not isinstance(command['destination'],str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,63}',command['destination']):raise ValueError('Named destination required')
            result.append(dict(kind='move_sample',destination=command['destination'],requested_action=deepcopy(command)))
        elif action=='spatial_compression':
            if set(command)!={'action','strain'} or type(command['strain'])not in(int,float) or not math.isfinite(command['strain']) or not .05<=command['strain']<=.3:raise ValueError('Compression strain must be 0.05..0.30')
            result.append(dict(kind='assay',spatial_compression=True,strain=command['strain'],requested_action=deepcopy(command)))
        elif action in ('elastic_test','compression_test'):
            raise ValueError('Room spatial tester is strain-controlled; request spatial_compression')
        else:
            result.append(compile_plan(dict(schema_version='native-scientific-plan-1',commands=[command] if action=='accept_result' else [command,dict(action='accept_result')]))[0])
    return result


def public_room_evidence(report):
    projected=public_rehearsal_evidence(report)
    for source,target in zip(report.get('worlds',[]),projected['worlds']):
        location=None;custody='not_observed'
        for event in source.get('events',[]):
            if event.get('outcome')=='bilateral_grasp':location=None;custody='robot'
            if event.get('outcome')=='verified_deposit':location=event['station'];custody='instrument'
            if event.get('outcome')=='range_replanned':
                target['observations'].append(dict(type='navigation_recovery',step=event['step'],sensor='native_horizontal_range',scan_id=event['scan_id'],observed_occupied_cells=len(event['occupied_cells']),planned_waypoints_m=event['waypoints_m'],basis='Nominal map and measured range endpoints; reference wheel controller'))
        target['observations'].append(dict(type='sample_location',station=location,custody=custody,basis='Released grasp/deposit observations; not hidden simulator pose'))
    return projected


def validate_room_network(config):
    network=validate_station_network(config);profile=network.get('spatial_instrument')
    if not isinstance(profile,dict):raise ValueError('Spatial instrument configuration required')
    required={'station','archive_station','pad_prim','crosshead_prim','lower_surface_z_m','open_crosshead_z_m','upper_offset_z_m','material','representation'}
    if set(profile)!=required:raise ValueError('Complete spatial instrument geometry/material contract required')
    ids={s['id'] for s in network['stations']}
    if profile['station'] not in ids or profile['archive_station'] not in ids or profile['station']==profile['archive_station']:raise ValueError('Distinct compression and archive ports required')
    for field in ('pad_prim','crosshead_prim'):
        if not isinstance(profile[field],str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',profile[field]):raise ValueError('Root instrument prim required')
    for field in ('lower_surface_z_m','open_crosshead_z_m','upper_offset_z_m'):
        if type(profile[field])not in(int,float) or not math.isfinite(profile[field]):raise ValueError('Finite instrument actuator geometry required')
    if profile['open_crosshead_z_m']<=profile['lower_surface_z_m']+.25:raise ValueError('Open crosshead must clear the robot loading approach')
    # Reuse every route's ordinary geometric/custody validation. Additional
    # routes enable return-to-balance diagnostics without changing the workflow.
    all_routes=[network['transfer'],*network.get('subsequent_transfers',[]),*network.get('additional_transfers',[])]
    keys=[]
    for route in all_routes:
        standalone={**network,'transfer':route,'subsequent_transfers':[]}
        validate_station_network(standalone);keys.append((route['source'],route['destination']))
    if len(keys)!=len(set(keys)):raise ValueError('Ambiguous duplicate specimen routes')
    if profile['representation']!='rigid_handling_proxy_with_separate_spatial_process':raise ValueError('Explicit process representation required')
    material=profile['material']
    if not isinstance(material,dict) or set(material)!={'young_pa','poisson','cells'}:raise ValueError('Explicit bounded material and mesh required')
    from .spatial_process import validate_job
    validate_job(dict(specimen_id='configuration-check',dimensions_m=[.035,.03,.04],mass_kg=.008,max_strain=.25,**material))
    guard=network.get('compression_guard')
    if not isinstance(guard,dict) or set(guard)!={'prim','open_z_m','closed_z_m'} or guard['prim']not in network['contact_partners']:raise ValueError('Monitored compression guard configuration required')
    if any(type(guard[k])not in(int,float) or not math.isfinite(guard[k]) for k in ('open_z_m','closed_z_m')) or guard['open_z_m']-guard['closed_z_m']<.75:raise ValueError('Guard must physically clear the loading opening')
    if any(profile[k]not in network['contact_partners'] for k in ('pad_prim','crosshead_prim')):raise ValueError('Spatial pad/crosshead collision monitoring required')
    if network.get('spatial_architectures')is not None:
        from .room_architectures import validate_architectures
        validate_architectures(network['spatial_architectures'])
    if network.get('instrument_detail')is not None:
        detail=network['instrument_detail']
        if detail!=dict(schema_version='native-instrument-detail-1',monitor='compression_frame',live_readout=True) or type(detail.get('live_readout'))is not bool:
            raise ValueError('Explicit supported native instrument readout contract required')
    if network.get('online_navigation')is not None:
        from .range_navigation import validate_config
        validate_config(network['online_navigation'])
    return network


def route_for(network,source,destination):
    if source==destination:return None
    for route in [network['transfer'],*network.get('subsequent_transfers',[]),*network.get('additional_transfers',[])]:
        if (route['source'],route['destination'])==(source,destination):return deepcopy(route)
    raise ValueError('No qualified direct route connects these loaded stations')
