"""Fault injection across the qualification/source/input admission boundary."""
import json
from pathlib import Path
import tempfile
import unittest

from labenv.native_prerequisite_contract_v1 import CONTROL_SOURCES, SDK_MODULES, freeze_prerequisites, sha


class PrerequisiteTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.folder = self.root / 'reports/qualified'
        self.out = self.root / 'reports/new'
        self.configuration = 'integrations/arena/furnished_interactive_workflow_v3.py'
        self.profile = {'qualification_sha256': 'declared-probe', 'substeps': 64}
        sources = {}
        for name in (*CONTROL_SOURCES, self.configuration):
            self.write(self.root / name, b'source\n')
            self.write(self.folder / 'sources' / name, b'source\n')
            sources[name] = sha(self.root / name)
        sdk = {}
        for i in range(4):
            name = f'vendor/sdk-{i}.py'
            self.write(self.root / name, b'sdk\n')
            self.write(self.folder / 'sdk' / name, b'sdk\n')
            sdk[name] = sha(self.root / name)
        self.json('numerical-profile.json', self.profile)
        self.json('network.json', {'network': 'actual frozen input'})
        self.json('trajectories.json', [])
        self.json('worker/owner.json', {'status': 'exited', 'returncode': 0})
        self.json('execution.json', dict(status='completed', qualified_numerical_profile=self.profile,
            actual_sdk_sources={SDK_MODULES[i]: dict(path=name, sha256=digest)
                for i, (name, digest) in enumerate(sdk.items())}))
        self.json('admission.json', dict(configuration_entrypoint=self.configuration,
            numerical_profile=self.profile, source_sha256=sources, sdk_sha256=sdk,
            frozen_input_sha256={'numerical-profile.json': sha(self.folder / 'numerical-profile.json')}))
        inputs = {name: sha(self.folder / name) for name in ('admission.json',
            'execution.json', 'worker/owner.json', 'network.json', 'trajectories.json', 'numerical-profile.json')}
        self.result = dict(status='passed', native_interactive_skills_qualified=True,
            native_complete_bounded_workflow_qualified=True,
            actual_native_training_reward_returns_qualified=True,
            checks=[dict(name='actual test', passed=True)], input_sha256=inputs)
        self.json('qualification.json', self.result)

    @staticmethod
    def write(path, raw):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def json(self, name, value):
        self.write(self.folder / name, (json.dumps(value) + '\n').encode())

    def freeze(self, paths=None):
        return freeze_prerequisites(self.root, self.out,
            [self.folder / 'qualification.json'] if paths is None else paths,
            flag='native_interactive_skills_qualified', configuration=self.configuration,
            profile=self.profile)

    def test_matching_receipt_copies_exact_bytes_and_binds_raw_inputs(self):
        row, = self.freeze()
        self.assertEqual(row['qualification'], 'reports/qualified/qualification.json')
        self.assertEqual(len(row['frozen_copy_sha256']), 4)
        self.assertIn('reports/qualified/trajectories.json', row['external_input_sha256'])
        for name, digest in row['frozen_copy_sha256'].items():
            self.assertEqual(sha(self.out / name), digest)

    def test_arbitrary_passed_report_and_missing_prerequisite_are_refused(self):
        with self.assertRaises(ValueError):
            self.freeze([])
        del self.result['native_interactive_skills_qualified']
        self.json('qualification.json', self.result)
        with self.assertRaises(ValueError):
            self.freeze()

    def test_changed_raw_execution_cannot_reuse_old_qualification(self):
        self.json('execution.json', {'status': 'completed'})
        with self.assertRaises(ValueError):
            self.freeze()

    def test_changed_controller_or_sdk_copy_is_refused(self):
        self.write(self.folder / 'sdk/vendor/sdk-0.py', b'changed\n')
        with self.assertRaises(ValueError):
            self.freeze()
        self.write(self.folder / 'sdk/vendor/sdk-0.py', b'sdk\n')
        self.write(self.root / CONTROL_SOURCES[0], b'changed\n')
        with self.assertRaises(ValueError):
            self.freeze()

    def test_different_solver_profile_cannot_qualify_new_run(self):
        self.profile = {**self.profile, 'substeps': 8}
        with self.assertRaises(ValueError):
            self.freeze()

    def test_outside_report_and_raw_path_escape_are_refused(self):
        with self.assertRaises(ValueError):
            self.freeze([self.root / 'qualification.json'])
        self.result['input_sha256']['../../outside.json'] = 'fake'
        self.json('qualification.json', self.result)
        with self.assertRaises(ValueError):
            self.freeze()

    def test_absolute_source_cannot_substitute_for_an_actual_copy(self):
        admission = json.loads((self.folder / 'admission.json').read_bytes())
        original = CONTROL_SOURCES[0]
        admission['source_sha256'][str(self.root / original)] = admission['source_sha256'][original]
        self.json('admission.json', admission)
        with self.assertRaises(ValueError):
            self.freeze()

    def test_sdk_module_names_are_not_interchangeable(self):
        execution = json.loads((self.folder / 'execution.json').read_bytes())
        execution['actual_sdk_sources']['unrelated.module'] = execution['actual_sdk_sources'].pop(SDK_MODULES[0])
        self.json('execution.json', execution)
        with self.assertRaises(ValueError):
            self.freeze()


if __name__ == '__main__':
    unittest.main()
