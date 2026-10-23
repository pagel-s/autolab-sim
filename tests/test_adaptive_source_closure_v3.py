from pathlib import Path
import tempfile
import unittest
from labenv.adaptive_source_closure_v3 import application_dependencies, owned_application_sources


class AdaptivePackageSnapshotTests(unittest.TestCase):
    def fixture(self, root):
        (root/'scripts').mkdir(); (root/'labenv').mkdir(); (root/'integrations').mkdir()
        names = ['native_lab_runner.py', 'native_support.py', 'native_dynamics.py', 'native_placement.py', 'native_session_control.py']
        (root/'scripts/qualify_native_labs.py').write_text('sources='+repr(names)+'\nreport={}\n')
        for name in names: (root/'labenv'/name).write_text('')
        (root/'scripts/actor.py').write_text('')

    def test_all_owned_sources_are_captured_without_import_or_AST_reachability(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); self.fixture(root); (root/'integrations/provider').mkdir()
            for name in ('labenv/__init__.py', 'labenv/environment.py', 'labenv/scenario.py', 'integrations/provider/future.py', 'entry.py'):
                (root/name).write_text('raise RuntimeError("Must never execute during capture")\n')
            paths = set(application_dependencies(root, ['scripts/actor.py']))
            for name in ('labenv/__init__.py', 'labenv/environment.py', 'labenv/scenario.py', 'integrations/provider/future.py', 'entry.py'):
                self.assertIn(root/name, paths)
            self.assertEqual(paths, set(owned_application_sources(root)))

    def test_installed_sdk_and_test_code_are_distinct_snapshot_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); self.fixture(root); (root/'vendor').mkdir(); (root/'tests').mkdir()
            (root/'vendor/sdk.py').write_text(''); (root/'tests/test_fixture.py').write_text('')
            paths = set(application_dependencies(root, ['scripts/actor.py']))
            self.assertNotIn(root/'vendor/sdk.py', paths); self.assertNotIn(root/'tests/test_fixture.py', paths)
            with self.assertRaisesRegex(ValueError, 'owned application'): application_dependencies(root, ['vendor/sdk.py'])

    def test_real_all_owned_inventory_includes_package_initialization_and_native_registry(self):
        root = Path(__file__).resolve().parents[1]
        paths = set(application_dependencies(root, ['scripts/run_adaptive_scientific_campaign_v2.py']))
        self.assertEqual(paths, set(owned_application_sources(root)))
        for name in ('__init__.py', 'environment.py', 'scenario.py', 'native_support.py', 'native_dynamics.py'):
            self.assertIn(root/'labenv'/name, paths)


if __name__ == '__main__': unittest.main()
