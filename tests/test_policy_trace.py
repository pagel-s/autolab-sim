"""Interrupted policy selection remains inspectable without becoming delivery."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from labenv.policy_trace import PolicyTrace


class PolicyTraceTests(unittest.TestCase):
    def test_selected_command_survives_interruption_before_delivery(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'policy.json'
            code='''
import sys,time
from labenv.policy_trace import PolicyTrace
t=PolicyTrace(sys.argv[1]);t.reset(None)
t.select([dict(world=1,epoch=0,action=3,command=dict(action='weigh'))])
print('selection persisted; no delivery',flush=True)
time.sleep(30)
'''
            child=subprocess.Popen([sys.executable,'-c',code,str(path)],cwd=root,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
            try:
                self.assertEqual(child.stdout.readline().strip(),'selection persisted; no delivery')
                child.terminate();child.communicate(timeout=5)
                report=json.loads(path.read_text())
                self.assertEqual(report['reset_events'],[None]);self.assertEqual(report['decisions'][0][0]['command'],dict(action='weigh'))
                self.assertFalse(report['selections_establish_delivery']);self.assertNotIn('terminal_evaluation',report)
                self.assertFalse(path.with_name('policy.json.tmp').exists())
            finally:
                if child.poll()is None:child.kill();child.communicate(timeout=5)

    def test_caller_mutation_cannot_rewrite_previously_selected_commands(self):
        with tempfile.TemporaryDirectory()as tmp:
            path=Path(tmp)/'policy.json';trace=PolicyTrace(path);rows=[dict(world=0,command=dict(action='weigh'))]
            trace.select(rows);rows[0]['command']['action']='accept_result';trace.reset([1])
            self.assertEqual(json.loads(path.read_text())['decisions'][0][0]['command']['action'],'weigh')
            with self.assertRaises(FileExistsError):PolicyTrace(path)


if __name__=='__main__':unittest.main()
