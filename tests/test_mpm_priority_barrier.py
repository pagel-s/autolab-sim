import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.mpm_priority_barrier import execute, guard_admission, sha


class PriorityBarrierTests(unittest.TestCase):
    def fixture(self, root):
        (root / 'reports/barrier').mkdir(parents=True)
        (root / 'scripts').mkdir()
        source = root / 'scripts/run_mpm_gs_convergence.py'
        source.write_text('unchanged process\n')
        (root / 'reports/previous').mkdir()
        design = root / 'reports/previous/design.json'
        design.write_text('{"limit":0.02}\n')
        dependencies = []
        for name in ('science', 'native'):
            path = root / f'reports/{name}.json'
            path.write_text(json.dumps({'jobs': [{'pid': 123, 'start_ticks': 456, 'command': ['fixture']}]}))
            dependencies.append(dict(record=str(path.relative_to(root)), record_sha256=sha(path)))
        record = dict(schema_version='mpm-priority-barrier-1', scientific_success_inferred=False,
                      bound_files_sha256={str(source.relative_to(root)): sha(source)}, dependencies=dependencies,
                      child_command=['python', '-X', 'faulthandler', '-u', str(source), '--after-owner-record', str(root / 'reports/native.json'), '--output', str(root / 'reports/fresh')],
                      child_output='reports/fresh', previous_design='reports/previous/design.json', expected_design_sha256=sha(design))
        path = root / 'reports/barrier/admission.json'
        path.write_text(json.dumps(record))
        return path, sha(path)

    def test_all_exact_dependencies_precede_child_and_do_not_imply_science_success(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path, digest = self.fixture(root); seen = []
            def waiter(record, **kwargs):
                seen.append(record.name)
                return dict(status='owner_exited', scientific_success_inferred=False)
            def runner(command, output, **kwargs):
                self.assertEqual(seen, ['science.json', 'native.json'])
                (root / 'reports/fresh').mkdir()
                (root / 'reports/fresh/design.json').write_bytes((root / 'reports/previous/design.json').read_bytes())
                return dict(status='exited', returncode=1, stopped=True)
            self.assertEqual(execute(root, path, digest, waiter=waiter, runner=runner), 1)
            receipt = json.loads((path.parent / 'runtime.json').read_text())
            self.assertFalse(receipt['scientific_success_inferred'])
            self.assertTrue(receipt['same_original_numerical_design'])

    def test_changed_dependency_or_source_prevents_any_child(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path, digest = self.fixture(root)
            (root / 'reports/science.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'dependency admission changed'):
                guard_admission(root, path, digest)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path, digest = self.fixture(root)
            (root / 'scripts/run_mpm_gs_convergence.py').write_text('changed')
            with self.assertRaisesRegex(ValueError, 'source or predecessor evidence changed'):
                guard_admission(root, path, digest)

    def test_changed_limits_cannot_inherit_same_design(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path, digest = self.fixture(root)
            def waiter(record, **kwargs):
                return dict(status='owner_exited', scientific_success_inferred=False)
            def runner(command, output, **kwargs):
                (root / 'reports/fresh').mkdir()
                (root / 'reports/fresh/design.json').write_text('{"limit":0.2}')
                return dict(status='exited', returncode=0, stopped=True)
            with self.assertRaisesRegex(ValueError, 'original numerical design'):
                execute(root, path, digest, waiter=waiter, runner=runner)


if __name__ == '__main__':
    unittest.main()
