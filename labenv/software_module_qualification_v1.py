"""A complete software suite with one fresh owned process per test module.

The coordinator imports no tests. Process isolation changes the execution
architecture; it does not repair or qualify a long-lived interpreter.
"""
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import traceback
import unittest

from labenv.owned_command import run_owned, watch_parent
from scripts.qualify_software import source_manifest

ROOT = Path(__file__).resolve().parents[1]
ENTRY = ROOT/'scripts/qualify_software_isolated_modules_v1.py'
MODE = 'fresh_process_per_test_module_v1'
BASELINE = 'reports/software-qualification-170/unittest.log'
BASELINE_SHA256 = '7331728fe93b24c9695e4acd5d9340336e6531a10f02988e9498d28b9c9abc35'
BASELINE_COUNT = 1311


def require(value, message):
    if not value:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path = Path(path)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    temporary.replace(path)


def journal(path, value):
    with Path(path).open('a') as stream:
        stream.write(json.dumps(value, allow_nan=False)+'\n')
        stream.flush()
        os.fsync(stream.fileno())


def clean_exit(record):
    return (record.get('status') == 'exited' and type(record.get('returncode')) is int
        and record['returncode'] == 0 and record.get('stopped') is True
        and not any(record.get(name) for name in ('interruption_signal', 'termination_signal', 'forced_kill')))


