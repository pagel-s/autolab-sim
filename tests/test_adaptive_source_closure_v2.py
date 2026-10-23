from pathlib import Path
import tempfile
import unittest
from labenv.adaptive_source_closure_v2 import application_dependencies, native_registry


class AdaptiveSourceClosureTests(unittest.TestCase):
    def test_current_native_registry_and_late_imports_are_in_full_closure(self):
        root = Path(__file__).resolve().parents[1]
        entries = ['scripts/run_adaptive_scientific_campaign.py']
        paths = set(application_dependencies(root, entries))
        self.assertTrue(set(native_registry(root)).issubset(paths))
        for name in ('native_support.py', 'native_dynamics.py', 'native_placement.py', 'room_instrument_runtime.py', 'room_world_scene.py'):
            self.assertIn(root/'labenv'/name, paths)

    def test_relative_alias_and_dynamic_filename_child_are_traversed_before_freeze(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'scripts').mkdir(); (root/'labenv').mkdir()
            names = ['native_lab_runner.py', 'native_support.py', 'native_dynamics.py', 'native_placement.py', 'native_session_control.py']
            (root/'scripts/qualify_native_labs.py').write_text('sources = '+repr(names)+'\nreport = {}\n')
            for name in names: (root/'labenv'/name).write_text('')
            (root/'labenv/native_lab_runner.py').write_text('from . import late_child\n')
            (root/'labenv/late_child.py').write_text("filename = 'last_child.py'\n")
            (root/'labenv/last_child.py').write_text('')
            (root/'scripts/actor.py').write_text('')
            paths = set(application_dependencies(root, ['scripts/actor.py']))
            self.assertIn(root/'labenv/late_child.py', paths)
            self.assertIn(root/'labenv/last_child.py', paths)

    def test_unresolved_explicit_native_source_refuses_admission(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); (root/'scripts').mkdir()
            (root/'scripts/qualify_native_labs.py').write_text("sources=['missing_required.py']\nreport={}\n")
            with self.assertRaisesRegex(ValueError, 'does not resolve'): native_registry(root)


if __name__ == '__main__': unittest.main()
