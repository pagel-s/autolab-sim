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
    if len(samples) != 1:
        raise ValueError('this adapter version supports exactly one sample per cell')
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
    if any(v not in ids for v in destinations.values()):
        raise ValueError('destination binding refers to absent station')
    if steps[-1].get('destination') not in destinations:
        raise ValueError('final archive step needs a bound destination')
    if samples[0]['initial_location'] not in ids:
        raise ValueError('initial location is absent')
    if type(config['max_actions']) is not int or config['max_actions'] <= 0:
        raise ValueError('max_actions must be a positive integer')
    for value in config['reward'].values():
        if type(value) not in (int,float) or not math.isfinite(value):
            raise ValueError('rewards must be finite numbers')
    motion = config['motion']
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
