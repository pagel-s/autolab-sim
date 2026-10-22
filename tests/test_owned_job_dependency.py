"""Actual owned child exit/PID identity checks; no status-file liveness claims."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from labenv.owned_job_dependency import wait_for_owner


class OwnedDependencyTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory();self.root=Path(self.folder.name);(self.root/'reports').mkdir()
        self.command=[sys.executable,'-c','import sys; sys.stdin.buffer.read(1)']
        self.process=subprocess.Popen(self.command,cwd=self.root,stdin=subprocess.PIPE)
        self.ticks=int((Path('/proc')/str(self.process.pid)/'stat').read_text().rsplit(')',1)[1].split()[19])
        self.record=self.root/'reports/owner.json'
        self.data=dict(jobs=[dict(pid=self.process.pid,start_ticks=self.ticks,command=self.command)])
        self.record.write_text(json.dumps(self.data))

    def tearDown(self):
        if not self.process.stdin.closed:self.process.stdin.close()
        self.process.wait(timeout=5);self.folder.cleanup()

    def test_wait_observes_actual_exit_without_inferring_scientific_success(self):
        observations=[]
        def observed(value):
            observations.append(value)
            if value['status']=='verified_owner_waiting':
                self.assertIsNone(self.process.poll());self.process.stdin.close()
        result=wait_for_owner(self.record,root=self.root,on_observation=observed)
        self.assertEqual([o['status'] for o in observations],['verified_owner_waiting','owner_exited'])
        self.assertIsNotNone(self.process.poll());self.assertFalse(result['scientific_success_inferred'])
        self.assertEqual(result['start_ticks'],self.ticks)

    def test_reused_generation_is_rejected_before_waiting(self):
        self.data['jobs'][0]['start_ticks']+=1;self.record.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError,'different process generation'):wait_for_owner(self.record,root=self.root)
        self.assertIsNone(self.process.poll())

    def test_wrong_recorded_command_is_rejected(self):
        self.data['jobs'][0]['command']=['not-the-owned-command'];self.record.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(ValueError,'command differs'):wait_for_owner(self.record,root=self.root)
        self.assertIsNone(self.process.poll())

    def test_already_exited_owner_is_not_restarted_or_declared_successful(self):
        self.process.stdin.close()
        self.process.wait(timeout=5);result=wait_for_owner(self.record,root=self.root)
        self.assertEqual(result['status'],'owner_not_live_at_inspection');self.assertFalse(result['scientific_success_inferred'])


if __name__=='__main__':unittest.main()
