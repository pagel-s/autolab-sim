"""A native replacement must not survive an abrupt owned-parent death."""
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/'scripts/exec_parent_bound_binary.py'
BINARY=Path(sys.executable).resolve()
SHA=hashlib.sha256(BINARY.read_bytes()).hexdigest()


class ParentBoundBinaryTests(unittest.TestCase):
    def test_missing_parent_and_changed_binary_digest_refuse_execution(self):
        for mode in('no_parent','bad_digest'):
            env={**os.environ,'AUTOLAB_OWNED_COMMAND_PARENT_PID':str(os.getpid())}
            if mode=='no_parent':env.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID')
            result=subprocess.run([sys.executable,str(SCRIPT),'--sha256',SHA if mode=='no_parent'else'0'*64,'--',str(BINARY),'-c','print("SHOULD_NOT_RUN")'],env=env,capture_output=True,text=True,timeout=5)
            self.assertNotEqual(result.returncode,0);self.assertNotIn('SHOULD_NOT_RUN',result.stdout)

    def test_hash_pinned_child_executes_without_a_shell(self):
        result=subprocess.run([sys.executable,str(SCRIPT),'--sha256',SHA,'--',str(BINARY),'-c','print("native-child")'],env={**os.environ,'AUTOLAB_OWNED_COMMAND_PARENT_PID':str(os.getpid())},capture_output=True,text=True,timeout=5)
        self.assertEqual(result.returncode,0,result.stderr);self.assertEqual(result.stdout.strip(),'native-child')

    def test_parent_sigkill_terminates_the_actual_post_exec_child(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports',prefix='.native-parent-test-')as tmp:
            marker=Path(tmp)/'ready';pidfile=Path(tmp)/'child'
            child_code=f'from pathlib import Path;import os,time;Path({str(marker)!r}).write_text(str(os.getpid()));time.sleep(30)'
            parent_code=f'import os,subprocess,time;from pathlib import Path;p=subprocess.Popen({[str(BINARY),str(SCRIPT),"--sha256",SHA,"--",str(BINARY),"-c",child_code]!r},env={{**os.environ,"AUTOLAB_OWNED_COMMAND_PARENT_PID":str(os.getpid())}});Path({str(pidfile)!r}).write_text(str(p.pid));time.sleep(30)'
            parent=subprocess.Popen([str(BINARY),'-c',parent_code],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL);child=None
            try:
                deadline=time.monotonic()+5
                while not marker.exists()and time.monotonic()<deadline:time.sleep(.02)
                self.assertTrue(marker.exists(),'Native replacement did not reach its actual post-exec marker')
                child=int(pidfile.read_text());self.assertEqual(int(marker.read_text()),child)
                parent.kill();parent.wait(timeout=5)
                def exited():
                    try:return(Path('/proc')/str(child)/'stat').read_text().rsplit(')',1)[1].split()[0]in('Z','X')
                    except(FileNotFoundError,ProcessLookupError):return True
                deadline=time.monotonic()+5
                while not exited()and time.monotonic()<deadline:time.sleep(.02)
                self.assertTrue(exited(),'Post-exec child survived the owning parent SIGKILL')
            finally:
                if parent.poll()is None:parent.kill();parent.wait(timeout=5)
                if child is not None:
                    try:
                        actual=(Path('/proc')/str(child)/'cmdline').read_bytes()
                        if str(marker).encode()in actual:os.kill(child,15)
                    except(ProcessLookupError,FileNotFoundError):pass


if __name__=='__main__':unittest.main()
