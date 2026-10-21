"""Generic public-observation reference scheduler for either facility.

Queues remote process jobs while other samples are in flight. Robot navigation
and handling remain contract evidence; science uses the existing pinned replay.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.facility import Facility, load_facility


def run_reference(env, recover=True, bindings=None, diagnostics=False):
    def act(action, **kwargs):
        obs, feedback = env.step(dict(action=action, **kwargs))
        if not feedback['accepted']:
            raise RuntimeError(feedback['reason'])
        return obs, feedback

    def dock(station):
        act('navigate', station=station)
        obs, feedback = env.step(dict(action='dock', station=station, refine=False))
        if not feedback['accepted']:
            if obs['terminated']:
                raise RuntimeError('backend failed')
            act('dock', station=station, refine=True)

    def open_access(station):
        status = env.observe()['stations'][station]
        if status['guarded'] and status['access'] != 'open':
            act('access', station=station, mode='open')

    def transfer(sid, sample, station, slot):
        if sample['station'] == station:
            return
        dock(sample['station'])
        open_access(sample['station'])
        act('pick', sample=sid)
        act('stow')
        dock(station)
        open_access(station)
        act('unstow')
        act('place', station=station, slot=slot)

    while not env.observe()['success']:
        obs = env.observe()
        if obs['terminated'] or obs['truncated']:
            raise RuntimeError('facility terminated or exhausted budget')
        unread = next((j for j, v in obs['jobs'].items() if v['state'] == 'complete' and not v['read']), None)
        if unread is not None:
            act('read', job=unread)
            job = obs['jobs'][unread]
            if diagnostics and job['step']=='elastic' and not job.get('superseded'):
                sid=job['sample']
                if callable(diagnostics):
                    diagnostics(env,sid)
                else:
                    _, feedback=act('diagnose_measurement',sample=sid)
                    if feedback['inspection']['support_contact_N']>.001:
                        if not recover:raise RuntimeError('Measurement support detected; recovery disabled')
                        act('repair_measurement',sample=sid)
            continue
        progressed = False
        for sid, sample in obs['samples'].items():
            if any(j['sample'] == sid and j['state'] == 'running' for j in obs['jobs'].values()):
                continue
            if sample['state'].get('inspection_valid') is False:
                inspection = next(s for s in obs['workflow']['steps'] if 'inspection_tolerance_mm' in s)
                if inspection['id'] in sample['completed']:
                    if not recover:
                        raise RuntimeError('baseline has no inspection recovery policy')
                    dock(sample['station'])
                    act('retry_release', sample=sid)
                    progressed = True
                    break
            step = next((s for s in obs['workflow']['steps'] if s['id'] not in sample['completed']
                         and set(s['requires']) <= set(sample['completed'])), None)
            if step is None:
                continue
            if step['kind'] == 'identify' and 'station_capability' not in step:
                dock(sample['station'])
                act('inspect', sample=sid)
                progressed = True
                break
            candidates = []
            for station, status in obs['stations'].items():
                capability = step.get('capability', step.get('station_capability'))
                eligible = capability in status['capabilities'] if capability else status['role'] == step['destination_role']
                duration = step.get('duration_s', 0)
                crosses_outage = any(obs['elapsed_s'] < b and obs['elapsed_s']+duration > a for a, b in status['downtime_s'])
                if bindings is not None and station not in bindings.get(step['id'], [station]):
                    continue
                if not eligible or sample['carrier'] not in status['accepts'] or status['busy'] or status['unavailable'] or crosses_outage:
                    continue
                slot = next((slot for slot in status['slots'] if status['occupancy'].get(slot) in (None, sid)), None)
                if slot is not None:
                    candidates.append((station != sample['station'], station, slot))
            if not candidates:
                continue
            _, station, slot = min(candidates)
            transfer(sid, sample, station, slot)
            if step['kind'] == 'process':
                if env.observe()['stations'][station]['guarded']:
                    if env.observe()['robot']['docked'] != station:
                        dock(station)
                    act('access', station=station, mode='closed')
                act('start', sample=sid, step=step['id'], station=station)
            elif step['kind'] == 'identify':
                if env.observe()['robot']['docked'] != station:
                    dock(station)
                act('inspect', sample=sid)
            else:
                act('archive', sample=sid, step=step['id'])
            progressed = True
            break
        if not progressed:
            future = [j['end_s'] for j in obs['jobs'].values() if j['state'] == 'running']
            future += [b for s in obs['stations'].values() for a, b in s['downtime_s'] if b > obs['elapsed_s']]
            if not future:
                raise RuntimeError('reference scheduler deadlocked')
            act('wait', seconds=min(86400, max(.001, min(future)-obs['elapsed_s'])))
    return env.report()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--config', default='configs/facilities/materials.facility.json')
    parser.add_argument('--output', default=None)
    args = parser.parse_args()
    c = load_facility(args.config)
    out = Path(args.output) if args.output else ROOT/'reports/facilities'/c['id']/'contract.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(dict(status='running', success=False)))
    env = Facility(c)
    try:
        report = run_reference(env)
        report['status'] = 'passed' if report['success'] else 'failed'
    except Exception as exc:
        report = env.report()
        report.update(status='failed', harness_error=repr(exc))
    report['configuration_sha256'] = hashlib.sha256(json.dumps(c, sort_keys=True).encode()).hexdigest()
    report['recorded_at_utc'] = datetime.now(timezone.utc).isoformat()
    report['code_sha256'] = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in (ROOT/'labenv/facility.py', ROOT/'scripts/run_facility.py',
                                      ROOT/'labenv/measurement_tools.py')}
    report['configuration'] = c
    out.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps({k: v for k, v in report.items() if k not in ('trace', 'configuration')}))
    if report['status'] != 'passed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
