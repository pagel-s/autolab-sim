"""Independent retained-record review of software168; no suite execution."""
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
checks, inputs = [], {}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def pin(path):
    path = Path(path)
    inputs[str(path.relative_to(ROOT))] = sha(path)
    return path


def read(relative):
    return json.loads(pin(ROOT / relative).read_text())


def check(name, passed):
    checks.append(dict(name=name, passed=bool(passed)))


a = read('reports/python-runtime-full-assessment-005/assessment.json')
q = read('reports/software-qualification-168/qualification.json')
s = read('reports/software-qualification-168/source-snapshot.json')
w = read('reports/software-qualification-168/worker-result.json')
o = read('reports/software-qualification-168/worker/owner.json')
old = read('reports/software-qualification-167/source-snapshot.json')
build = read('reports/python-stability-build-003/build.json')
prior = read('reports/python-runtime-full-assessment-004/assessment.json')
runtime = Path(a['command'][0])
command = [str(runtime), '-X', 'faulthandler', str(ROOT / 'scripts/qualify_software.py'), '--output', str(ROOT / 'reports/software-qualification-168')]
check('recorded_1271_tests_zero_failures_errors_skips', q['status'] == 'passed' and q['test_count'] == 1271 and all(q[key] == 0 for key in ('failures', 'errors', 'skipped')) and q['sources_unchanged_during_run'] is True)
check('exact893_manifest_worker_and_owner_agreement', len(s) == 893 and q['source_sha256'] == s and all(q[key] == value for key, value in w.items()) and q['supervision'] == o)
check('all879_previous_sources_unchanged_plus14_new_paths', len(set(s) - set(old)) == 14 and all(s.get(path) == value for path, value in old.items()))
check('all893_current_admitted_source_bytes_match', all(sha(ROOT / path) == value for path, value in s.items()))
paths = [*ROOT.glob('labenv/*.py'), *ROOT.glob('scripts/*.py'), *ROOT.glob('tests/test_*.py'), *ROOT.glob('integrations/arena/*.py'), *ROOT.glob('viewer/*')]
check('current_source_membership_exactly893', set(s) == {str(path.relative_to(ROOT)) for path in paths if path.is_file()})
check('assessment_result_and_raw_snapshot_hash_agree', a['software_result'] == {key: value for key, value in q.items() if key not in ('source_sha256', 'supervision')} and a['source_snapshot_sha256'] == inputs['reports/software-qualification-168/source-snapshot.json'] and a['isolated_runtime_suite_passed'] is True)
check('exact_supervisor_and_worker_commands', a['command'] == command and o['command'] == command[:4] + ['--worker'] + command[4:] and o['coordinator_pid'] == a['pid'])
pin(runtime)
check('actual_interpreter_bytes_match_same_build_and_prior_runtime', sha(runtime) == a['runtime_sha256'] == build['built_interpreter_sha256'] == prior['runtime_sha256'])
bootstrap = pin(ROOT / a['bootstrap_path'])
retained_bootstrap = pin(ROOT / 'reports/python-runtime-full-assessment-003/bootstrap/sitecustomize.py')
check('active_and_previous_saved_bootstrap_match_declared_qualified_bytes', sha(bootstrap) == sha(retained_bootstrap) == a['bootstrap_sha256'] == prior['bootstrap_sha256'])
check('explicit_cpu_package_environment_and_metadata', a['environment'] == prior['environment'] and a['environment']['CUDA_VISIBLE_DEVICES'] == '' and a['runtime_metadata']['executable'] == str(runtime) and a['runtime_metadata']['numpy_path'] == str(ROOT / 'vendor/IsaacLab/.venv/lib/python3.12/site-packages/numpy/__init__.py') and a['runtime_metadata']['numpy'] == '2.5.1' and a['metadata_returncode'] == 0)
check('clean_terminal_supervisor_worker_results', a['status'] == o['status'] == 'exited' and type(a['returncode']) is type(o['returncode']) is int and a['returncode'] == o['returncode'] == 0 and a['stopped'] is o['stopped'] is True and a['termination_signal'] is o['termination_signal'] is None and not o.get('interruption_signal') and not o.get('forced_kill'))
for role, pid, ticks, parent, expected in (
    ('supervisor', 2987690, 23225018, 2987687, command),
    ('worker', 2987691, 23225029, 2987690, o['command']),
):
    row = a[role + '_preterminal']
    before = row['stat_before'].rsplit(')', 1)[1].split()
    after = row['stat_after'].rsplit(')', 1)[1].split()
    check(role + '_genuine_saved_generation_argv_parent_cwd', row['pid'] == pid and row['start_ticks'] == ticks == int(before[19]) == int(after[19]) and row['ppid'] == parent == int(before[1]) == int(after[1]) and row['argv'] == expected and row['cwd'] == str(ROOT) and row['same_generation'] is True and before[0] not in ('Z', 'X', 'x') and after[0] not in ('Z', 'X', 'x') and row['stat_before'].split(' ', 1)[0] == row['stat_after'].split(' ', 1)[0] == str(pid))
check('worker_lifetime_nested_inside_root_assessment', a['started_unix'] <= datetime.fromisoformat(o['started_utc']).timestamp() <= datetime.fromisoformat(o['finished_utc']).timestamp() <= a['finished_unix'])
check('no_original_runtime_repair_or_causal_claim', all(a[key] is False for key in ('installed_runtime_modified', 'queued_jobs_modified', 'root_cause_identified', 'repair_established')))
log = pin(ROOT / 'reports/software-qualification-168/unittest.log').read_text()
check('retained_log_concludes1271_OK', 'Ran 1271 tests in ' in log and log.endswith('\nOK\n'))
for relative in ('reports/python-runtime-full-assessment-005/run.py', 'reports/python-runtime-full-assessment-005/metadata-stdout.txt', 'reports/python-runtime-full-assessment-005/metadata-stderr.txt', 'scripts/qualify_software.py', 'labenv/owned_command.py'):
    pin(ROOT / relative)
pin(Path(__file__))
result = dict(schema_version='python-runtime-independent-record-review-5', reviewed_utc=datetime.now(timezone.utc).isoformat(), status='passed' if all(row['passed'] for row in checks) else 'failed', checks=checks, check_count=len(checks), input_sha256=inputs, newly_admitted_source_paths=sorted(set(s) - set(old)), source_count=len(s), test_count=q['test_count'], review_runtime=dict(executable=sys.executable, sha256=sha(sys.executable)), scope='Independent retained result, current exact source/runtime bytes and saved host-generation review; no repeat of the full suite or model/SDK/service/job work.', original_runtime_repaired=False, scientific_qualification=False, physical_qualification=False)
with (OUT / 'review.json').open('x') as stream:
    stream.write(json.dumps(result, indent=2) + '\n')
print(json.dumps(dict(status=result['status'], check_count=len(checks), source_count=len(s), failed=[row['name'] for row in checks if not row['passed']])))
