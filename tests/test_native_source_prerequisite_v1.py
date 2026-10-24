"""Typed closure adversaries; mocked reference assessment is not physical proof."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from labenv.native_source_prerequisite_v1 import capture_source_prerequisite, verify_source_prerequisite


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()


class SourcePrerequisiteTests(unittest.TestCase):
    def fixture(self):
        temporary = tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        root = Path(temporary.name); report = root/'reports/reference'; owner = root/'reports/owner'; output = root/'reports/model'
        report.mkdir(parents=True); owner.mkdir(); output.mkdir()
        flags = dict(native_source_retrieval_workflow_qualified=True, physical_source_execution_integrity_qualified=True,
                     published_source_lineage_qualified=True, terminal_supervisor_qualified=True,
                     native_elastic_assay_qualified=False, new_material_response=False)
        for name in ('qualification.json', 'admission.json', 'execution.json', 'worker/owner.json',
                     'trajectories.json', 'recorded-batches/batch-000/job-0/observation.json'):
            path = report/name; path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(dict(status='passed', **flags)) if name == 'qualification.json' else '{}')
        for name in ('launch.json', 'preterminal-live-generations.json', 'command/owner.json'):
            path = owner/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text('{}')
        external = root/'source.py'; external.write_text('# Exact unit fixture source, not a native run.\n')
        archive = root/'.cache/archive.zip'; archive.parent.mkdir(); archive.write_bytes(b'unit-fixture-only')
        def audit(actual_report, actual_root, *, owner_record):
            self.assertEqual((actual_report, actual_root, owner_record), (report, root, owner/'launch.json'))
            return dict(status='passed', **flags,
                input_sha256={str(p.relative_to(report)): sha(p) for p in report.rglob('*') if p.is_file()},
                external_input_sha256={str(p.relative_to(root)): sha(p) for p in [external, archive, *[p for p in owner.rglob('*') if p.is_file()]]})
        return root, report, owner/'launch.json', output, audit

    def test_every_actual_read_report_and_owner_alias_is_retained(self):
        root, report, owner, output, audit = self.fixture()
        with patch('labenv.native_source_prerequisite_v1.reference_audit', side_effect=audit):
            record = capture_source_prerequisite(root, report, owner, output)
            self.assertEqual(verify_source_prerequisite(root, output), record)
        self.assertIn('source-prerequisites/report/trajectories.json', record['copied_sha256'])
        self.assertIn('source-prerequisites/report/recorded-batches/batch-000/job-0/observation.json', record['copied_sha256'])
        self.assertIn('source-prerequisites/owner/preterminal-live-generations.json', record['copied_sha256'])
        self.assertFalse(any(name.endswith('archive.zip') for name in record['copied_sha256']))
        self.assertIn('.cache/archive.zip', record['original_sha256'])

    def test_omitted_raw_alias_and_rehashed_copy_cannot_replace_original(self):
        for attack in ('omit', 'copy', 'assessment', 'external'):
            root, report, owner, output, audit = self.fixture()
            with patch('labenv.native_source_prerequisite_v1.reference_audit', side_effect=audit):
                record = capture_source_prerequisite(root, report, owner, output)
                if attack == 'omit': record['original_sha256'].pop(str((report/'trajectories.json').relative_to(root)))
                elif attack == 'copy':
                    name = 'source-prerequisites/report/trajectories.json'; (output/name).write_text('[123]')
                    record['copied_sha256'][name] = sha(output/name)
                elif attack == 'assessment':
                    name = 'source-prerequisites/rederived-audit.json'; (output/name).write_text('{}')
                    record['copied_sha256'][name] = record['rederived_assessment_sha256'] = sha(output/name)
                else: (root/'source.py').write_text('# Changed original source\n')
                (output/'source-prerequisite.json').write_text(json.dumps(record))
                with self.subTest(attack=attack), self.assertRaises(ValueError): verify_source_prerequisite(root, output)

    def test_retained_directory_cannot_be_a_symlink_to_identical_external_bytes(self):
        root, report, owner, output, audit = self.fixture()
        with patch('labenv.native_source_prerequisite_v1.reference_audit', side_effect=audit):
            capture_source_prerequisite(root, report, owner, output)
            outside = root/'identical-but-unretained'; shutil.move(str(output/'source-prerequisites'), outside)
            (output/'source-prerequisites').symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError): verify_source_prerequisite(root, output)

    def test_missing_terminal_source_or_failed_fresh_assessment_never_admits(self):
        for attack in ('saved', 'fresh', 'owner'):
            root, report, owner, output, audit = self.fixture()
            if attack == 'saved': (report/'qualification.json').write_text('{"status":"passed"}')
            if attack == 'owner': owner.unlink()
            with patch('labenv.native_source_prerequisite_v1.reference_audit', side_effect=audit if attack != 'fresh' else lambda *a, **k: dict(status='failed')):
                with self.subTest(attack=attack), self.assertRaises((ValueError, FileNotFoundError)):
                    capture_source_prerequisite(root, report, owner, output)
            self.assertFalse((output/'source-prerequisite.json').exists())


if __name__ == '__main__': unittest.main()
