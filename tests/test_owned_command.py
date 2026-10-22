"""Actual owned subprocess fatal signals; never GPU or scientific qualification."""
import json
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import time
import unittest

from labenv.owned_command import run_owned


class OwnedCommandTests(unittest.TestCase):
    def test_cli_retains_failure_before_child_creates_a_report(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory()as tmp:
            output=Path(tmp)/'startup'
            result=subprocess.run([sys.executable,str(root/'scripts/run_owned_command.py'),
                '--output',str(output),'--',sys.executable,'-c',
                'raise TypeError("startup fixture failed before reporting")'],capture_output=True,text=True)
            self.assertEqual(result.returncode,1)
            owner=json.loads((output/'owner.json').read_text())
            self.assertEqual(owner['returncode'],1);self.assertTrue(owner['stopped'])
            self.assertIn('startup fixture failed before reporting',(output/'stdout-stderr.log').read_text())
            self.assertFalse((output/'qualification.json').exists())

    def test_cli_interrupt_forwards_to_and_reaps_only_its_child(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory()as tmp:
            output=Path(tmp)/'interrupt'
            process=subprocess.Popen([sys.executable,str(root/'scripts/run_owned_command.py'),
                '--output',str(output),'--',sys.executable,'-c','import time;time.sleep(30)'],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                deadline=time.monotonic()+10;owner=None
                while time.monotonic()<deadline:
                    try:owner=json.loads((output/'owner.json').read_text())
                    except (FileNotFoundError,json.JSONDecodeError):pass
                    if owner and owner.get('owned_pid'):break
                    time.sleep(.02)
                self.assertIsNotNone(owner);self.assertIsNotNone(owner.get('owned_pid'))
                process.send_signal(signal.SIGTERM);process.communicate(timeout=15)
                owner=json.loads((output/'owner.json').read_text())
                self.assertEqual(owner['interruption_signal'],signal.SIGTERM)
                self.assertEqual(owner['returncode'],-signal.SIGTERM);self.assertTrue(owner['stopped'])
            finally:
                if process.poll()is None:process.terminate();process.communicate(timeout=15)

    def test_fatal_signal_is_reaped_and_its_trace_persisted(self):
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'crash'
            code='import resource,os,signal,ctypes; resource.setrlimit(resource.RLIMIT_CORE,(0,0)); ctypes.CDLL(None).prctl(4,0,0,0,0); os.kill(os.getpid(),signal.SIGSEGV)'
            result=run_owned([sys.executable,'-X','faulthandler','-c',code],path,cwd=tmp)
            self.assertEqual(result['returncode'],-signal.SIGSEGV);self.assertEqual(result['termination_signal'],signal.SIGSEGV)
            self.assertTrue(result['stopped']);self.assertIn('Segmentation fault',(path/'stdout-stderr.log').read_text())
            self.assertEqual(json.loads((path/'owner.json').read_text())['returncode'],-signal.SIGSEGV)

    def test_normal_exit_is_process_evidence_without_a_qualification_claim(self):
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'normal';r=run_owned([sys.executable,'-c','print("fixture complete")'],path,cwd=tmp)
            self.assertEqual(r['returncode'],0);self.assertEqual(r['status'],'exited');self.assertNotIn('qualified',r)
            self.assertEqual((path/'stdout-stderr.log').read_text().strip(),'fixture complete')
            with self.assertRaises(FileExistsError):run_owned([sys.executable,'-c','pass'],path,cwd=tmp)

    def test_exit_code_does_not_become_a_fake_success_record(self):
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'failure';r=run_owned([sys.executable,'-c','raise SystemExit(7)'],path,cwd=tmp)
            self.assertEqual(r['returncode'],7);self.assertIsNone(r['termination_signal']);self.assertTrue(r['stopped'])
            self.assertFalse((path/'qualification.json').exists())


if __name__=='__main__':unittest.main()
