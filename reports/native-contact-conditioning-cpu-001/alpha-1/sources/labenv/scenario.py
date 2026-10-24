"""Trusted experiment configuration, separate from agent requests."""
from copy import deepcopy
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_scenario(path):
    path = Path(path).resolve()
    config = json.loads(path.read_text())
    for field in ('workflow', 'layout', 'devices', 'motion'):
        ref = config[field]
        config[field] = json.loads((path.parent / ref).read_text()) if isinstance(ref, str) else deepcopy(ref)
    config['stage_path'] = str((path.parent / config['stage']).resolve())
    config['asset_root'] = str((path.parent / config['asset_root']).resolve())
    validate(config)
    return config


def validate(config):
    # Reject unsupported configurations explicitly rather than silently ignoring them.
    if config.get('schema_version') != '1.0':
        raise ValueError('unsupported environment schema version')
    if config.get('observation_mode') != 'structured_device_reports' or config.get('control_mode') != 'skills':
        raise ValueError('this version exposes structured observations and skill control only')
    samples = config['samples']
    if not samples or len({s['id'] for s in samples}) != len(samples):
        raise ValueError('samples need distinct identities')
    if len({s['initial_location'] for s in samples}) != len(samples):
        raise ValueError('one sample per initial station is required')
    if len({s['rigid_body_prim'] for s in samples}) != len(samples):
        raise ValueError('sample rigid body paths must be distinct')
    for sample in samples:
        yaw=sample.get('initial_yaw_deg',0)
        if type(yaw) not in (int,float) or not math.isfinite(yaw) or abs(yaw)>180:
            raise ValueError('initial sample yaw must be finite degrees within [-180, 180]')
    instances = config['layout']['instances']
    ids = [x['id'] for x in instances]
    if len(set(ids)) != len(ids):
        raise ValueError('duplicate station ID')
    for obj in instances:
        if set(obj) != {'id','asset','position'}:
            raise ValueError('station instances support id, asset and translation only; rotation is not yet supported')
        if len(obj['position']) != 3 or not all(type(x) in (int, float) and math.isfinite(x) for x in obj['position']):
            raise ValueError('station positions must be finite XYZ vectors')
    # JSON roundtrip also rejects NaN/Infinity throughout all nested settings.
    json.dumps(config, allow_nan=False)
    steps = config['workflow']['steps']
    if not steps or steps[0]['id'] != 'identify' or steps[-1]['id'] != 'archive':
        raise ValueError('v1 workflows must start with identify and end with archive')
    seen = set()
    for step in steps:
        if step['id'] in seen or not set(step['requires']) <= seen:
            raise ValueError('workflow must be a topologically sorted, acyclic DAG')
        seen.add(step['id'])
        if 'capability' in step:
            bound = config['capability_bindings'].get(step['capability'], [])
            if not bound or any(d not in ids or d not in config['devices'] or
                                step['capability'] not in config['devices'][d]['capabilities'] for d in bound):
                raise ValueError('capability binding does not match installed equipment')
            if step['id'] not in config['providers']:
                raise ValueError('missing outcome provider')
    destinations = config['destination_bindings']
    for device,windows in config.get('device_downtime',{}).items():
        if device not in ids or device not in config['devices']:
            raise ValueError('downtime refers to absent device')
        for window in windows:
            if len(window)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in window) or not 0<=window[0]<window[1]:
                raise ValueError('downtime must contain increasing nonnegative time pairs')
    if any(v not in ids for v in destinations.values()):
        raise ValueError('destination binding refers to absent station')
    if steps[-1].get('destination') not in destinations:
        raise ValueError('final archive step needs a bound destination')
    if any(s['initial_location'] not in ids for s in samples):
        raise ValueError('initial location is absent')
    archives = [s.get('archive_destination', steps[-1]['destination']) for s in samples]
    if any(a not in destinations for a in archives):
        raise ValueError('sample archive destination is not bound')
    if len({destinations[a] for a in archives}) != len(samples):
        raise ValueError('each sample requires a distinct physical archive slot')
    if type(config['max_actions']) is not int or config['max_actions'] <= 0:
        raise ValueError('max_actions must be a positive integer')
    for value in config['reward'].values():
        if type(value) not in (int,float) or not math.isfinite(value):
            raise ValueError('rewards must be finite numbers')
    motion = config['motion']
    safety=config.get('physical_safety',{})
    if safety:
        if type(safety.get('monitor_contacts')) is not bool:
            raise ValueError('contact monitoring flag must be boolean')
        for key in ('contact_limit_N','max_tilt_deg','max_yaw_deg'):
            value=safety.get(key)
            if type(value) not in (int,float) or not math.isfinite(value) or value<=0:
                raise ValueError('physical safety limits must be finite and positive')
        if safety['max_tilt_deg']>180 or safety['max_yaw_deg']>180:
            raise ValueError('orientation tolerances cannot exceed 180 degrees')
        half=safety.get('clearance_half_extents_m')
        if half is not None and (len(half)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in half)):
            raise ValueError('clearance box half extents must be positive finite XYZ')
    if set(motion['stations']) != set(ids):
        raise ValueError('motion station profiles must match the installed stations')
    for station in ids:
        if station not in motion['stations']:
            raise ValueError(f'missing station motion profile: {station}')
    for route, points in motion['routes'].items():
        if len(route.split('->')) != 2 or any(x not in ids for x in route.split('->')):
            raise ValueError('invalid motion route')
        for point in points:
            if point['frame'] not in ids + ['robot_base']:
                raise ValueError('unknown motion frame')
            if len(point['offset']) != 3 or not all(type(x) in (int,float) and math.isfinite(x) for x in point['offset']):
                raise ValueError('invalid waypoint offset')
    pickup_points = list(motion.get('pick_transit', []))
    for profile in motion['stations'].values():
        pickup_points.extend(profile.get('pick_transit', []))
    for point in pickup_points:
        if point['frame'] not in ids+['robot_base'] or len(point['offset'])!=3 or not all(type(x) in (int,float) and math.isfinite(x) for x in point['offset']):
            raise ValueError('invalid pickup transit waypoint')
