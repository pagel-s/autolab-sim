"""Actual fresh-process fixture contracts; never recursively run the full suite."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

from labenv.owned_command import run_owned
from labenv import software_module_qualification_v1 as qualifier

ROOT = Path(__file__).resolve().parents[1]


class ModuleIsolationContracts(unittest.TestCase):
    def fixture(self, directory, modules, baseline=None):
        root = Path(directory)/'fixture'
        (root/'tests').mkdir(parents=True)
        for name, body in modules.items():
            (root/'tests'/name).write_text('import unittest\n'+body)
        ids = baseline or [Path(name).stem+'.Fixture.test_one' for name in sorted(modules)]
        output = Path(directory)/'campaign'
        digest = qualifier.prepare_campaign(root, output, production=False, fixture_ids=ids)
        return root, output, digest

    def run_fixture(self, root, output, digest):
        command = [sys.executable, '-X', 'faulthandler', '-u', str(qualifier.ENTRY),
            '--output', str(output), '--coordinator', '--admission-sha256', digest]
        owner = run_owned(command, output/'fixture-supervision', cwd=root)
        report = json.loads((output/'coordinator-result.json').read_text())
        return owner, report

    def test_actual_workers_are_fresh_distinct_generations_and_fixture_never_qualifies_production(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            root, output, digest = self.fixture(folder, {
                'test_a.py':'import builtins\nclass Fixture(unittest.TestCase):\n def test_one(self): builtins._module_isolation_sentinel=7\n',
                'test_b.py':'import builtins\nclass Fixture(unittest.TestCase):\n def test_one(self): self.assertFalse(hasattr(builtins,"_module_isolation_sentinel"))\n'})
            owner, report = self.run_fixture(root, output, digest)
            self.assertTrue(qualifier.clean_exit(owner))
            self.assertEqual(report['status'], 'passed')
            self.assertEqual(report['test_count'], 2)
            self.assertEqual(report['actual_module_workers_started'], 2)
            self.assertFalse(report['production_full_suite_qualified'])
            generations = [(row['owner']['owned_pid'], row['owner']['owned_start_ticks']) for row in report['attempts']]
            self.assertEqual(len(set(generations)), 2)
            self.assertEqual([row['module'] for row in report['attempts']], ['tests/test_a.py','tests/test_b.py'])

    def test_first_failed_module_stops_without_retry_or_later_worker(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            root, output, digest = self.fixture(folder, {
                'test_a.py':'class Fixture(unittest.TestCase):\n def test_one(self): self.fail("deliberate fixture")\n',
                'test_b.py':'class Fixture(unittest.TestCase):\n def test_one(self): pass\n'})
            owner, report = self.run_fixture(root, output, digest)
            self.assertEqual(owner['returncode'], 1)
            self.assertEqual(report['status'], 'failed')
            self.assertEqual(report['failures'], 1)
            self.assertEqual(report['test_ids'], ['test_a.Fixture.test_one'])
            self.assertEqual(report['module_invocations_issued'], 1)
            self.assertEqual(len(report['attempts']), 1)
            self.assertTrue((output/'modules/0000-test_a/unittest.log').exists())
            self.assertFalse((output/'modules/0001-test_b').exists())

    def test_signal_is_retained_with_partial_test_events_and_no_final_result(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            root, output, digest = self.fixture(folder, {
                'test_a.py':'import os,signal\nclass Fixture(unittest.TestCase):\n def test_one(self): os.kill(os.getpid(),signal.SIGTERM)\n',
                'test_b.py':'class Fixture(unittest.TestCase):\n def test_one(self): pass\n'})
            owner, report = self.run_fixture(root, output, digest)
            self.assertEqual(owner['returncode'], 1)
            self.assertEqual(report['attempts'][0]['owner']['returncode'], -15)
            self.assertIsNone(report['test_count'])
            self.assertEqual(report['actual_module_workers_started'], 1)
            self.assertEqual(report['test_ids'], ['test_a.Fixture.test_one'])
            self.assertEqual(report['finished_test_ids'], [])
            self.assertFalse((output/'modules/0000-test_a/module-result.json').exists())
            events = (output/'modules/0000-test_a/test-events.jsonl').read_text()
            self.assertIn('"event": "start"', events)
            self.assertNotIn('"event": "finish"', events)

    def test_skipped_test_is_an_actual_failed_module(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            root, output, digest = self.fixture(folder, {'test_a.py':
                'class Fixture(unittest.TestCase):\n @unittest.skip("deliberate fixture")\n def test_one(self): pass\n'})
            _, report = self.run_fixture(root, output, digest)
            self.assertEqual(report['status'], 'failed')
            self.assertEqual(report['skipped'], 1)
            self.assertFalse(report['production_full_suite_qualified'])

    def test_omitted_module_or_added_membership_is_refused_before_any_worker(self):
        for change in ('omit', 'add'):
            with self.subTest(change=change), tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
                root, output, digest = self.fixture(folder, {
                    'test_a.py':'class Fixture(unittest.TestCase):\n def test_one(self): pass\n',
                    'test_b.py':'class Fixture(unittest.TestCase):\n def test_one(self): pass\n'})
                if change == 'omit':
                    admission = json.loads((output/'admission.json').read_text())
                    admission['module_inventory'].pop()
                    qualifier.save(output/'admission.json', admission)
                    digest = qualifier.sha(output/'admission.json')
                else:
                    (root/'tests/test_c.py').write_text('import unittest\n')
                _, report = self.run_fixture(root, output, digest)
                self.assertEqual(report['status'], 'failed')
                self.assertEqual(report['actual_module_workers_started'], 0)

    def test_changed_source_during_module_is_retained_and_stops_next_module(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            body = 'from pathlib import Path\nclass Fixture(unittest.TestCase):\n def test_one(self): Path(__file__).write_text("# changed fixture source\\n")\n'
            root, output, digest = self.fixture(folder, {'test_a.py':body,
                'test_b.py':'class Fixture(unittest.TestCase):\n def test_one(self): pass\n'})
            _, report = self.run_fixture(root, output, digest)
            self.assertEqual(report['status'], 'failed')
            self.assertFalse(report['sources_unchanged_during_run'])
            self.assertEqual(report['module_invocations_issued'], 1)
            self.assertFalse((output/'modules/0001-test_b').exists())

    def test_missing_baseline_ID_and_duplicate_ID_cannot_qualify_aggregation(self):
        with self.assertRaisesRegex(ValueError, 'omitted'):
            qualifier.aggregate_ids(['test_a.Fixture.test_one','test_b.Fixture.test_two'], ['test_a.Fixture.test_one'])
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            qualifier.aggregate_ids(['test_a.Fixture.test_one'], ['test_a.Fixture.test_one']*2)
        self.assertEqual(qualifier.aggregate_ids(['test_a.Fixture.test_one'],
            ['test_a.Fixture.test_one','test_c.Fixture.test_new'])['actual_test_count'], 2)

    def test_result_cannot_hide_started_ID_or_substitute_foreign_generation(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            root, output, digest = self.fixture(folder, {'test_a.py':'class Fixture(unittest.TestCase):\n def test_one(self): pass\n'})
            _, report = self.run_fixture(root, output, digest)
            attempt = report['attempts'][0]
            module = json.loads((output/attempt['result_path']).read_text())
            for mutation in ('omit', 'generation', 'mode', 'scope', 'foreign'):
                bad = copy.deepcopy(module)
                if mutation == 'omit': bad['started_test_ids'] = []
                elif mutation == 'generation': bad['process_generation']['start_ticks'] += 1
                elif mutation == 'mode': bad['qualification_mode'] = 'other'
                elif mutation == 'scope': bad['production_scope'] = True
                else:
                    bad['discovered_test_ids'] = bad['started_test_ids'] = bad['finished_test_ids'] = ['test_foreign.Fixture.test_one']
                with self.assertRaises(ValueError):
                    qualifier.validate_module_result(bad, attempt['owner'], module='tests/test_a.py', index=0,
                        sources=report['source_sha256'], command=attempt['command'], production_scope=False,
                        runtime=report['runtime'])

    def test_actual_complete_module_cannot_replace_a_missing_baseline_ID_with_another_test(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            root, output, digest = self.fixture(folder,
                {'test_a.py':'class Fixture(unittest.TestCase):\n def test_one(self): pass\n'},
                baseline=['test_a.Fixture.test_one', 'test_a.Fixture.test_missing'])
            _, report = self.run_fixture(root, output, digest)
            self.assertEqual(report['actual_module_workers_started'], 1)
            self.assertEqual(report['test_count'], 1)
            self.assertEqual(report['status'], 'failed')
            self.assertIn('test_missing', report['error'])

    def test_second_invocation_is_refused_without_rewriting_first_module_evidence(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            root, output, digest = self.fixture(folder,
                {'test_a.py':'class Fixture(unittest.TestCase):\n def test_one(self): pass\n'})
            _, report = self.run_fixture(root, output, digest)
            first = output/report['attempts'][0]['result_path']
            old_digest = qualifier.sha(first)
            command = [sys.executable, '-X', 'faulthandler', '-u', str(qualifier.ENTRY), '--output', str(output),
                '--module-worker', '--module-index', '0', '--admission-sha256', digest]
            owner = run_owned(command, output/'refused-second-invocation', cwd=root)
            self.assertNotEqual(owner['returncode'], 0)
            self.assertEqual(qualifier.sha(first), old_digest)

    def test_complete_real170_baseline_has1311_unique_IDs_and_all_original_modules(self):
        baseline = qualifier.production_baseline()
        self.assertEqual(baseline['test_count'], 1311)
        self.assertEqual(len(set(baseline['test_ids'])), 1311)
        modules = {Path(name).stem for name in qualifier.module_inventory(ROOT)}
        self.assertTrue({test_id.split('.')[0] for test_id in baseline['test_ids']} <= modules)
        self.assertEqual(len({test_id.split('.')[0] for test_id in baseline['test_ids']}), 234)

    def test_baseline_parser_handles_inline_output_but_refuses_incomplete_or_duplicate_log(self):
        log = 'test_one (test_a.Fixture.test_one) ... inline output\nok\nRan 1 tests in 0.1s\nFAILED (errors=1)\n'
        self.assertEqual(qualifier.parse_baseline(log, expected_count=1), ['test_a.Fixture.test_one'])
        for bad in (log.replace('Ran 1 tests', 'Ran 2 tests'), log.replace('Ran 1 tests in 0.1s', ''),
            log.replace('Ran 1 tests', 'test_one (test_a.Fixture.test_one) ... ok\nRan 2 tests')):
            with self.assertRaises(ValueError): qualifier.parse_baseline(bad, expected_count=1)


if __name__ == '__main__':
    unittest.main()
