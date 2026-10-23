"""Postterminal independent biology v2 ownership, wire and physical assessment.

No inference or physics is started. A completed in-process assessment is not
treated as proof that its supervisor and owned children exited successfully.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'scripts'))
from labenv.adaptive_source_closure_v3 import application_dependencies
from labenv.biology_evidence_audit_v2 import audit_campaign, campaign_command
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner


def save(path, data):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    temp.replace(path)


def live_process(pid, expected_ticks, command):
    proc = Path('/proc')/str(pid)
    raw = (proc/'stat').read_text()
    fields = raw.rsplit(')', 1)[1].split()
    argv = [v.decode() for v in (proc/'cmdline').read_bytes().split(b'\0') if v]
    cwd = (proc/'cwd').resolve()
    second = (proc/'stat').read_text()
    again = second.rsplit(')', 1)[1].split()
    if (fields[0] == 'Z' or again[0] == 'Z' or int(fields[19]) != expected_ticks
            or int(again[19]) != expected_ticks or argv != command or cwd != ROOT):
        raise ValueError('Actual live process generation/argv/cwd differs from recorded owner')
    return dict(pid=pid, start_ticks=expected_ticks, command=argv, cwd=str(cwd),
                stat_before=raw, stat_after=second, observed_live=True)


def capture_live_owner(owner, launch):
    if len(launch['jobs']) != 1:
        raise ValueError('One exact live supervisor required')
    job = launch['jobs'][0]
    until = time.monotonic()+30
    while True:
        supervisor = live_process(job['pid'], job['start_ticks'], job['command'])
        try:
            raw_child = (owner/'command/owner.json').read_bytes()
            child = json.loads(raw_child)
            if child.get('status') == 'starting' or (child.get('status') == 'running' and 'owned_start_ticks' not in child):
                if time.monotonic() >= until:
                    raise ValueError('Owned child never published a complete live generation')
                time.sleep(.1)
                continue
            if child.get('status') != 'running' or child.get('coordinator_pid') != job['pid']:
                raise ValueError('Owned child not live during independent generation capture')
            worker = live_process(child['owned_pid'], child['owned_start_ticks'], child['command'])
            break
        except FileNotFoundError:
            if time.monotonic() >= until:
                raise ValueError('Owned child did not become observable before review capture timeout')
            time.sleep(.1)
    return dict(observed_utc=datetime.now(timezone.utc).isoformat(), supervisor=supervisor, child=worker,
                child_owner_record=child, owner_record_sha256=hashlib.sha256(raw_child).hexdigest(),
                scope='Actual preterminal host /proc stat/start/argv/cwd observation, independent of later lifetime labels.')


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', type=Path, required=True)
    parser.add_argument('--owner', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    folder, owner, out = [p.resolve() for p in (a.campaign, a.owner, a.output)]
    if not all(p.is_relative_to(ROOT/'reports') for p in (folder, owner, out)):
        parser.error('Exact report and owner paths required')
    out.mkdir(parents=True, exist_ok=False)
    sources = {}
    for path in application_dependencies(ROOT, ['scripts/review_biology_evidence_campaign_v2.py', 'labenv/biology_evidence_audit_v2.py']):
        name = str(path.relative_to(ROOT)); raw = path.read_bytes()
        dest = out/'sources'/name; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(raw)
        sources[name] = hashlib.sha256(raw).hexdigest()
    run = dict(status='waiting_for_exact_campaign_owner', started_utc=datetime.now(timezone.utc).isoformat(), source_sha256=sources, scope=__doc__)
    save(out/'run.json', run)
    def guard():
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != sha for name, sha in sources.items()
               for p in (ROOT/name, out/'sources'/name)):
            raise ValueError('Postterminal review source changed')
    def observed(value):
        run['dependency'] = value; save(out/'run.json', run)
    checks, inputs = [], {}
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def read(path):
        path = path.resolve()
        if not path.is_relative_to(ROOT/'reports'): raise ValueError('Review input escaped reports')
        raw = path.read_bytes(); inputs[str(path.relative_to(ROOT))] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw)
    base = {}
    error = None
    try:
        guard()
        launch = read(owner/'launch.json')
        live = capture_live_owner(owner, launch)
        save(out/'preterminal-live-generations.json', live)
        inputs[str((out/'preterminal-live-generations.json').relative_to(ROOT))] = hashlib.sha256((out/'preterminal-live-generations.json').read_bytes()).hexdigest()
        wait_for_owner(owner/'launch.json', on_observation=observed)
        guard()
        launch, lifetime = read(owner/'launch.json'), read(owner/'command/owner.json')
        record, design = read(folder/'run.json'), read(folder/'design.json')
        if len(launch['jobs']) != 1: raise ValueError('Exact single campaign supervisor required')
        job = launch['jobs'][0]
        check('independently_observed_exact_live_generations_match_terminal_records',
              live['supervisor']['pid'] == job['pid'] and live['supervisor']['start_ticks'] == job['start_ticks']
              and live['supervisor']['command'] == job['command']
              and live['child']['pid'] == lifetime['owned_pid'] and live['child']['start_ticks'] == lifetime['owned_start_ticks']
              and live['child']['command'] == lifetime['command']
              and live['child']['observed_live'] is True and live['supervisor']['observed_live'] is True)
        expected = campaign_command(folder, design['model_service'], design['declared_owner_dependencies'],
                                    preparation_budget=design['preparation_budget'], action_budget=design['action_budget'], seed=design['seed'])
        split = job['command'].index('--')
        check('exact_supervisor_and_child_commands', job['command'][split+1:] == lifetime['command'] == expected)
        check('exact_completed_owned_campaign_generation', lifetime['status'] == 'exited' and lifetime['returncode'] == 0
              and lifetime['stopped'] is True and lifetime.get('termination_signal') is None
              and not lifetime.get('interruption_signal') and lifetime['coordinator_pid'] == job['pid']
              and lifetime['owned_pid'] == record['coordinator_pid']
              and type(job['start_ticks']) is int and job['start_ticks'] > 0
              and type(lifetime['owned_start_ticks']) is int and lifetime['owned_start_ticks'] > 0)
        base = audit_campaign(folder)
        save(out/'campaign-assessment.json', base)
        check('independent_complete_campaign_replay', base['execution_integrity_passed'] is True)
        prior = read(folder/'qualification.json')
        check('saved_in_process_assessment_matches_postterminal_reconstruction', prior == base)
        for name, sha in base['input_sha256'].items():
            path = (folder/name).resolve()
            if not path.is_relative_to(folder): raise ValueError('Campaign input escaped original folder')
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            inputs[str(path.relative_to(ROOT))] = actual
            check('original_input_'+name, actual == sha)
        guard()
    except BaseException as exc:
        error = repr(exc); check('complete_postterminal_owned_evidence', False)
        run['traceback'] = traceback.format_exc()
    passed = bool(checks) and all(c['passed'] for c in checks)
    run.update(status='completed' if passed else 'failed', finished_utc=datetime.now(timezone.utc).isoformat())
    save(out/'run.json', run)
    result = dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
                  terminal_supervisor_qualified=passed,
                  actual_agent_selected_fresh_physical_preparations=passed and base.get('actual_agent_selected_fresh_physical_preparations') is True,
                  useful_experiment_design_qualified=False, empirical_biology_qualified=False,
                  comparative_agent_benefit_established=False, calibrated_uncertainty_qualified=False,
                  units=base.get('units'), checks=checks, input_sha256=inputs, error=error,
                  audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), scope=__doc__)
    save(out/'qualification.json', result)
    print(result['status'], len(checks), 'checks', result['units'], error, flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
