"""Synthetic observer fixtures; no physical qualification is inferred."""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from labenv.room_live_observer import CONFIG_FIELDS,state


class LiveRoomTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.bundle='live-fixture';self.folder=self.root/'reports'/self.bundle;self.folder.mkdir(parents=True)
        self.physical=self.root/'reports/fixture/session/physical';self.physical.mkdir(parents=True)
        self.config=dict(num_envs=1,robot_bodies=['base','hand'],backend_config={},specimen_dynamics={},environment_origins_m=[[0,0,0]],room={},control_session_id='test-only',source_sha256={})
        assert set(self.config)==set(CONFIG_FIELDS)
        self.config_path=self.folder/'runtime-configuration.json';self.save(self.config_path,self.config)
        self.save(self.folder/'manifest.json',dict(schema_version='native-live-room-observer-1',physical_run='reports/fixture/session/physical',num_worlds=1,runtime_configuration='runtime-configuration.json',
            files_sha256={'runtime-configuration.json':hashlib.sha256(self.config_path.read_bytes()).hexdigest()},input_sha256={}))
        self.pose=[1.,2.,.18,0.,0.,0.,1.];self.sample=[1.5,2.,.85,0.,0.,0.,1.]
        own=dict(id=0,epoch=0,command=dict(kind='tcp'),base_m=self.pose[:3],tcp_m=[1.5,2.,.96],sample_m=self.sample[:3],episode_status='running',articulation=dict(root_pose_m_xyzw=self.pose,body_poses_m_xyzw=[self.pose,self.pose],sample_pose_m_xyzw=self.sample))
        self.progress=dict(steps=80,worlds=[own]);self.save(self.physical/'progress.json',self.progress)
        self.live={**self.config,'steps':72,'worlds':[dict(id=0,epoch=0,events=[dict(outcome='mass',step=64,mass_kg=.003)])]}
        self.save(self.physical/'live.json',self.live)

    def save(self,path,data):path.write_text(json.dumps(data)+'\n')

    def read(self,verified=True):
        with patch('labenv.room_live_observer.room_runtime',return_value=dict(both_processes_verified=verified)):
            return state(self.root,self.bundle,0)

    def test_actual_pose_and_event_steps_remain_distinct_and_no_score_is_inferred(self):
        data=self.read();self.assertEqual(data['steps'],80);self.assertEqual(data['event_evidence_step'],72)
        self.assertEqual(data['pose']['body_poses_m_xyzw'],[self.pose,self.pose]);self.assertEqual(data['pose']['command'],dict(kind='tcp'))
        self.assertEqual(data['status'],'verified_owner_with_recent_pose');self.assertFalse(data['workflow_qualification_inferred'])
        self.assertIsNone(data['terminal_evaluation']);self.assertEqual(data['progress_sha256'],hashlib.sha256((self.physical/'progress.json').read_bytes()).hexdigest())

    def test_a_live_file_never_establishes_a_live_owner_and_stale_pose_is_visible(self):
        self.assertEqual(self.read(False)['status'],'no_verified_live_owner')
        old=time.time()-30;os.utime(self.physical/'progress.json',(old,old))
        result=self.read();self.assertEqual(result['status'],'verified_owner_pose_delayed');self.assertGreater(result['pose_age_s'],29)

    def test_changed_assets_configuration_and_nonfinite_pose_are_rejected(self):
        self.config_path.write_text('{}')
        with self.assertRaisesRegex(ValueError,'Changed live observer'):self.read()
        self.save(self.config_path,self.config)
        wrong=deepcopy(self.live);wrong['robot_bodies']=['different'];self.save(self.physical/'live.json',wrong)
        with self.assertRaisesRegex(ValueError,'configuration differs'):self.read()
        self.save(self.physical/'live.json',self.live)
        progress=deepcopy(self.progress);progress['worlds'][0]['articulation']['root_pose_m_xyzw'][0]=float('nan');self.save(self.physical/'progress.json',progress)
        with self.assertRaisesRegex(ValueError,'Finite native'):self.read()

    def test_bundle_and_snapshot_cannot_escape_owned_reports(self):
        for name in ('../fixture','live-fixture/extra','live-fixture?world=0'):
            with self.assertRaises(ValueError):state(self.root,name)
        outside=self.root/'outside.json';self.save(outside,self.progress);(self.physical/'progress.json').unlink();(self.physical/'progress.json').symlink_to(outside)
        with self.assertRaisesRegex(ValueError,'escaped'):self.read()

    def test_camera_png_is_bound_to_stable_metadata_and_rejects_newer_image(self):
        # A PNG signature fixture is enough to test byte/timestamp ownership;
        # this is not an image-quality or native-camera qualification.
        folder=self.physical/'world-0';folder.mkdir();image=folder/'live-frame.png';metadata=folder/'frame.json'
        raw=b'\x89PNG\r\n\x1a\n'+b'test-only';image.write_bytes(raw);self.save(metadata,dict(step=64))
        now=time.time();os.utime(image,(now-2,now-2));os.utime(metadata,(now-1,now-1))
        camera=self.read()['native_image'];self.assertEqual(camera['step'],64);self.assertEqual(camera['sha256'],hashlib.sha256(raw).hexdigest())
        os.utime(image,(now,now));self.assertIsNone(self.read()['native_image'])

    def test_terminal_record_is_separate_from_live_process_identity(self):
        final={**self.live,'completed_episodes':[dict(id=0,epoch=0,events=[],terminal_evaluation=dict(status='archived',scientifically_valid=True))]}
        self.save(self.physical/'qualification.json',final)
        data=self.read(False);self.assertEqual(data['terminal_evaluation']['scientifically_valid'],True)
        self.assertEqual(data['status'],'no_verified_live_owner');self.assertFalse(data['workflow_qualification_inferred'])

    def test_native_failure_overrides_stale_running_progress_without_inventing_terminal_score(self):
        final={**self.live,'status':'failed','error':'Observed native navigation timeout'}
        self.save(self.physical/'qualification.json',final)
        data=self.read(False)
        self.assertEqual(data['execution_status'],'failed');self.assertEqual(data['execution_error'],final['error'])
        self.assertIsNone(data['terminal_evaluation']);self.assertEqual(data['pose']['step'],80)
