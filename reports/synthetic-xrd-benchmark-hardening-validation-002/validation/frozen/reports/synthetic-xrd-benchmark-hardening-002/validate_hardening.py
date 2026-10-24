"""Bounded actual saved-trace audit under a separately approved exact CPU stack."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import os
import sys
import time
import unittest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def stack_guard(plan):
    manifest_path = ROOT / plan['installed_stack_manifest']
    if sha(manifest_path) != plan['installed_stack_manifest_sha256']:
        raise ValueError('Exact predeclared installed-stack manifest required')
    manifest = json.loads(manifest_path.read_text())
    site = ROOT / '.cache/diffraction-physics-001/venv/lib/python3.12/site-packages'
    membership = sorted(str(p.relative_to(ROOT)) for p in site.rglob('*')
                        if p.is_file() and p.suffix != '.pyc' and '__pycache__' not in p.parts)
    if membership != manifest['site_membership']:
        raise ValueError('Installed scientific package membership changed')
    for name, expected in manifest['file_sha256'].items():
        if sha(ROOT / name) != expected:
            raise ValueError('Installed runtime/package bytes changed: ' + name)
    return dict(manifest_sha256=sha(manifest_path), installed_files=len(manifest['file_sha256']),
                distributions=manifest['package_distributions'], current_membership_and_bytes_equal=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--approval', type=Path, required=True)
    args = parser.parse_args()
    out, approval_path = args.output.resolve(), args.approval.resolve()
    if not all(p.is_relative_to(ROOT / 'reports') for p in (out, approval_path)):
        raise ValueError('Reports-owned exact approval and fresh output required')
    plan_path = HERE / 'plan.json'
    plan = json.loads(plan_path.read_text())
    pairs = {(r['case_index'], r['policy']) for r in plan['trajectories']}
    if (len(plan['trajectories']) != 8 or pairs != {(i, p) for i in range(4)
            for p in ('nominal', 'reference_and_reacquisition')}
            or len({r['public_trace'] for r in plan['trajectories']}) != 8
            or len({r['evaluator_bundle'] for r in plan['trajectories']}) != 8):
        raise ValueError('Exact four cases times two distinct original saved trajectories required')
    approval = json.loads(approval_path.read_text())
    if (approval['status'] != 'authorized_bounded_synthetic_xrd_receipt_hardening_once'
            or approval['output'] != str(out.relative_to(ROOT))
            or approval['automatic_retries_allowed'] is not False
            or any(approval[k] != 0 for k in ('model_calls', 'SDK_calls', 'GPU_calls'))
            or approval['input_sha256'].get(str(plan_path.relative_to(ROOT))) != sha(plan_path)):
        raise ValueError('Distinct actual once-only root hardening approval required')
    if (sys.prefix != str(ROOT / '.cache/diffraction-physics-001/venv')
            or sha(sys.executable) != plan['runtime_sha256']
            or not sys.flags.isolated or not sys.flags.no_user_site or not sys.flags.dont_write_bytecode):
        raise ValueError('Exact original admitted isolated CPU interpreter required')
    if any(os.environ.get(k) != v for k, v in plan['selected_environment'].items()):
        raise ValueError('Exact CUDA-hidden CPU thread/environment contract required')
    for name, expected in {**plan['source_sha256'], **plan['frozen_input_sha256']}.items():
        if sha(ROOT / name) != expected:
            raise ValueError('Exact admitted hardening/source/actual-trace bytes required: ' + name)
    out.mkdir(parents=True, exist_ok=False)
    inputs = {**plan['source_sha256'], **plan['frozen_input_sha256'],
              str(plan_path.relative_to(ROOT)): sha(plan_path),
              str(approval_path.relative_to(ROOT)): sha(approval_path),
              plan['installed_stack_manifest']: plan['installed_stack_manifest_sha256']}
    for name, expected in inputs.items():
        raw = (ROOT / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError('Capture epoch changed: ' + name)
        target = out / 'frozen' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
    save(out / 'input-sha256.json', inputs)
    raw_stat = Path('/proc/self/stat').read_text()
    save(out / 'ready.json', dict(pid=os.getpid(), start_ticks=int(raw_stat.rsplit(')', 1)[1].split()[19]),
                                  argv=sys.argv, executable=sys.executable))
    deadline = time.monotonic() + 60
    while not (out / 'continue-after-host-observation').exists():
        if time.monotonic() > deadline:
            raise TimeoutError('Exact preoperation host-generation gate was not released')
        time.sleep(.1)
    before_stack = stack_guard(plan)
    sys.path.insert(0, str(HERE))
    from strict_replay import audit_trajectory, decode_json, frozen_modules
    import test_strict_replay
    tests = unittest.defaultTestLoader.loadTestsFromModule(test_strict_replay)
    with (out / 'unittest.log').open('x') as stream:
        tested = unittest.TextTestRunner(stream=stream, verbosity=2).run(tests)
    fixtures = out / 'mutation-fixtures'
    fixtures.mkdir()
    rejected = getattr(test_strict_replay.StrictReplayTests, 'rejected_fixtures', [])
    for i, value in enumerate(rejected):
        save(fixtures / f'rejected-{i:03d}.json', value)
    for i, value in enumerate(getattr(test_strict_replay.StrictReplayTests, 'generated_audit_fixtures', [])):
        save(fixtures / f'generated-audit-only-{i:03d}.json', value)
    model = frozen_modules()['acquired_analysis'].AtomicModel()
    results = []
    for index, row in enumerate(plan['trajectories']):
        trace = decode_json((ROOT / row['public_trace']).read_bytes())
        bundle = decode_json((ROOT / row['evaluator_bundle']).read_bytes())
        error = None
        try:
            report = audit_trajectory(bundle['private'], trace, bundle['score'], model=model)
        except Exception as exc:
            error = repr(exc)
            report = dict(status='not_qualified', error=error, actual_model_wire_qualified=False)
        save(out / f'trajectory-{index:03d}.json', dict(source=row, replay=report))
        results.append(dict(case_index=row['case_index'], policy=row['policy'],
                            status=report['status'], error=error,
                            decisions=report.get('decisions_compared'),
                            numeric_score=report.get('numeric_score')))
    after_stack = stack_guard(plan)
    unchanged = all(sha(ROOT / name) == expected for name, expected in inputs.items())
    checks = [dict(name='all_predeclared_adversarial_tests_completed',
                   passed=tested.wasSuccessful() and tested.testsRun == plan['test_count'] and not tested.skipped,
                   tests=tested.testsRun, failures=len(tested.failures), errors=len(tested.errors)),
              dict(name='all8_original_actual_trajectories_exact_canonical_equal',
                   passed=len(results) == 8 and all(r['status'] == 'qualified_exact_typed_receipt_replay'
                                                  for r in results)),
              dict(name='all_original_wrong_science_outcomes_preserved', passed=all(
                   r['numeric_score'] is not None for r in results)
                   and sum(r['numeric_score']['accepted_biased_fraction'] for r in results)
                   == plan['original_biased_acceptance_count']),
              dict(name='same_installed_CPU_package_membership_and_bytes',
                   passed=before_stack == after_stack),
              dict(name='all_sources_actual_records_plans_unchanged', passed=unchanged)]
    passed = all(c['passed'] for c in checks)
    result = dict(status='qualified_exact_saved_synthetic_receipt_replay' if passed else 'not_qualified',
        utc=datetime.now(timezone.utc).isoformat(), checks=checks, actual_tests=tested.testsRun,
        original_trajectories=results, rejected_mutation_fixtures=len(rejected),
        installed_stack_before=before_stack, installed_stack_after=after_stack,
        audit_only_reexecuted_synthetic_draws_and_fits=True,
        new_agent_observations=0, new_experimental_acquisitions=0, new_independent_preparations=0,
        actual_model_messages_examined=False, actual_model_wire_qualified=False,
        scientific_success_inferred_from_execution_integrity=False,
        uncertainty_coverage_qualified=False, empirical_validation=False,
        source_promoted_to_application=False, model_calls=0, SDK_steps=0, GPU_used=False,
        scope='Complete saved typed-command/receipt/state replay and independent numeric scoring; '
              'not new measurements, model authorship, benefit, empirical phase truth or discovery.')
    save(out / 'qualification.json', result)
    print(json.dumps(dict(status=result['status'], tests=tested.testsRun,
                          original_trajectories=len(results),
                          failed=[c['name'] for c in checks if not c['passed']])), flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
