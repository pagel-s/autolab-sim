"""A human observer must preserve missing poses and failed scientific boundaries."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv import native_manager_observer as observer


class NativeManagerObserverTests(unittest.TestCase):
    def test_running_events_never_generate_robot_poses_or_scientific_success(self):
        report=dict(status='initialized',steps=240,worlds=[dict(id=0,epoch=1,events=[])],completed_episodes=[])
        def read(_root,_run,name,optional=False):
            if name=='live.json':return dict(data=report,mtime_s=0,path='reports/native-furnished-workflow-004/live.json',sha256='a'*64)
            return None
        with tempfile.TemporaryDirectory()as temporary,patch.object(observer,'read',read),patch.object(observer,'binding',return_value=dict(frozen_inputs_match=True,num_envs=1)),patch.object(observer,'runtime',return_value=dict(native_worker_identity_verified=True)),patch.object(observer,'folder_for',return_value=Path(temporary)):
            result=observer.view(Path(temporary),'native-furnished-workflow-004',0)
        self.assertIs(result['pose_replay_available'],False)
        self.assertIs(result['camera_captured'],False)
        self.assertIsNone(result['assessment'])
        self.assertIsNone(result['worlds'][0]['private_terminal_evaluation'])
        self.assertEqual(result['readings'],[])

    def test_uncompleted_solver_results_remain_distinct_from_completed_assays(self):
        job='world-0-epoch-1-job-1';parameters=dict(specimen_id='specimen')
        report=dict(status='failed',steps=960,error='numerical_quality',instrument_batches=[dict(job_ids=[job])],
            worlds=[dict(id=0,epoch=1,events=[dict(outcome='assay_submitted',world=0,epoch=1,step=480,job_id=job,parameters=parameters),
                dict(outcome='spatial_result_refused',world=0,epoch=1,step=960,job_id=job)])])
        def read(_root,_run,name,optional=False):
            if name=='execution.json':return dict(data=report,mtime_s=0,path='reports/native-furnished-workflow-004/execution.json',sha256='a'*64)
            if name=='spatial-batches/batch-000/batch.json':return dict(data=dict(inputs=[parameters],results=[dict(specimen_id='specimen')]),path='reports/native-furnished-workflow-004/spatial-batches/batch-000/batch.json',sha256='b'*64)
            return None
        with tempfile.TemporaryDirectory()as temporary,patch.object(observer,'read',read),patch.object(observer,'binding',return_value=dict(frozen_inputs_match=True,num_envs=1)),patch.object(observer,'runtime',return_value={}),patch.object(observer,'folder_for',return_value=Path(temporary)):
            value=observer.view(Path(temporary),'native-furnished-workflow-004',0)
        self.assertEqual(value['jobs'][0]['status'],'numerical_result_refused')
        self.assertIsNone(value['worlds'][0]['private_terminal_evaluation'])

    def test_unknown_case_is_rejected_before_reading_a_path(self):
        for name in ('../../etc/passwd','native-furnished-workflow-004/../other','unknown'):
            with self.assertRaises(ValueError):observer.folder_for(Path('/tmp'),name)


if __name__=='__main__':unittest.main()
