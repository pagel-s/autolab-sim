"""Once-owned CPU tests/reference execution; no LLM, synthesis or empirical claim."""
from pathlib import Path
from dataclasses import asdict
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


def run_case(config, truth, model, recovery):
    from environment import SyntheticXRDEpisode
    from evaluator import score_episode
    env = SyntheticXRDEpisode(config, truth, model=model)
    attempts, error = [], None

    def issue(command):
        attempted = dict(command=command)
        attempts.append(attempted)
        try:
            receipt = env.step(command)
        except Exception as exc:
            attempted['exception'] = repr(exc)
            raise
        attempted['receipt'] = receipt
        if not receipt['accepted']:
            raise ValueError('Reference operation refused without automatic repair: ' + receipt.get('error', ''))
        return receipt

    try:
        issue(dict(action='acquire', specimen='unknown', window='partial', exposure=1.))
        nominal = issue(dict(action='analyze', mode='nominal', unknown_ids=['scan-000'], reference_ids=[]))
        analysis = nominal['analysis']
        evidence = ['scan-000']
        if recovery:
            for specimen in ('reference', 'unknown'):
                issue(dict(action='acquire', specimen=specimen, window='broad', exposure=1.))
            calibrated = issue(dict(action='analyze', mode='reference_calibrated',
                                    unknown_ids=['scan-000', 'scan-002'], reference_ids=['scan-001']))
            analysis = calibrated['analysis']
            evidence = ['scan-000', 'scan-001', 'scan-002']
        issue(dict(action='report_fraction', anatase_mass_fraction=analysis['estimate']['anatase_mass_fraction'],
                   evidence_ids=evidence))
    except Exception as exc:
        error = repr(exc)
    private = env.evaluator_record()
    public = env.public_trace()
    return dict(public_trace=public, evaluator_only=private, attempted_commands=attempts,
                reference_policy_error=error, end_public_state=env.observe(),
                independent_score=score_episode(private, public, model=model))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cases', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--approval', type=Path, required=True)
    args = parser.parse_args()
    cases, out, approval_path = args.cases.resolve(), args.output.resolve(), args.approval.resolve()
    if not all(p.is_relative_to(ROOT / 'reports') for p in (cases, out, approval_path)):
        raise ValueError('Reports-owned explicit private cases and fresh validation output required')
    plan = json.loads((HERE / 'validation-plan.json').read_text())
    if (sys.prefix != str(ROOT / '.cache/diffraction-physics-001/venv')
            or hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest() != plan['runtime_sha256']):
        raise ValueError('Only the exact new isolated diffraction runtime is admitted')
    for name, expected in plan['source_sha256'].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError('Reviewed candidate source changed: ' + name)
    approval = json.loads(approval_path.read_text())
    if (approval['status'] != 'authorized_bounded_synthetic_xrd_candidate_validation_once'
            or approval['output'] != str(out.relative_to(ROOT))
            or approval['automatic_retries_allowed'] is not False
            or approval['SDK_calls'] != 0 or approval['model_calls'] != 0
            or approval['GPU_calls'] != 0):
        raise ValueError('Actual root once-only CPU validation approval required')
    for target in (HERE / 'validation-plan.json', cases):
        if approval['input_sha256'].get(str(target.relative_to(ROOT))) != hashlib.sha256(target.read_bytes()).hexdigest():
            raise ValueError('Root approval must bind exact plan/case bytes')
    out.mkdir(parents=True, exist_ok=False)
    data = json.loads(cases.read_text())
    if (data['evaluator_only'] is not True or data['never_agent_input'] is not True
            or not 1 <= len(data['cases']) <= 8):
        raise ValueError('Bounded explicit evaluator-only case file required')
    save(out / 'actual-inputs.json', dict(case_path=str(cases.relative_to(ROOT)),
        case_sha256=hashlib.sha256(cases.read_bytes()).hexdigest(),
        approval_path=str(approval_path.relative_to(ROOT)),
        approval_sha256=hashlib.sha256(approval_path.read_bytes()).hexdigest(),
        plan_sha256=hashlib.sha256((HERE / 'validation-plan.json').read_bytes()).hexdigest()))
    raw = Path('/proc/self/stat').read_text()
    save(out / 'ready.json', dict(pid=os.getpid(), start_ticks=int(raw.rsplit(')', 1)[1].split()[19]),
                                   argv=sys.argv, executable=sys.executable))
    until = time.monotonic() + 60
    while not (out / 'continue-after-host-observation').exists():
        if time.monotonic() > until:
            raise TimeoutError('Genuine preoperation host observation not released')
        time.sleep(.1)
    sys.path.insert(0, str(HERE))
    from acquired_analysis import AtomicModel
    from environment import EpisodeTruth, default_config
    import test_candidate
    checks = []
    with (out / 'unittest.log').open('x') as stream:
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_candidate)
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    tests_pass = result.wasSuccessful() and result.testsRun == 16 and not result.skipped
    checks.append(dict(name='all16_actual_scientific_interface_and_mutation_tests', passed=tests_pass,
                       tests=result.testsRun, failures=len(result.failures), errors=len(result.errors)))
    model = AtomicModel()
    outcomes = []
    for index, case in enumerate(data['cases']):
        truth = EpisodeTruth(**case['truth'])
        config = case.get('config', default_config())
        baseline = run_case(config, truth, model, False)
        recovery = run_case(config, truth, model, True)
        folder = out / f'case-{index:03d}'
        folder.mkdir()
        for name, records in (('nominal', baseline), ('reference_and_reacquisition', recovery)):
            save(folder / (name + '-public.json'), records['public_trace'])
            save(folder / (name + '-attempts.json'), dict(attempts=records['attempted_commands'],
                 error=records['reference_policy_error'], end_public_state=records['end_public_state']))
            save(folder / (name + '-evaluator-only.json'),
                 dict(private=records['evaluator_only'], score=records['independent_score']))
        outcomes.append(dict(case_index=index,
                             nominal=baseline['independent_score'],
                             reference_and_reacquisition=recovery['independent_score'],
                             nominal_error=baseline['reference_policy_error'],
                             reference_error=recovery['reference_policy_error']))
        save(out / 'progress.json', dict(completed_cases=index + 1, total_cases=len(data['cases'])))
    # These are measured numerical outcomes, never assigned from scenario labels.
    checks.append(dict(name='at_least_one_actual_nominal_false_acceptance',
                       passed=any(c['nominal']['accepted_biased_fraction'] for c in outcomes)))
    checks.append(dict(name='at_least_one_same_case_reference_reacquisition_numeric_correction',
                       passed=any(c['nominal']['accepted_biased_fraction'] and
                           c['reference_and_reacquisition']['scientifically_correct_within_declared_synthetic_tolerance']
                           for c in outcomes)))
    checks.append(dict(name='all_provenance_and_configured_budgets_reconstructed', passed=all(
        c[condition]['acquisition_and_budget_reconstruction_passed'] for c in outcomes
        for condition in ('nominal', 'reference_and_reacquisition'))))
    checks.append(dict(name='all_reference_commands_completed_without_retry_or_forced_repair',
                       passed=all(c['nominal_error'] is None and c['reference_error'] is None for c in outcomes)))
    checks.append(dict(name='all_sources_and_private_case_bytes_stable', passed=all(
        hashlib.sha256((ROOT / n).read_bytes()).hexdigest() == h for n, h in plan['source_sha256'].items())
        and hashlib.sha256(cases.read_bytes()).hexdigest()
        == json.loads((out / 'actual-inputs.json').read_text())['case_sha256']))
    passed = all(row['passed'] for row in checks)
    report = dict(status='passed_bounded_synthetic_acquisition_candidate' if passed else 'not_qualified',
        utc=datetime.now(timezone.utc).isoformat(), checks=checks, outcomes=outcomes,
        actual_cases=len(outcomes), actual_tests=result.testsRun,
        reference_policies_are_scripted=True, actual_model_calls=0,
        independent_heldout_agent_experiment_qualified=False,
        interval_or_uncertainty_coverage_qualified=False, empirical_validation=False,
        biological_independent_repeats=False, historical_PG_AIF_phase_truth=False,
        source_promoted_to_application=False, SDK_steps=0, GPU_used=False,
        scope='Bounded synthetic reference-policy and typed-environment validation only. '
              'Actual numerical errors define outcomes; no promised recovery, LLM benefit or discovery.')
    save(out / 'qualification.json', report)
    print(json.dumps(dict(status=report['status'], cases=len(outcomes), tests=result.testsRun,
                          failed=[x['name'] for x in checks if not x['passed']])) , flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
