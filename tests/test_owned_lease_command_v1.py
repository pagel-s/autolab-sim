from pathlib import Path
import sys
import tempfile
import unittest

from labenv.gpu_lease import GpuLease
from labenv.owned_lease_command_v1 import run_owned


class OwnedInheritedLeaseTests(unittest.TestCase):
    def test_fresh_child_inherits_exact_lock_and_parent_retains_it(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            lock = path / 'isolated-test.lock'
            code = ('import sys;from labenv.owned_command import watch_parent;watch_parent();'
                'from labenv.gpu_lease import GpuLease;'
                'lease=GpuLease.from_environment(sys.argv[1]);lease.acquire();'
                'assert lease.inherited_fd is not None;lease.close()')
            with GpuLease(lock) as lease:
                result = run_owned([sys.executable, '-c', code, str(lock)], path / 'child', cwd=root, lease=lease)
                self.assertEqual(result['returncode'], 0)
                self.assertTrue(result['stopped'])
                self.assertIsNone(result['termination_signal'])
                self.assertEqual(result['gpu_lease'], lease.metadata())
                with self.assertRaises(BlockingIOError):
                    GpuLease(lock).acquire(blocking=False)
            other = GpuLease(lock).acquire(blocking=False)
            other.close()

    def test_nonzero_child_failure_remains_a_nonzero_owned_receipt(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            with GpuLease(path / 'isolated-test.lock') as lease:
                result = run_owned([sys.executable, '-c', 'raise RuntimeError("deliberate isolated test failure")'],
                    path / 'child', cwd=root, lease=lease)
            self.assertEqual(result['returncode'], 1)
            self.assertTrue(result['stopped'])
            self.assertIn('deliberate isolated test failure', (path / 'child/stdout-stderr.log').read_text())


if __name__ == '__main__':
    unittest.main()
