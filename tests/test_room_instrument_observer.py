"""Retained native meshes/cameras, including rejected or incomplete captures."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv.room_instrument_observer import catalog,build_inspection,project_capture
from labenv.room_worlds import load_bundle

ROOT=Path(__file__).resolve().parents[1]


class InstrumentObserverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.physical=ROOT/'reports/native-room-episodes-001/session/physical'
        cls.report=json.loads((cls.physical/'qualification.json').read_text())
        cls.evidence=next(w for w in cls.report['completed_episodes']if w['id']==1 and w['epoch']==0)
        cls.network=load_bundle(cls.physical.parent/'frozen-worlds/worlds.json')['networks'][1]
        cls.entry=catalog(cls.report,cls.evidence,1,0)[-1]
        cls.inspection=build_inspection(ROOT,cls.physical,cls.entry,cls.network)
        cls.capture=cls.entry['captures'][0];cls.state=json.loads((cls.physical/cls.capture['state_path']).read_text())
        cls.trace=json.loads((ROOT/cls.inspection['trace'].lstrip('/')).read_text())

    def project(self,state=None,capture=None):
        cfg=self.network['spatial_instrument'];station=next(s for s in self.network['stations']if s['id']==cfg['station'])
        return project_capture(state or self.state,capture or self.capture,self.trace['frames'][self.capture['frame']],
            world=1,job_id=self.entry['job_id'],station=station,config=cfg,crosshead_xy=self.inspection['crosshead_reference_xy_m'])

    def test_retained_native_capture_is_returned_without_interpolation_or_robot_pose_invention(self):
        data=self.inspection;self.assertEqual(len(data['snapshots']),6)
        self.assertEqual([s['frame']for s in data['snapshots']],[0,21,27,32,48,60])
        self.assertFalse(data['interpolation']);self.assertFalse(data['robot_poses_included']);self.assertFalse(data['scientific_success_inferred'])
        self.assertEqual(self.project()['points_m'],self.state['mesh_points_m'])
        self.assertEqual(data['trace_sha256'],self.entry['started']['trace_sha256'])

    def test_refused_acquisition_keeps_its_captures_without_becoming_scientific_success(self):
        evidence=deepcopy(self.evidence);job=self.entry['job_id'];evidence['events']=[e for e in evidence['events']if not(e.get('job_id')==job and e.get('outcome')=='assay')]
        evidence['events'].append(dict(outcome='spatial_result_refused',job_id=job,reason='fixture_quality_refusal'))
        entry=catalog(self.report,evidence,1,0)[-1]
        self.assertTrue(entry['ready']);self.assertEqual(entry['operation_status'],'refused');self.assertFalse(entry['scientific_success_inferred'])

    def test_incomplete_native_capture_set_is_not_advertised_as_ready(self):
        evidence=deepcopy(self.evidence);evidence['spatial_camera_records']=evidence['spatial_camera_records'][:-1]
        entry=catalog(self.report,evidence,1,0)[-1];self.assertFalse(entry['ready'])
        with self.assertRaisesRegex(ValueError,'six-frame'):build_inspection(ROOT,self.physical,entry,self.network)

    def test_wrong_world_and_stale_epoch_are_rejected(self):
        with self.assertRaisesRegex(ValueError,'Cross-world'):catalog(self.report,self.evidence,2,0)
        with self.assertRaisesRegex(ValueError,'stale-epoch'):catalog(self.report,self.evidence,1,1)

    def test_changed_native_mesh_cannot_be_replaced_with_a_plausible_animation(self):
        state=deepcopy(self.state);state['mesh_points_m'][0][0]+=.001
        with self.assertRaisesRegex(ValueError,'applied mesh'):self.project(state)

    def test_cross_attempt_timestamp_and_camera_identity_are_rejected(self):
        for field,value in [('world',2),('job_id','another-job'),('step',self.state['step']+8),('provider_time_s',99.),('image_sha256','0'*64)]:
            state=deepcopy(self.state);state[field]=value
            with self.assertRaisesRegex(ValueError,'identity or timestamp'):self.project(state)

    def test_crosshead_uses_authored_body_origin_and_not_the_offset_sample_port(self):
        cfg=self.network['spatial_instrument'];station=next(s for s in self.network['stations']if s['id']==cfg['station'])
        self.assertNotEqual(self.inspection['crosshead_reference_xy_m'],station['sample_position_m'][:2])
        self.assertEqual(self.project()['crosshead_pose_m'],self.state['crosshead_pose_m'])

    def test_camera_reference_cannot_escape_its_owned_physical_run(self):
        entry=deepcopy(self.entry);entry['captures'][0]['path']='../../../outside.png'
        with self.assertRaisesRegex(ValueError,'escaped'):build_inspection(ROOT,self.physical,entry,self.network)


if __name__=='__main__':unittest.main()
