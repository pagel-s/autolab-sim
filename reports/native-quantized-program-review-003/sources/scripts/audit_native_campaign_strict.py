"""Wait for the original reviews, then independently compose strict evidence.

Preserves the earlier assessment and every failed campaign. Adds exact admitted
budgets, every completed native token/text pair and deployment metadata binding.
No inference, physics, repair, model comparison or scientific benefit claim.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import run_owned, watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.native_program_campaign_audit import audit
from labenv.native_campaign_strict import admitted_budgets, budget_checks, compose


def save(path, value):
    p = Path(path)
    t = p.with_suffix('.tmp')
    t.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    t.replace(p)


def main():
    watch_parent()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--campaign', type=Path, required=True)
    p.add_argument('--campaign-owner', type=Path, required=True)
    p.add_argument('--after-owner-record', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    out = a.output.resolve()
    campaign_folder = a.campaign.resolve()
    if not all(v.is_relative_to(ROOT/'reports') for v in (out, campaign_folder, a.campaign_owner.resolve(), a.after_owner_record.resolve())):
        p.error('Exact owned report paths required')
    out.mkdir(parents=True, exist_ok=False)
    names = ['scripts/audit_native_campaign_strict.py', 'labenv/native_campaign_strict.py',
             'scripts/qualify_native_token_integrity.py', 'labenv/native_token_assessment.py',
             'labenv/native_program_campaign_audit.py', 'labenv/quantized_cpu_inference.py',
             'labenv/program_rehearsal_agent.py', 'labenv/program_campaign_audit.py',
             'labenv/program_rehearsal_reservation.py', 'labenv/scientific_program_physical_audit.py',
             'labenv/scientific_program_assessment.py', 'labenv/owned_command.py', 'labenv/owned_job_dependency.py']
    sources = {}
    for name in names:
        raw = (ROOT/name).read_bytes()
        dest = out/'sources'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
        sources[name] = hashlib.sha256(raw).hexdigest()
    run = dict(status='waiting_for_original_assessor', source_sha256=sources, scope=__doc__, started_utc=datetime.now(timezone.utc).isoformat())
    save(out/'run.json', run)
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != sha for name, sha in sources.items()):
            raise ValueError('Strict assessor sources changed while queued or executing')
    checks = []
    inputs = {}
    base = token = {}
    try:
        def observe(value):
            run['dependency'] = value
            save(out/'run.json', run)
        wait_for_owner(a.after_owner_record, on_observation=observe)
        wait_for_owner(a.campaign_owner/'launch.json')
        guard()
        for path in (a.after_owner_record, a.after_owner_record.parent/'command/owner.json'):
            inputs[str(path.resolve().relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
        run['status'] = 'assessing_original_physical_and_tool_records'
        save(out/'run.json', run)
        base = audit(campaign_folder, ROOT, a.campaign_owner)
        save(out/'base-assessment.json', base)
        inputs.update(base['input_sha256'])
        campaign = json.loads((campaign_folder/'campaign.json').read_text())
        agent = json.loads((campaign_folder/'agent.json').read_text())
        owner = json.loads((a.campaign_owner/'command/owner.json').read_text())
        expected = admitted_budgets((campaign_folder/'sources/scripts/run_native_quantized_program_campaign.py').read_text(),
                                    (campaign_folder/'sources/labenv/program_rehearsal_agent.py').read_text(), owner['command'])
        checks.extend(budget_checks(expected, campaign, agent))
        save(out/'budget-assessment.json', dict(admitted_from_captured_source_and_actual_cli=expected, checks=checks))
        command = [sys.executable, '-X', 'faulthandler', '-u', str(ROOT/'scripts/qualify_native_token_integrity.py'),
                   '--output', str(out/'token-review'), '--wire', str(campaign_folder/'model-wire')]
        run['status'] = 'assessing_all_completed_generated_token_ids'
        save(out/'run.json', run)
        owned = run_owned(command, out/'token-worker', cwd=ROOT)
        token = json.loads((out/'token-review/qualification.json').read_text())
        checks.append(dict(name='owned_token_assessor_completed_without_signal', passed=owned['status'] == 'exited'
                           and owned['returncode'] == 0 and owned['stopped'] is True and not owned.get('interruption_signal') and owned.get('termination_signal') is None))
        prefixes = token['original_prefixes']
        completed = [c for decision in agent['decisions'] for c in decision['calls'] if c['status'] == 'completed']
        actual_paths = sorted((campaign_folder/'model-wire').glob('call-*/record.json'))
        actual_completed = [path for path in actual_paths if json.loads(path.read_text())['status'] == 'completed']
        checks.append(dict(name='all_and_only_actual_completed_campaign_calls_token_assessed',
                           passed=len(prefixes) == 1 and len(prefixes[0]['completed_call_prefix']) == len(token['assessments']) == len(completed) == len(actual_completed)
                           and [r['source'] for r in prefixes[0]['completed_call_prefix']] == [str(p.relative_to(ROOT)) for p in actual_completed]))
        for prefix in prefixes:
            original = ROOT/prefix['source']
            for name, sha in prefix['metadata_sha256'].items():
                path = original/name
                actual = hashlib.sha256(path.read_bytes()).hexdigest()
                inputs[str(path.relative_to(ROOT))] = actual
                checks.append(dict(name='exact_original_deployment_metadata_'+name, passed=actual == sha))
            for record in prefix['completed_call_prefix']:
                path = ROOT/record['source']
                actual = hashlib.sha256(path.read_bytes()).hexdigest()
                inputs[record['source']] = actual
                checks.append(dict(name='exact_original_token_record_'+record['source'], passed=actual == record['sha256']))
        for name, sha in token['input_sha256'].items():
            path = out/'token-review'/name
            actual = hashlib.sha256(path.read_bytes()).hexdigest()
            inputs[str(path.relative_to(ROOT))] = actual
            checks.append(dict(name='bound_token_review_'+name, passed=actual == sha))
        guard()
        result = compose(base, token, checks)
        result['admitted_budgets'] = expected
        result['error'] = None
        run['status'] = 'assessment_completed'
    except BaseException as exc:
        checks.append(dict(name='complete_strict_component_assessment', passed=False))
        result = compose(base, token, checks)
        result.update(error=repr(exc), traceback=traceback.format_exc())
        run.update(status='failed', error=repr(exc))
    run['finished_utc'] = datetime.now(timezone.utc).isoformat()
    save(out/'run.json', run)
    for path in out.rglob('*'):
        if path.is_file() and path.name != 'qualification.json':
            inputs[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    token_receipt = out/'token-review/qualification.json'
    if token_receipt.exists():
        inputs[str(token_receipt.relative_to(ROOT))] = hashlib.sha256(token_receipt.read_bytes()).hexdigest()
    result.update(input_sha256=inputs, audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), scope=__doc__)
    save(out/'qualification.json', result)
    print(result['status'], len(result['checks']), result.get('admitted_budgets'), result.get('error'), flush=True)
    return 0 if result['execution_integrity_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
