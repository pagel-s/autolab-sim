import json
from pathlib import Path
import tempfile
import unittest
from labenv.research_catalog import native_trajectory


class TrajectoryTests(unittest.TestCase):
    def test_same_step_episode_boundaries_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-session-test/session/physical';base.mkdir(parents=True)
            world=dict(id=0,base_m=[0,1,2],sample_m=[1,2,3],tcp_m=[2,3,4],command=dict(kind='await_scientific_action'),done=True,epoch=0,operations_completed=False,episode_status='budget_exhausted')
            rows=[dict(steps=100,worlds=[world],boundary=dict(kind='episode_end',world=0,epoch=0)),dict(steps=100,worlds=[dict(world,epoch=1,done=False)],boundary=dict(kind='episode_reset',world=0,epoch=1))]
            (base/'trajectory.jsonl').write_text('\n'.join(json.dumps(row) for row in rows))
            (base/'qualification.json').write_text(json.dumps(dict(control_protocol_version=2)))
            frames=native_trajectory(root,'reports/native-session-test/session/physical')['frames']
            self.assertEqual(len(frames),2);self.assertEqual([r['worlds'][0]['epoch'] for r in frames],[0,1]);self.assertTrue(frames[1]['worlds'][0]['reset_before_sample'])

    def test_reset_breaks_path_and_truncation_is_not_labelled_completion(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);base=root/'reports/native-session-test/session/physical';base.mkdir(parents=True)
            world=dict(id=0,base_m=[0,1,2],sample_m=[1,2,3],tcp_m=[2,3,4],command=dict(kind='await_scientific_action'),done=True)
            rows=[dict(steps=100,worlds=[world]),dict(steps=120,worlds=[dict(world,done=False,base_m=[3,1,2])])]
            (base/'trajectory.jsonl').write_text('\n'.join(json.dumps(r) for r in rows))
            (base/'qualification.json').write_text(json.dumps(dict(control_protocol_version=2,
                episode_resets=[dict(world=0,epoch=1,step=110)],completed_episodes=[dict(id=0,epoch=0,
                operations_completed=False,terminal_evaluation=dict(status='budget_exhausted'))])))
            data=native_trajectory(root,'reports/native-session-test/session/physical')
            first,second=[frame['worlds'][0] for frame in data['frames']]
            self.assertFalse(first['operations_completed']);self.assertEqual(first['episode_status'],'budget_exhausted')
            self.assertEqual((first['epoch'],second['epoch']),(0,1));self.assertTrue(second['reset_before_sample'])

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
