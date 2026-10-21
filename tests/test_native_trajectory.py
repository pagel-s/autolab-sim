import json
from pathlib import Path
import tempfile
import unittest
from labenv.research_catalog import native_trajectory


class TrajectoryTests(unittest.TestCase):
    def test_bounded_native_paths_cannot_read_other_files_or_follow_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);(root/'reports/native-labs-test').mkdir(parents=True)
            for run in ('../outside','reports/unrelated','/tmp'):
                with self.assertRaises(ValueError):native_trajectory(root,run)
            (root/'reports/native-labs-test/trajectory.jsonl').symlink_to(root/'outside')
            with self.assertRaises(ValueError):native_trajectory(root,'reports/native-labs-test')

    def test_partial_and_nonfinite_samples_do_not_invent_motion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-labs-test';base.mkdir(parents=True)
            world=dict(id=0,base_m=[0,1,2],sample_m=[1,2,3],tcp_m=[2,3,4],command=dict(kind='navigate'),done=False)
            a=dict(steps=120,worlds=[world]);b=dict(steps=240,worlds=[dict(world,base_m=[float('nan'),0,0])])
            raw=json.dumps(a)+'\n'+json.dumps(b)+'\n{"partial"'
            (base/'trajectory.jsonl').write_text(raw)
            data=native_trajectory(root,'reports/native-labs-test')
            self.assertEqual(data['frames'],[a]);self.assertEqual(data['dropped_records'],2)
            self.assertEqual(data['stations'],[])
