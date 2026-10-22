import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from labenv.gpu_lease import GpuLease


class GpuLeaseTests(unittest.TestCase):
    def test_live_child_retains_kernel_lock_after_parent_descriptor_closes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'gpu.lock';lease=GpuLease(path).acquire()
            code='from labenv.gpu_lease import GpuLease;import sys;g=GpuLease.from_environment(sys.argv[1]).acquire();print("ready",flush=True);sys.stdin.readline()'
            child=subprocess.Popen([sys.executable,'-c',code,str(path)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True,**lease.child_options(watch_parent=False))
            try:
                self.assertEqual(child.stdout.readline().strip(),'ready')
                lease.close()
                with self.assertRaises(BlockingIOError):GpuLease(path).acquire(blocking=False)
                child.communicate('\n',timeout=5)
                with GpuLease(path):pass
            finally:
                lease.close()
                if child.poll() is None:child.kill();child.wait(timeout=5)

    def test_inherited_wrong_file_is_rejected_and_distinct_owners_exclude(self):
        with tempfile.TemporaryDirectory() as tmp:
            one=Path(tmp)/'one';two=Path(tmp)/'two'
            with GpuLease(one) as a,GpuLease(two) as b:
                with self.assertRaises(ValueError):GpuLease(one,inherited_fd=b.fd).acquire()
                with self.assertRaises(BlockingIOError):GpuLease(one).acquire(blocking=False)

    def test_legacy_flock_cli_is_adopted_without_deadlock(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'lock'
            code='from labenv.gpu_lease import GpuLease;import sys;g=GpuLease.from_environment(sys.argv[1],legacy_flock=True).acquire();print(g.metadata()["inherited"])'
            child=subprocess.Popen(['flock','-x',str(path),sys.executable,'-c',code,str(path)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,start_new_session=True)
            try:
                out,error=child.communicate(timeout=5)
                self.assertEqual(child.returncode,0,error);self.assertEqual(out.strip(),'True')
            finally:
                if child.poll() is None:os.killpg(child.pid,15);child.wait(timeout=5)

    def test_parent_death_interrupts_owned_child_and_preserves_its_finally(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker=Path(tmp)/'marker';ready=Path(tmp)/'ready';lock=Path(tmp)/'lock'
            worker='''from labenv.gpu_lease import GpuLease,watch_owning_parent
import pathlib,sys,time
g=GpuLease.from_environment(sys.argv[1]).acquire()
try:
 watch_owning_parent();pathlib.Path(sys.argv[2]).write_text("ready")
 while True:time.sleep(.05)
except KeyboardInterrupt:pass
finally:
 with pathlib.Path(sys.argv[3]).open("w") as marker:
  marker.flush()
  time.sleep(.08)  # File existence alone must not count as completed cleanup.
  marker.write("preserved")
'''
            owner='''from labenv.gpu_lease import GpuLease
import pathlib,subprocess,sys,time
g=GpuLease(sys.argv[1]).acquire()
p=subprocess.Popen([sys.executable,"-c",sys.argv[4],*sys.argv[1:4]],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True,**g.child_options())
for _ in range(100):
 if pathlib.Path(sys.argv[2]).exists():break
 time.sleep(.02)
else:p.kill();raise RuntimeError("Worker not ready")
'''
            result=subprocess.run([sys.executable,'-c',owner,str(lock),str(ready),str(marker),worker],timeout=10,capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            import time
            observed=None;released=False
            for _ in range(100):
                if marker.is_file():observed=marker.read_text()
                if observed=='preserved':
                    try:probe=GpuLease(lock).acquire(blocking=False)
                    except BlockingIOError:pass
                    else:probe.close();released=True;break
                time.sleep(.02)
            self.assertEqual(observed,'preserved')
            self.assertTrue(released,'Owned child did not release its actual kernel lease after finally')
