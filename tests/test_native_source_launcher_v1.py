"""Actual CPU subprocess ownership and launch failures; no Kit/GPU lab run."""
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from scripts import launch_native_source_workflow_v1 as launcher
launch=launcher.launch


class SourceLauncherTests(unittest.TestCase):
    def fixture(self,root):
        original=Path(__file__).resolve().parents[1]
        for name in ('vendor/IsaacLab/.venv/bin','vendor/IsaacLab-Arena/.venv/bin','scripts','labenv','integrations/arena','reports'):
            (root/name).mkdir(parents=True,exist_ok=True)
        for name in ('vendor/IsaacLab/.venv/bin/python','vendor/IsaacLab-Arena/.venv/bin/python'):
            (root/name).symlink_to(sys.executable)
        for name in ('scripts/run_owned_command.py','labenv/owned_command.py'):
            (root/name).write_bytes((original/name).read_bytes())
        (root/'labenv/__init__.py').write_text('# Explicit isolated CPU ownership fixture.\n')
        # This explicit fixture emits source-admission metadata only, waits for
        # test release, and never imports Kit, a model, physics or a GPU library.
        (root/'integrations/arena/qualify_native_source_workflow_v1.py').write_text(
            "import argparse,json,time\nfrom pathlib import Path\n"
            "p=argparse.ArgumentParser();p.add_argument('--output');a,_=p.parse_known_args();out=Path(a.output);out.mkdir()\n"
            "(out/'admission.json').write_text(json.dumps(dict(schema_version='native-source-workflow-admission-1',control_mode='reference',num_envs=2,native_source_retrieval_workflow_qualified=False)))\n"
            "while not (out/'test-release').exists():time.sleep(.02)\n")
        inputs=[]
        for name in ('specimens.json','controls.json','isolation.json','dependency.json'):
            path=root/'reports'/name;path.write_text('{}');inputs.append(path)
        return dict(root=root,output=root/'reports/source',owner=root/'reports/owner',
                    specimens=inputs[0],qualifications=inputs[1:3],dependency=inputs[3],eula_accepted=True,startup_timeout_s=5.)

    def release(self,args):
        args['output'].mkdir(exist_ok=True);(args['output']/'test-release').touch()
        terminal=args['owner']/'command/owner.json'
        for _ in range(100):
            if terminal.exists()and json.loads(terminal.read_bytes()).get('status')=='exited':break
            time.sleep(.05)
        if terminal.exists():self.assertEqual(json.loads(terminal.read_bytes())['returncode'],0)
        for process in list(launcher._DETACHED_OWNERS):process.wait(timeout=5.)
        launcher.reap_finished_launches()

    def test_real_owned_cpu_generation_capture_and_clean_fixture_release(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);args=self.fixture(root)
            try:
                result=launch(**args)
                self.assertEqual(result['status'],'source_admitted')
                self.assertTrue(result['source_admission_observed']);self.assertFalse(result['physics_qualified'])
                record=json.loads((args['owner']/'launch.json').read_bytes())
                proof=json.loads((args['owner']/'preterminal-live-generations.json').read_bytes())
                self.assertEqual(record['jobs'][0]['pid'],proof['supervisor']['pid'])
                self.assertEqual(proof['child_owner_record']['owned_pid'],proof['child']['pid'])
                self.assertIn(' '+str(proof['supervisor']['pid'])+' ',proof['child']['stat_before'])
                self.assertEqual(proof['child']['cwd'],str(root))
                self.assertEqual(proof['child']['command'][-1],str(args['dependency']))
                with self.assertRaises(ValueError):launch(**args)
            finally:
                self.release(args)

    def test_eula_and_path_boundaries_fail_before_starting_a_process(self):
        with tempfile.TemporaryDirectory()as tmp:
            args=self.fixture(Path(tmp))
            for change in ({'eula_accepted':False},{'owner':args['output']},{'owner':args['root']/'outside'},
                           {'qualifications':[args['qualifications'][0]]},{'startup_timeout_s':0.}):
                with self.subTest(change=change),self.assertRaises(ValueError):launch(**{**args,**change})
            self.assertFalse(args['owner'].exists())

    def test_contradictory_child_receipts_do_not_earn_admission_observation(self):
        real_loads=json.loads
        for key in ('status','coordinator_pid','command'):
            with self.subTest(key=key),tempfile.TemporaryDirectory()as tmp:
                args=self.fixture(Path(tmp))
                def corrupted(raw,*pos,**kwargs):
                    value=real_loads(raw,*pos,**kwargs)
                    if isinstance(value,dict)and value.get('owned_pid'):
                        value[key]={'status':'exited','coordinator_pid':1,'command':['wrong-worker']}[key]
                    return value
                try:
                    with patch.object(launcher.json,'loads',side_effect=corrupted),self.assertRaises(RuntimeError):
                        launch(**args)
                    self.assertFalse((args['owner']/'preterminal-live-generations.json').exists())
                    self.assertFalse(real_loads((args['owner']/'launcher.json').read_bytes())['source_admission_observed'])
                finally:self.release(args)

    def test_changed_supervisor_generation_cannot_replace_the_first_captured_identity(self):
        with tempfile.TemporaryDirectory()as tmp:
            args=self.fixture(Path(tmp));original=launcher.observe;first_pid=None
            def changed(pid,*pos,**kwargs):
                nonlocal first_pid
                row=original(pid,*pos,**kwargs)
                if first_pid is None:first_pid=pid
                elif pid==first_pid:row['start_ticks']+=1
                return row
            try:
                with patch.object(launcher,'observe',side_effect=changed),self.assertRaises(RuntimeError):launch(**args)
                self.assertFalse((args['owner']/'preterminal-live-generations.json').exists())
            finally:self.release(args)


if __name__=='__main__':unittest.main()
