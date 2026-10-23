import json
from pathlib import Path
import tempfile
import unittest

from labenv.hackathon_package import health, owner_snapshot, process_identity, receipt


class PackageBoundaryTests(unittest.TestCase):
    def test_reused_pid_and_changed_argv_do_not_verify(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); proc = root / 'proc' / '123'; proc.mkdir(parents=True)
            (proc / 'stat').write_text('123 (name with spaces) S ' + '0 ' * 18 + '19 0')
            (proc / 'cmdline').write_bytes(b'python\0job.py\0')
            (proc / 'cwd').symlink_to(root, target_is_directory=True)
            job = dict(pid=123, start_ticks=19, command=['python', 'job.py'])
            self.assertTrue(process_identity(root, job, root / 'proc')['verified'])
            self.assertFalse(process_identity(root, {**job, 'start_ticks': 20}, root / 'proc')['verified'])
            self.assertFalse(process_identity(root, {**job, 'command': ['python', 'other.py']}, root / 'proc')['verified'])

    def test_terminal_receipt_does_not_prove_live_or_scientific_success(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); folder = root / 'reports' / 'owner'; folder.mkdir(parents=True)
            (folder / 'launch.json').write_text(json.dumps(dict(jobs=[dict(pid=123, start_ticks=19, command=['python', 'job.py'])])))
            (folder / 'qualification.json').write_text(json.dumps(dict(status='running', scientific_success_qualified=True, checks={'physical_ground': False, 'articulation_present': True})))
            row = receipt(root, 'reports/owner/qualification.json')
            self.assertEqual(row['declared_status'], 'running')
            self.assertEqual((row['checks_passed'], row['checks_failed']), (1, 1))
            self.assertFalse(row['live_execution_inferred'])
            own = owner_snapshot(root, folder, root / 'absent-proc')
            self.assertFalse(own['verified']); self.assertFalse(own['scientific_success_inferred'])

    def test_escape_and_remote_service_are_rejected_before_request(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / 'root'; root.mkdir()
            (root / 'escape').symlink_to(Path(tmp), target_is_directory=True)
            with self.assertRaises(ValueError): receipt(root, 'escape/private.json')
            for url in ('https://127.0.0.1/health', 'http://example.com/health', 'http://user@127.0.0.1/health', 'http://127.0.0.1/health?token=secret'):
                with self.assertRaises(ValueError): health(url)

    def test_malformed_owner_and_ambiguous_checks_remain_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); folder = root / 'reports' / 'owner'; folder.mkdir(parents=True)
            for value in ([], {'jobs': [3]}, {'jobs': {}}, {'jobs': None}):
                (folder / 'launch.json').write_text(json.dumps(value))
                row = owner_snapshot(root, folder, root / 'absent-proc')
                self.assertEqual(row['status'], 'invalid_owner_record')
                self.assertFalse(row['verified'])
            (folder / 'qualification.json').write_text(json.dumps(dict(checks=[{'passed': True}, 3, {'passed': 'true'}])))
            result = receipt(root, 'reports/owner/qualification.json')
            self.assertEqual((result['checks_passed'], result['checks_failed'], result['checks_unclassified']), (1, 0, 2))


if __name__ == '__main__': unittest.main()
