from pathlib import Path
import tempfile
import unittest

from scripts.qualify_software import source_manifest


class SoftwareSourceManifestTests(unittest.TestCase):
    def test_new_removed_and_changed_executables_invalidate_stability(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'labenv').mkdir();(root/'tests').mkdir()
            original=root/'labenv/engine.py';original.write_text('state=1\n')
            before=source_manifest(root)
            added=root/'tests/test_new_evidence.py';added.write_text('assert True\n')
            self.assertNotEqual(source_manifest(root),before)
            added.unlink();self.assertEqual(source_manifest(root),before)
            original.write_text('state=2\n');self.assertNotEqual(source_manifest(root),before)
            original.unlink();self.assertNotEqual(source_manifest(root),before)


if __name__=='__main__':unittest.main()
