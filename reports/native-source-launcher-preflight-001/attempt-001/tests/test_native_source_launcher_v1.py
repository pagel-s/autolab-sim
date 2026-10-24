"""Actual CPU subprocess ownership and launch failures; no Kit/GPU lab run."""
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest
from scripts.launch_native_source_workflow_v1 import launch


class SourceLauncherTests(unittest.TestCase):
    def fixture(self,root):
        original=Path(__file__).resolve().parents[1]
        for name in ('vendor/IsaacLab/.venv/bin','vendor/IsaacLab-Arena/.venv/bin','scripts','labenv','integrations/arena','reports'):
            (root/name).mkdir(parents=True,exist_ok=True)
        for name in ('vendor/IsaacLab/.venv/bin/python','vendor/IsaacLab-Arena/.venv/bin/python'):
            (root/name).symlink_to(sys.executable)
        for name in ('scripts/run_owned_command.py','labenv/owned_command.py','labenv/__init__.py'):
            (root/name).write_bytes((original/name).read_bytes())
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
                args['output'].mkdir(exist_ok=True);(args['output']/'test-release').touch()
                terminal=args['owner']/'command/owner.json'
                for _ in range(100):
                    if terminal.exists()and json.loads(terminal.read_bytes()).get('status')=='exited':break
                    time.sleep(.05)
                self.assertEqual(json.loads(terminal.read_bytes())['returncode'],0)

    def test_eula_and_path_boundaries_fail_before_starting_a_process(self):
        with tempfile.TemporaryDirectory()as tmp:
            args=self.fixture(Path(tmp))
            for change in ({'eula_accepted':False},{'owner':args['output']},{'owner':args['root']/'outside'},
                           {'qualifications':[args['qualifications'][0]]},{'startup_timeout_s':0.}):
                with self.subTest(change=change),self.assertRaises(ValueError):launch(**{**args,**change})
            self.assertFalse(args['owner'].exists())


if __name__=='__main__':unittest.main()
