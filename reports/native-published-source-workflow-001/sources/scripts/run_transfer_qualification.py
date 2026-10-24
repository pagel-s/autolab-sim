"""Isolated contact-physics acceptance for released specimen -> balance.

Uses a fixed, already docked arm pose in the small test cell. Does NOT qualify
navigation, mobile docking, build-plate extraction or adhesion release.
"""
import argparse
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv import LabEnvironment, load_scenario


def configuration():
    c = load_scenario(ROOT/'configs/materials.multi.environment.json')
    c = deepcopy(c)
    c['id'] = 'release-nest-to-balance'
    c['samples'] = c['samples'][:1]
    c['samples'][0]['mass_kg'] = .008
    active = {'input', 'balance', 'compression', 'output'}
    c['layout']['instances'] = [s for s in c['layout']['instances'] if s['id'] in active]
    next(s for s in c['layout']['instances'] if s['id'] == 'input')['asset'] = 'release_nest.usda'
    c['motion']['stations'] = {s: v for s, v in c['motion']['stations'].items() if s in active}
    c['motion']['routes'] = {r: v for r, v in c['motion']['routes'].items() if set(r.split('->')) <= active}
    c['providers'] = {'weigh': {'kind': 'support_force'}}
    c['capability_bindings'] = {'weigh': ['balance']}
    c['destination_bindings'] = {'tested_rack': 'output'}
    c['workflow']['steps'] = [
        dict(id='identify', skill='inspect', requires=[]),
        dict(id='weigh', capability='weigh', requires=['identify']),
        dict(id='archive', skill='place', destination='tested_rack', requires=['weigh']),
    ]
    c['max_actions'] = 20
    return c


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--fault', choices=['nominal', 'misaligned_load'], default='nominal')
    p.add_argument('--seed', type=int, default=1201)
    a = p.parse_args()
    c = configuration()
    out = ROOT/'reports/transfer-qualification'/f'{a.fault}-{a.seed}'
    out.mkdir(parents=True, exist_ok=True)
    report = dict(status='running')
    (out/'acceptance.json').write_text(json.dumps(report))
    from labenv.isaac_backend import IsaacBackend
    env = LabEnvironment(c, IsaacBackend(render_dir=out))
    try:
        env.reset(seed=a.seed, options={'fault': a.fault})
        handle = env.observe()['samples'][0]['handle']
        def act(**action):
            response = env.step(action)
            if response[-1]['outcome'] == 'failed':
                raise RuntimeError('physical backend failed')
            return response[-1]
        def accepted(**action):
            info = act(**action)
            if info['outcome'] != 'accepted':
                raise RuntimeError(str(info))
            return info
        accepted(action='inspect', sample=handle)
        accepted(action='pick', sample=handle)
        first = act(action='place', sample=handle, destination='balance')
        recovered = False
        if first.get('code') == 'physical placement unverified':
            accepted(action='pick', sample=handle)
            accepted(action='place', sample=handle, destination='balance')
            recovered = True
        elif first['outcome'] != 'accepted':
            raise RuntimeError(str(first))
        job = accepted(action='start_job', sample=handle, step='weigh', device='balance')['job_id']
        accepted(action='await_job', job=job)
        result = accepted(action='read_result', job=job)['result']
        evidence = env.evaluator_report()
        backend = evidence['backend']
        placements = [x for x in backend['placements'] if x['station'] == 'balance']
        last = placements[-1]
        assert not backend['collision_events'], 'unintended collision'
        assert last['position_error_m'] <= .002 and last['drift_m'] < .0002
        assert last['support_force_N'] > .001 and last['robot_clear'] and last['orientation_ok']
        assert abs(result['mass_kg']-.008)/.008 < .05, 'support-force mass inconsistent'
        assert recovered == (a.fault == 'misaligned_load'), 'fault acceptance mismatch'
        report = dict(status='passed', evidence_mode='isaac_contact', seed=a.seed, fault=a.fault,
                      recovered=recovered, measured_mass_kg=result['mass_kg'],
                      last_placement=last, unintended_contacts=len(backend['collision_events']),
                      physics_steps=backend['physics_steps'])
    except Exception as exc:
        traceback.print_exc()
        report = dict(status='failed', error=repr(exc))
        try:
            evidence = env.evaluator_report()
        except Exception:
            evidence = {}
    finally:
        report['scope'] = 'Fixed-arm release-nest -> balance transfer and weighing; no mobile navigation/docking, extraction or adhesion qualification.'
        report['mobile_physics_validated'] = False
        report['configuration'] = c
        report['asset_sha256'] = {name: hashlib.sha256((ROOT/'assets'/name).read_bytes()).hexdigest()
                                  for name in ('release_nest.usda', 'specimen.usda', 'balance.usda')}
        report['code_sha256'] = {name: hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
                                 for name in ('scripts/run_transfer_qualification.py', 'labenv/isaac_backend.py')}
        with gzip.open(out/'episode.json.gz', 'wt') as f:
            json.dump(evidence, f)
        (out/'acceptance.json').write_text(json.dumps(report, indent=2)+'\n')
        print('TRANSFER', report['status'], flush=True)
        env.close()
    if report['status'] != 'passed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
