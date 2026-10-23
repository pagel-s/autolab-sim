"""All-call native-token assessment after the exact paired-vision owner exits.

No inference or GPU execution. Original policy failures remain. Incomplete
native calls cannot be silently omitted from a whole-run integrity claim.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT/'scripts'))
from labenv.owned_command import run_owned, watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.quantized_cpu_inference import NativeCPUModel, audit_wire
from labenv.native_token_assessment import assess_text
from review_biology_evidence_campaign_v2 import capture_live_owner


def save(path, value):
    temp = path.with_suffix('.tmp'); temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n'); temp.replace(path)


def complete_call_boundary(rows, calls):
    return bool(rows) and len(rows) == len(calls) and all(row.get('status') == 'completed' for row in rows) and all(
        c.get('status') == 'completed' and isinstance(c.get('inference'), dict) for c in calls)


def main():
    watch_parent()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--campaign', type=Path, required=True)
    p.add_argument('--owner', type=Path, required=True)
    p.add_argument('--source-admission', type=Path, required=True)
    p.add_argument('--service', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    campaign, owner, out = [v.resolve() for v in (a.campaign, a.owner, a.output)]
    if not all(v.is_relative_to(ROOT/'reports') for v in (campaign, owner, out, a.source_admission.resolve(), a.service.resolve())):
        p.error('Exact recorded report/admission/service paths required')
    out.mkdir(parents=True, exist_ok=False)
    original_admission = json.loads(a.source_admission.read_text())
    sources = dict(original_admission['source_sha256'])
    sources[str(Path(__file__).resolve().relative_to(ROOT))] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    # The declared previous inventory already freezes every module this wrapper
    # imports. New unrelated development is not silently incorporated midrun.
    required = {'scripts/qualify_native_token_integrity.py', 'scripts/review_biology_evidence_campaign_v2.py',
                'labenv/__init__.py', 'labenv/owned_command.py', 'labenv/owned_job_dependency.py',
                'labenv/quantized_cpu_inference.py', 'labenv/native_token_assessment.py',
                'vendor/llama.cpp-cpu/tools/server/server-context.cpp', 'vendor/llama.cpp-cpu/tools/server/README.md'}
    if not required.issubset(sources): raise ValueError('Declared immutable source inventory omits a dependency')
    for name, sha in sources.items():
        raw = (ROOT/name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != sha: raise ValueError('Already admitted dependency changed: '+name)
        dest = out/'sources'/name; dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(raw)
    shutil.copy2(a.source_admission, out/'source-admission.json')
    run = dict(status='waiting_for_paired_owner', started_utc=datetime.now(timezone.utc).isoformat(), source_sha256=sources, scope=__doc__)
    save(out/'run.json', run)
    def guard():
        if any(hashlib.sha256(path.read_bytes()).hexdigest() != sha for name, sha in sources.items()
               for path in (ROOT/name, out/'sources'/name)):
            raise ValueError('All-call token assessment source changed')
    inputs, checks, counts, token = {}, [], {}, {}
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    def capture(path):
        path = path.resolve()
        if not path.is_relative_to(ROOT/'reports'): raise ValueError('Original input escaped reports')
        raw = path.read_bytes(); rel = str(path.relative_to(ROOT)); sha = hashlib.sha256(raw).hexdigest()
        inputs[rel] = sha
        target = out/'original'/rel; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        return json.loads(raw)
    error = None
    try:
        launch = capture(owner/'launch.json')
        live = capture_live_owner(owner, launch); save(out/'preterminal-live-generations.json', live)
        expected = [str(ROOT/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
                    str(ROOT/'scripts/run_structured_visual_science_v2.py'), '--after-owner-record',
                    str(ROOT/'reports/development-owned-qualification-053/launch.json'),
                    '--cpu-service', str(a.service.resolve()), '--output', str(campaign)]
        expected_supervisor = [str(ROOT/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
                               str(ROOT/'scripts/run_owned_command.py'), '--output', str(owner/'command'), '--', *expected]
        check('exact_live_paired_runner_service_output_and_dependency', live['child']['command'] == expected
              and live['supervisor']['command'] == expected_supervisor)
        if not checks[-1]['passed']: raise ValueError('Supplied live owner does not control this exact paired campaign/service/dependency')
        def observed(value): run['dependency'] = value; save(out/'run.json', run)
        wait_for_owner(owner/'launch.json', on_observation=observed)
        guard()
        life = capture(owner/'command/owner.json')
        check('exact_observed_paired_owner_exited_cleanly', life['status'] == 'exited' and life['returncode'] == 0
              and life['stopped'] is True and life.get('termination_signal') is None and not life.get('interruption_signal')
              and life['owned_pid'] == live['child']['pid'] and life['owned_start_ticks'] == live['child']['start_ticks']
              and life['command'] == live['child']['command'] == expected and life['coordinator_pid'] == live['supervisor']['pid']
              and launch['jobs'][0]['command'] == expected_supervisor)
        root = capture(campaign/'run.json')
        check('paired_source_controller_completed', root['status'] == 'executed')
        paired = capture(campaign/'paired-audit.json')
        save(out/'original-paired-summary.json', {k:paired.get(k) for k in ['status','execution_integrity_passed','scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes','useful_model_selected_recovery','visual_benefit_established']})
        native = NativeCPUModel(a.service, out/'service-proof', root=ROOT, guard=guard)
        service_before = native.identity(); save(out/'service-before.json', service_before)
        for world in range(2):
            wire = campaign/f'inference/world-{world}'
            actor = capture(campaign/f'actors/world-{world}/agent.json')
            calls = [dict(status=c['status'], messages=c['messages'], settings=c['settings'], inference=c.get('inference'))
                     for d in actor['decisions'] for c in d.get('science_calls', [])]
            originals = sorted(wire.glob('call-*/record.json'))
            rows = [capture(path) for path in originals]
            for name in ('runtime.json', 'ready-proof.json', 'preparation.json'): capture(wire/name)
            check(f'world-{world}-all_calls_complete_no_prefix_omission', bool(rows)
                  and all(row['status'] == 'completed' for row in rows)
                  and all(c['status'] == 'completed' and isinstance(c['inference'], dict) for c in calls))
            check(f'world-{world}-actor_and_native_all_call_counts_match', len(rows) == len(calls))
            check(f'world-{world}-whole_completed_call_boundary', complete_call_boundary(rows, calls))
            checked = audit_wire(wire, calls, model=actor['science_model'], revision=actor['science_revision'])
            save(out/f'wire-world-{world}.json', checked)
            check(f'world-{world}-actual_actor_messages_and_native_wire_match', checked['execution_integrity_passed'])
            counts[str(world)] = len(rows)
        if not all(c['passed'] for c in checks): raise ValueError('Original completion or all-call boundary failed; incomplete calls are retained, never ignored')
        command = [str(ROOT/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
                   str(ROOT/'scripts/qualify_native_token_integrity.py'), '--output', str(out/'token-review'), '--service', str(a.service.resolve())]
        for world in range(2): command += ['--wire', str(campaign/f'inference/world-{world}')]
        owned = run_owned(command, out/'token-command', cwd=ROOT)
        check('owned_tokenizer_child_exited_cleanly', owned['status'] == 'exited' and owned['returncode'] == 0
              and owned['stopped'] is True and owned.get('termination_signal') is None and not owned.get('interruption_signal'))
        token = json.loads((out/'token-review/qualification.json').read_text())
        check('actual_token_text_decode_and_mutations_verified', token['token_text_integrity_passed'] is True
              and token['inference_started'] is False and len(token['original_prefixes']) == 2
              and len(token['assessments']) == sum(counts.values()))
        by_source = {x['source']: x for x in token['original_prefixes']}
        tokenizer_requests = json.loads((out/'token-review/tokenizer-requests.json').read_text())
        recorded_assessments = {r['record']: r['assessment'] for r in token['assessments']}
        check('unique_recorded_token_assessments', len(recorded_assessments) == len(token['assessments']))
        check('both_and_only_original_world_prefixes', set(by_source) == {str((campaign/f'inference/world-{i}').relative_to(ROOT)) for i in range(2)})
        for world in range(2):
            prefix = by_source[str((campaign/f'inference/world-{world}').relative_to(ROOT))]
            check(f'world-{world}-all_completed_records_bound', len(prefix['completed_call_prefix']) == counts[str(world)])
            for name, sha in prefix['metadata_sha256'].items():
                source_meta = campaign/f'inference/world-{world}'/name
                copied_meta = out/'token-review/prefixes'/f'prefix-{world:03d}'/name
                check(f'world-{world}-metadata-'+name, inputs[str(source_meta.relative_to(ROOT))] == sha
                      and source_meta.read_bytes() == copied_meta.read_bytes())
            for row in prefix['completed_call_prefix']:
                check('original_call_'+row['source'], inputs.get(row['source']) == row['sha256'])
                source_raw = (ROOT/row['source']).read_bytes()
                copied_raw = (out/'token-review'/row['path']).read_bytes()
                original_row = json.loads(source_raw)
                matching = [r for r in tokenizer_requests if r['route'] == '/detokenize'
                            and r['payload'] == dict(tokens=original_row['native_response']['tokens'])]
                if not matching: raise ValueError('Actual original token IDs have no retained detokenizer exchange')
                assessed = assess_text(original_row, matching[0]['response']['content'],
                                       vocabulary_size=token['vocabulary_size'], eos_id=token['eos_id'], eos_text=token['eos_text'])
                check('independently_redecoded_'+row['source'], assessed['token_text_integrity_passed'] is True
                      and source_raw == copied_raw and recorded_assessments.get(row['path']) == assessed)
        for name, sha in token['input_sha256'].items():
            path = (out/'token-review'/name).resolve()
            if not path.is_relative_to(out/'token-review'): raise ValueError('Token evidence escaped review')
            check('token_input_'+name, hashlib.sha256(path.read_bytes()).hexdigest() == sha)
        service_after = native.identity(); save(out/'service-after.json', service_after)
        check('same_live_local30B_generation_throughout', service_before == service_after)
        check('all_original_calls_metadata_and_actor_bytes_unchanged', all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest() == sha for name, sha in inputs.items()))
        guard()
    except BaseException as exc:
        error = repr(exc); run['traceback'] = traceback.format_exc(); check('complete_all_call_native_review', False)
    passed = bool(checks) and all(c['passed'] for c in checks)
    run.update(status='completed' if passed else 'failed', finished_utc=datetime.now(timezone.utc).isoformat()); save(out/'run.json', run)
    for path in out.rglob('*'):
        if path.is_file() and path.name != 'qualification.json': inputs[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    if (out/'token-review/qualification.json').exists(): inputs[str((out/'token-review/qualification.json').relative_to(ROOT))] = hashlib.sha256((out/'token-review/qualification.json').read_bytes()).hexdigest()
    result = dict(status='passed' if passed else 'failed', execution_integrity_passed=passed,
                  all_science_calls_token_text_verified=passed, token_text_integrity_passed=passed,
                  whole_completed_run_claimed=passed, no_incomplete_calls_ignored=passed,
                  world_call_counts=counts, total_actual_science_calls=sum(counts.values()),
                  inference_started=False, physics_started=False, scientific_success_qualified=False,
                  visual_benefit_established=False, generation_authentication_qualified=False,
                  checks=checks, input_sha256=inputs, error=error, scope=__doc__)
    save(out/'qualification.json', result)
    print(result['status'], counts, error, flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
