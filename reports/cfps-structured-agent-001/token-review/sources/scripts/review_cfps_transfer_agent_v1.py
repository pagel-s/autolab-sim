"""Postterminal source-only CFPS assessment with genuinely observed owner IDs.

No inference, physical job or source acquisition is started by this reviewer.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/'scripts'))
from labenv.cfps_transfer_agent_audit_v1 import audit_campaign, campaign_command
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner
from review_biology_evidence_campaign_v2 import capture_live_owner


def save(path, value):
    temp = path.with_suffix('.tmp'); temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n'); temp.replace(path)


def main():
    watch_parent()
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('campaign', 'owner', 'output'): p.add_argument('--'+name, type=Path, required=True)
    args = p.parse_args()
    campaign, owner, out = [v.resolve() for v in (args.campaign, args.owner, args.output)]
    if not all(v.is_relative_to(ROOT/'reports') for v in (campaign, owner, out)): p.error('Exact report paths required')
    out.mkdir(parents=True, exist_ok=False)
    until = time.monotonic()+30
    while not (campaign/'run.json').is_file():
        if time.monotonic() > until: raise ValueError('Campaign admission was not recorded')
        time.sleep(.1)
    original = json.loads((campaign/'run.json').read_text())
    hashes = dict(original['source_sha256'])
    for name, sha in hashes.items():
        path = ROOT/name; raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha: raise ValueError('Admitted source changed before review')
        copied = out/'sources'/name; copied.parent.mkdir(parents=True, exist_ok=True); copied.write_bytes(raw)
    run = dict(status='waiting_for_actual_owner', source_sha256=hashes, started_utc=datetime.now(timezone.utc).isoformat(), scope=__doc__)
    save(out/'run.json', run)
    def guard():
        for name, sha in hashes.items():
            if any(hashlib.sha256(path.read_bytes()).hexdigest() != sha for path in (ROOT/name, out/'sources'/name)):
                raise ValueError('Admitted review source changed')
    checks, inputs = [], {}
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def capture(path):
        raw = path.read_bytes(); name = str(path.relative_to(ROOT)); sha = hashlib.sha256(raw).hexdigest()
        inputs[name] = sha; copied = out/'original'/name; copied.parent.mkdir(parents=True, exist_ok=True); copied.write_bytes(raw)
        return json.loads(raw)
    base, error = {}, None
    try:
        guard(); launch = capture(owner/'launch.json'); live = capture_live_owner(owner, launch)
        save(out/'preterminal-live-generations.json', live)
        design = capture(campaign/'design.json'); expected = campaign_command(campaign, design['model_service'])
        supervisor = [str(ROOT/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
                      str(ROOT/'scripts/run_owned_command.py'), '--output', str(owner/'command'), '--', *expected]
        check('genuine_live_exact_campaign_and_supervisor_commands', live['child']['command'] == expected and live['supervisor']['command'] == supervisor)
        if not checks[-1]['passed']: raise ValueError('Live owner does not control this exact CFPS campaign')
        wait_for_owner(owner/'launch.json', on_observation=lambda v: (run.update(dependency=v), save(out/'run.json', run)))
        guard(); life = capture(owner/'command/owner.json'); launch = capture(owner/'launch.json')
        record = capture(campaign/'run.json'); job = launch['jobs'][0]
        check('exact_observed_generations_exited_cleanly', life['status'] == 'exited' and life['returncode'] == 0 and life['stopped'] is True
              and life.get('termination_signal') is None and not life.get('interruption_signal')
              and life['command'] == expected and job['command'] == supervisor
              and life['owned_pid'] == live['child']['pid'] == record['coordinator_pid']
              and life['owned_start_ticks'] == live['child']['start_ticks']
              and job['pid'] == live['supervisor']['pid'] == life['coordinator_pid']
              and job['start_ticks'] == live['supervisor']['start_ticks'])
        base = audit_campaign(campaign); save(out/'independent-campaign-assessment.json', base)
        check('independent_all_call_source_wire_token_replay', base['execution_integrity_passed'] is True)
        check('original_in_process_assessment_matches', capture(campaign/'qualification.json') == base)
        for name, sha in base['input_sha256'].items():
            raw = (campaign/name).read_bytes()
            check('retained-byte-'+name, hashlib.sha256(raw).hexdigest() == sha)
            dest = out/'campaign-inputs'/name; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(raw)
        guard()
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    passed = error is None and bool(checks) and all(c['passed'] for c in checks)
    result = dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
        terminal_supervisor_qualified=passed, recorded_source_recommendation_completed=passed and base.get('recorded_source_recommendation_completed') is True,
        physical_execution_qualified=False, empirical_prediction_qualified=False, new_biological_discovery_qualified=False,
        causal_agent_benefit_qualified=False, evaluator_only=True, never_agent_input=True,
        source_sha256=hashes, input_sha256=inputs, checks=checks, error=error, scope=__doc__)
    save(out/'qualification.json', result)
    run.update(status='completed', finished_utc=datetime.now(timezone.utc).isoformat()); save(out/'run.json', run)
    return 0 if passed else 1


if __name__ == '__main__': raise SystemExit(main())