def runtime_identity():
    return dict(executable=sys.executable, executable_sha256=sha(sys.executable), python_version=sys.version,
        environment={name:os.environ.get(name) for name in ('PYTHONPATH', 'PYTHONNOUSERSITE',
            'CUDA_VISIBLE_DEVICES', 'OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'PYTHONDONTWRITEBYTECODE')})


def module_inventory(root):
    root = Path(root).resolve()
    paths = sorted((root/'tests').glob('test_*.py'))
    require(bool(paths), 'Every current tests/test_*.py module is required')
    require(all(path.is_file() and path.resolve().is_relative_to(root) for path in paths),
        'A test module escapes the declared root')
    return [str(path.relative_to(root)) for path in paths]


def parse_baseline(text, *, expected_count):
    # Six original tests print on the same line after "...". The canonical
    # start prefix identifies each test independently of its eventual outcome.
    ids = re.findall(r'^\w+ \(([^)]+)\) \.\.\. ', text, re.MULTILINE)
    footer = re.findall(r'^Ran (\d+) tests in ', text, re.MULTILINE)
    require(footer == [str(expected_count)] and len(ids) == expected_count
        and len(set(ids)) == len(ids), 'Complete unique baseline test IDs/count required')
    return ids


def production_baseline():
    path = ROOT/BASELINE
    require(sha(path) == BASELINE_SHA256, 'Original complete failed170 log changed')
    ids = parse_baseline(path.read_text(), expected_count=BASELINE_COUNT)
    return dict(path=BASELINE, sha256=BASELINE_SHA256, test_count=BASELINE_COUNT, test_ids=ids)


def prepare_campaign(root, output, *, production=True, fixture_ids=None):
    """Fixture mode exercises this same architecture without production claims."""
    root, output = Path(root).resolve(), Path(output).resolve()
    require(not production or root == ROOT, 'Production qualification requires the actual repository root')
    output.mkdir(parents=True, exist_ok=False)
    sources = source_manifest(root)
    modules = module_inventory(root)
    baseline = production_baseline() if production else dict(path=None, sha256=None,
        test_count=len(fixture_ids or []), test_ids=list(fixture_ids or []), fixture=True)
    require(bool(baseline['test_ids']) and len(set(baseline['test_ids'])) == len(baseline['test_ids']),
        'A unique explicit baseline test inventory is required')
    require({test_id.split('.')[0] for test_id in baseline['test_ids']}
        <= {Path(name).stem for name in modules}, 'Baseline test module omitted from current membership')
    save(output/'source-snapshot.json', sources)
    admission = dict(schema_version='module-isolated-software-admission-1',
        qualification_mode=MODE, production_scope=production, root=str(root), module_inventory=modules,
        source_snapshot_sha256=sha(output/'source-snapshot.json'), baseline=baseline,
        runtime=runtime_identity(),
        original_source_manifest_path='scripts/qualify_software.py',
        original_source_manifest_sha256=sha(ROOT/'scripts/qualify_software.py'))
    save(output/'admission.json', admission)
    save(output/'qualification.json', dict(status='running', test_count=None, source_sha256=sources,
        qualification_mode=MODE, production_scope=production, production_full_suite_qualified=False))
    return sha(output/'admission.json')


def read_admission(output, digest):
    output = Path(output).resolve()
    require(sha(output/'admission.json') == digest, 'Original module admission changed')
    admission = json.loads((output/'admission.json').read_text())
    root = Path(admission['root']).resolve()
    require(admission['schema_version'] == 'module-isolated-software-admission-1'
        and admission['qualification_mode'] == MODE and type(admission['production_scope']) is bool
        and (not admission['production_scope'] or root == ROOT), 'Exact module architecture/scope required')
    require(sha(output/'source-snapshot.json') == admission['source_snapshot_sha256'],
        'Original full source snapshot changed')
    sources = json.loads((output/'source-snapshot.json').read_text())
    require(module_inventory(root) == admission['module_inventory'], 'Exact sorted module membership changed or omitted')
    require(source_manifest(root) == sources, 'Full source membership/bytes changed')
    require(admission['original_source_manifest_path'] == 'scripts/qualify_software.py'
        and admission['original_source_manifest_sha256'] == sha(ROOT/'scripts/qualify_software.py'),
        'The original immutable full source-manifest function changed')
    require(admission['runtime'] == runtime_identity(), 'The admitted interpreter bytes/version/input environment changed')
    if admission['production_scope']:
        require(admission['baseline'] == production_baseline(), 'All1311 original IDs must remain admitted')
    return admission, sources


def module_folder(output, index, module):
    return Path(output)/'modules'/f'{index:04d}-{Path(module).stem}'


def test_ids(suite):
    result = []
    for item in suite:
        result.extend(test_ids(item) if isinstance(item, unittest.TestSuite) else [item.id()])
    return result


def process_generation():
    raw = Path('/proc/self/stat').read_text()
    fields = raw.rsplit(')', 1)[1].split()
    return dict(pid=os.getpid(), start_ticks=int(fields[19]), parent_pid=int(fields[1]),
        executable=sys.executable, raw_stat=raw)


def module_worker(output, digest, index):
    watch_parent()
    output = Path(output).resolve()
    admission, sources = read_admission(output, digest)
    require(type(index) is int and 0 <= index < len(admission['module_inventory']), 'Exact admitted module index required')
    name = admission['module_inventory'][index]
    folder = module_folder(output, index, name)
    folder.mkdir(parents=True, exist_ok=True)
    require(not (folder/'worker-start.json').exists(), 'An admitted module may be invoked only once')
    generation = process_generation()
    runtime = runtime_identity()
    save(folder/'worker-start.json', dict(module=name, index=index, process_generation=generation,
        runtime=runtime, source_sha256=sources, qualification_mode=MODE, production_scope=admission['production_scope']))
    started, finished = [], []
    discovered = []
    result = None
    exception = None
    try:
        with (folder/'unittest.log').open('w') as stream, redirect_stdout(stream), redirect_stderr(stream):
            root = Path(admission['root'])
            sys.path.insert(0, str(root/'tests'))
            spec = importlib.util.spec_from_file_location(Path(name).stem, root/name)
            require(spec is not None and spec.loader is not None, 'Exact module loader required')
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            suite = unittest.defaultTestLoader.loadTestsFromModule(module)
            discovered = test_ids(suite)
            require(bool(discovered) and len(discovered) == len(set(discovered)),
                'Each admitted module must expose its exact nonempty unique test inventory')
            require(all(test_id.startswith(Path(name).stem+'.') for test_id in discovered),
                'A module may not substitute another module\'s tests')
            save(folder/'test-inventory.json', dict(module=name, test_count=len(discovered), test_ids=discovered))

            class RecordedResult(unittest.TextTestResult):
                def startTest(self, test):
                    started.append(test.id())
                    journal(folder/'test-events.jsonl', dict(event='start', test_id=test.id()))
                    super().startTest(test)
                def stopTest(self, test):
                    finished.append(test.id())
                    journal(folder/'test-events.jsonl', dict(event='finish', test_id=test.id()))
                    super().stopTest(test)

            result = unittest.TextTestRunner(stream=stream, verbosity=2, resultclass=RecordedResult).run(suite)
    except BaseException as exc:
        exception = dict(error=repr(exc), traceback=traceback.format_exc())
        save(folder/'exception.json', exception)
    unchanged = source_manifest(Path(admission['root'])) == sources
    passed = (result is not None and result.wasSuccessful() and not result.skipped and not result.expectedFailures
        and not result.unexpectedSuccesses and unchanged and started == finished == discovered
        and result.testsRun == len(discovered) and exception is None)
    report = dict(schema_version='module-isolated-software-module-1', status='passed' if passed else 'failed',
        qualification_mode=MODE, production_scope=admission['production_scope'], module=name, index=index,
        process_generation=generation, runtime=runtime, test_count=result.testsRun if result is not None else 0,
        failures=len(result.failures) if result is not None else 0,
        errors=len(result.errors) if result is not None else 1,
        skipped=len(result.skipped) if result is not None else 0,
        expected_failures=len(result.expectedFailures) if result is not None else 0,
        unexpected_successes=len(result.unexpectedSuccesses) if result is not None else 0,
        discovered_test_ids=discovered, started_test_ids=started, finished_test_ids=finished,
        sources_unchanged_during_run=unchanged, source_sha256=sources, exception=exception)
    save(folder/'module-result.json', report)
    return 0 if passed else 1


def validate_module_result(report, owner, *, module, index, sources, command, production_scope, runtime):
    require(clean_exit(owner) and owner['command'] == command, 'Module process failed, signalled or interrupted')
    require(report['schema_version'] == 'module-isolated-software-module-1' and report['status'] == 'passed'
        and report['qualification_mode'] == MODE and report['production_scope'] is production_scope
        and report['runtime'] == runtime
        and report['module'] == module and report['index'] == index
        and report['process_generation']['pid'] == owner['owned_pid']
        and report['process_generation']['start_ticks'] == owner['owned_start_ticks']
        and report['process_generation']['parent_pid'] == owner['coordinator_pid'],
        'Module result does not bind its exact fresh owned generation')
    generation = report['process_generation']
    raw = generation['raw_stat'].rsplit(')', 1)[1].split()
    require(generation['raw_stat'].split(' ', 1)[0] == str(owner['owned_pid'])
        and int(raw[19]) == owner['owned_start_ticks'] and int(raw[1]) == owner['coordinator_pid']
        and generation['executable'] == command[0], 'Raw module process/runtime generation differs')
    ids = report['discovered_test_ids']
    require(bool(ids) and len(ids) == len(set(ids)) and report['started_test_ids'] == report['finished_test_ids'] == ids
        and type(report['test_count']) is int and report['test_count'] == len(ids)
        and all(test_id.startswith(Path(module).stem+'.') for test_id in ids)
        and all(type(report[key]) is int and report[key] == 0 for key in
            ('failures', 'errors', 'skipped', 'expected_failures', 'unexpected_successes'))
        and report['exception'] is None,
        'Incomplete, skipped, failed or duplicate test execution')
    require(report['source_sha256'] == sources and report['sources_unchanged_during_run'] is True,
        'Module source inventory changed')
    return ids


def read_events(path):
    """Keep a fatal module's flushed start prefix; it need not have a finish."""
    started, finished = [], []
    pending = None
    if Path(path).exists():
        for line in Path(path).read_text().splitlines():
            row = json.loads(line)
            require(type(row.get('test_id')) is str, 'Malformed test event identity')
            if row.get('event') == 'start':
                require(pending is None, 'Overlapping or reordered test starts')
                pending = row['test_id']
                started.append(pending)
            else:
                require(row.get('event') == 'finish' and pending == row['test_id'], 'Unmatched test finish')
                finished.append(pending)
                pending = None
    return started, finished


def aggregate_ids(baseline, actual):
    require(len(actual) == len(set(actual)), 'Duplicate global test IDs cannot count as extra coverage')
    missing = list((Counter(baseline)-Counter(actual)).elements())
    require(not missing, 'Original complete baseline test IDs omitted: '+repr(missing))
    return dict(baseline_test_count=len(baseline), actual_test_count=len(actual), baseline_missing_test_ids=[],
        additional_test_ids=[name for name in actual if name not in set(baseline)])


def coordinator(output, digest):
    watch_parent()
    output = Path(output).resolve()
    admission = None
    sources = json.loads((output/'source-snapshot.json').read_text())
    attempts, actual_ids, all_started, all_finished = [], [], [], []
    known_count = failures = errors = skipped = 0
    error = None
    id_coverage = {}
    incomplete = False
    try:
        admission, sources = read_admission(output, digest)
        for index, name in enumerate(admission['module_inventory']):
            read_admission(output, digest)
            folder = module_folder(output, index, name)
            folder.mkdir(parents=True, exist_ok=False)
            command = [sys.executable, '-X', 'faulthandler', '-u', str(ENTRY), '--output', str(output),
                '--module-worker', '--module-index', str(index), '--admission-sha256', digest]
            attempt = dict(index=index, module=name, command=command, status='issued',
                started_utc=datetime.now(timezone.utc).isoformat())
            attempts.append(attempt)
            incomplete = True
            journal(output/'module-events.jsonl', attempt)
            save(output/'module-progress.json', dict(status='running', attempts=attempts, completed_test_count=known_count))
            try:
                owner = run_owned(command, folder/'command', cwd=Path(admission['root']))
            except BaseException:
                incomplete = True
                if (folder/'command/owner.json').exists():
                    attempt.update(owner=json.loads((folder/'command/owner.json').read_text()),
                        owner_sha256=sha(folder/'command/owner.json'), status='ownership_exception')
                raise
            attempt.update(status='returned', owner=owner, owner_sha256=sha(folder/'command/owner.json'))
            attempt['artifact_sha256'] = {str(path.relative_to(output)):sha(path) for path in
                (folder/'worker-start.json', folder/'unittest.log', folder/'test-inventory.json',
                 folder/'test-events.jsonl', folder/'module-result.json', folder/'exception.json',
                 folder/'command/owner.json', folder/'command/stdout-stderr.log') if path.exists()}
            observed_started, observed_finished = read_events(folder/'test-events.jsonl')
            all_started.extend(observed_started)
            all_finished.extend(observed_finished)
            if (folder/'test-events.jsonl').exists():
                attempt.update(test_events_path=str((folder/'test-events.jsonl').relative_to(output)),
                    test_events_sha256=sha(folder/'test-events.jsonl'),
                    observed_test_starts=len(observed_started), observed_test_finishes=len(observed_finished))
            if (folder/'module-result.json').exists():
                report = json.loads((folder/'module-result.json').read_text())
                attempt.update(result_path=str((folder/'module-result.json').relative_to(output)),
                    result_sha256=sha(folder/'module-result.json'),
                    result_summary={key:report.get(key) for key in ('status','test_count','failures','errors','skipped')})
                known_count += report.get('test_count', 0)
                failures += report.get('failures', 0)
                errors += report.get('errors', 0)
                skipped += report.get('skipped', 0)
                incomplete = False
            else:
                incomplete = True
                raise ValueError('Module process exited without a final result: '+name)
            ids = validate_module_result(report, owner, module=name, index=index, sources=sources, command=command,
                production_scope=admission['production_scope'], runtime=admission['runtime'])
            inventory = json.loads((folder/'test-inventory.json').read_text())
            require(inventory == dict(module=name, test_count=len(ids), test_ids=ids)
                and observed_started == observed_finished == ids,
                'Discovered, executed and retained test-event inventories differ')
            attempt.update(test_inventory_path=str((folder/'test-inventory.json').relative_to(output)),
                test_inventory_sha256=sha(folder/'test-inventory.json'))
            attempt['status'] = 'passed'
            actual_ids.extend(ids)
            journal(output/'module-events.jsonl', dict(index=index, module=name, status='passed',
                owner_sha256=attempt['owner_sha256'], result_sha256=attempt['result_sha256']))
            save(output/'module-progress.json', dict(status='running', attempts=attempts, completed_test_count=known_count))
        id_coverage = aggregate_ids(admission['baseline']['test_ids'], actual_ids)
        generations = [(row['owner']['owned_pid'], row['owner']['owned_start_ticks']) for row in attempts]
        require(len(set(generations)) == len(generations), 'Every module requires a distinct fresh process generation')
        require(all(sha(output/name) == digest for row in attempts
            for name, digest in row['artifact_sha256'].items()), 'An earlier retained module artifact changed')
        read_admission(output, digest)
    except BaseException as exc:
        error = repr(exc)
        save(output/'coordinator-exception.json', dict(error=error, traceback=traceback.format_exc()))
    unchanged = admission is not None and source_manifest(Path(admission['root'])) == sources
    complete = (error is None and unchanged and len(attempts) == len(admission['module_inventory'])
        and actual_ids == all_started == all_finished and len(actual_ids) == known_count
        and failures == errors == skipped == 0)
    report = dict(schema_version='module-isolated-software-result-1', status='passed' if complete else 'failed',
        qualification_mode=MODE, production_scope=bool(admission and admission['production_scope']),
        runtime=admission['runtime'] if admission else None,
        production_full_suite_qualified=bool(complete and admission['production_scope']),
        test_count=None if incomplete else known_count, completed_test_count=known_count,
        failures=failures, errors=errors if failures or errors or skipped else int(error is not None),
        skipped=skipped, unittest_errors=None if incomplete else errors,
        infrastructure_errors=int(error is not None), source_sha256=sources,
        sources_unchanged_during_run=bool(unchanged), module_inventory=admission['module_inventory'] if admission else [],
        expected_module_workers=len(admission['module_inventory']) if admission else None,
        module_invocations_issued=len(attempts),
        actual_module_workers_started=sum(type(row.get('owner', {}).get('owned_pid')) is int for row in attempts),
        completed_module_workers=sum(row['status'] == 'passed' for row in attempts),
        attempts=attempts, test_ids=all_started, finished_test_ids=all_finished,
        observed_test_starts=len(all_started), observed_test_finishes=len(all_finished),
        verified_complete_module_test_ids=actual_ids, test_id_coverage=id_coverage, error=error,
        long_lived_runtime_repaired=False, root_cause_identified=False,
        scope='Complete software tests in fresh per-module owned processes; fixture scope cannot qualify production. No long-lived runtime stability, causal repair, science or physics qualification.')
    save(output/'coordinator-result.json', report)
    save(output/'module-progress.json', dict(status=report['status'], attempts=attempts,
        completed_test_count=known_count, actual_module_workers_started=report['actual_module_workers_started'], error=error))
    return 0 if complete else 1
