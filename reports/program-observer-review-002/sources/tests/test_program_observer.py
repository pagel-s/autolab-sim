"""Human evidence must not turn a request, stale value or sibling world into success."""
from copy import deepcopy
from http.server import ThreadingHTTPServer
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request,urlopen

from labenv import program_observer as observer
from labenv.program_observer_http import handler_for

ROOT=Path(__file__).resolve().parents[1]
RECORDED='native-room-probe-transfer-003'


class ProgramObserverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.recorded=observer.state(ROOT,RECORDED)

    def test_completed_invalid_science_keeps_actual_refusal_and_separate_outcomes(self):
        view=self.recorded
        self.assertEqual(view['controller'],'recorded_fixed_sequence')
        self.assertTrue(view['assessment']['bound_to_inputs'])
        self.assertEqual((view['assessment']['valid'],view['assessment']['invalid']),(2,2))
        terminal=view['worlds'][0]['terminal_evaluation']
        self.assertTrue(terminal['operational_success']);self.assertFalse(terminal['scientifically_valid'])
        result=view['journal']['nodes'][1]['next_observation']['observations']
        self.assertEqual([r for r in result if r['type']=='command_result'][-1]['status'],'refused')
        self.assertIsNone(view['latest_decision'])
        self.assertNotIn('trajectory_index',view['pose']['sample'])
        self.assertEqual(view['pose']['source_kind'],'progress_snapshot')

    def test_pending_admission_cannot_manufacture_a_pose_observation_or_result(self):
        folder,record,_=observer.run_record(ROOT,'native-room-reference-program-002')
        # An admission-only view remains testable even after the actual queued run advances.
        original=observer.snapshot
        def admission(path,**kw):
            if Path(path).is_relative_to(folder/'execution'):return None
            return original(path,**kw)
        with patch.object(observer,'snapshot',side_effect=admission):
            view=observer.state(ROOT,folder.name)
        self.assertTrue(view['configured_scene_only']);self.assertIsNone(view['pose'])
        self.assertIsNone(view['robot_configuration']);self.assertIsNone(view['observations'])
        self.assertIsNone(view['assessment']);self.assertEqual(view['jobs'],[])

    def test_configured_room_preserves_cabinets_and_omits_unobserved_robot(self):
        value=observer.scene(ROOT,RECORDED,0);objects=value['geometry']['objects']
        self.assertEqual(value['network']['room']['size_m'],[12.,10.])
        self.assertFalse(value['physical_state_inferred'])
        self.assertTrue(any('/Cabinet' in obj['path']for obj in objects))
        self.assertFalse(any(obj['path'].startswith(('/World/Mobile/','/World/Arm/','/World/PickSample'))for obj in objects))
        self.assertEqual(observer.sha256_file(ROOT/value['template']),value['template_sha256'])

    def test_replay_is_actual_owned_pose_sequence_without_interpolation(self):
        value=observer.trajectory(ROOT,RECORDED,'execution',0)
        self.assertEqual(len(value['frames']),550)
        self.assertEqual(value['frames'][-1]['step'],self.recorded['pose']['sample']['step'])
        self.assertEqual(value['frames'][-1]['body_poses_m_xyzw'],self.recorded['pose']['sample']['body_poses_m_xyzw'])
        self.assertEqual(observer.sha256_file(ROOT/value['source']),value['source_sha256'])
        for a,b in zip(value['frames'],value['frames'][1:]):self.assertLessEqual(a['step'],b['step'])

    def test_replay_refuses_unbound_or_missing_assessment(self):
        for assessment in(None,dict(bound_to_inputs=False)):
            bad=deepcopy(self.recorded);bad['assessment']=assessment
            with patch.object(observer,'state',return_value=bad):
                with self.assertRaisesRegex(ValueError,'independently bound'):observer.trajectory(ROOT,RECORDED,'execution',0)

    def test_instrument_cannot_substitute_another_worlds_job(self):
        with self.assertRaisesRegex(ValueError,'own-world'):observer.instrument(ROOT,RECORDED,'execution',1,'world-0-epoch-0-job-1')
        job=observer.instrument(ROOT,RECORDED,'execution',0,'world-0-epoch-0-job-1')
        self.assertEqual(len(job['frames']),6);self.assertGreater(len(job['triangles']),10000)
        for frame in job['frames']:
            source=json.loads((ROOT/frame['state_source']).read_text())
            self.assertEqual(source['mesh_points_m'],frame['points_m']);self.assertEqual(source['step'],frame['step'])
            self.assertEqual(source['image_sha256'],frame['image_sha256'])
            self.assertEqual(observer.sha256_file(ROOT/frame['image']),frame['image_sha256'])

    def test_unknown_world_phase_or_path_cannot_read_arbitrary_inputs(self):
        for name in('../.env','native-room-probe-transfer-999','program-rehearsal-campaign-../other'):
            with self.assertRaises(ValueError):observer.run_record(ROOT,name)
        for world in(-1,True,4):
            with self.assertRaises(ValueError):observer.state(ROOT,RECORDED,world=world)
        with self.assertRaises(ValueError):observer.state(ROOT,RECORDED,'../execution')
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);base=root/'owned';base.mkdir();(root/'outside').write_text('fixture');(base/'link').symlink_to(root/'outside')
            with self.assertRaises(ValueError):observer.owned(base/'link',base)

    def test_changed_frozen_bytes_are_not_rebound_to_saved_manifest(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);p=root/'source';p.write_text('original');manifest={'source':hashlib.sha256(p.read_bytes()).hexdigest()}
            self.assertTrue(observer.bound_inputs(root,manifest));p.write_text('changed');self.assertFalse(observer.bound_inputs(root,manifest))

    def test_missing_or_wrong_process_generation_is_not_liveness(self):
        self.assertFalse(observer.process(None)['verified'])
        self.assertFalse(observer.process(1)['verified'])
        self.assertFalse(observer.process(99999999,123)['verified'])

    def test_javascript_evidence_invariants(self):
        node=Path('/home/sebastian/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/bin/node')
        result=subprocess.run([str(node),'--test','tests/program-evidence.test.mjs'],cwd=ROOT,capture_output=True,text=True,timeout=20)
        self.assertEqual(result.returncode,0,result.stdout+result.stderr)


class ProgramObserverHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),handler_for(ROOT));cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start();cls.url='http://127.0.0.1:'+str(cls.server.server_port)
    @classmethod
    def tearDownClass(cls):cls.server.shutdown();cls.thread.join();cls.server.server_close()
    def request(self,path,**kw):
        try:
            with urlopen(Request(self.url+path,**kw),timeout=10)as r:return r.status,r.read()
        except HTTPError as r:return r.code,r.read()

    def test_mutating_routes_are_unavailable_and_foreign_host_is_refused(self):
        for method in('POST','PUT','DELETE'):
            self.assertEqual(self.request('/api/step',method=method,data=b'{}')[0],405)
        self.assertEqual(self.request('/health',headers={'Host':'external.example'})[0],403)
        status,raw=self.request('/health');self.assertEqual(status,200);self.assertFalse(json.loads(raw)['gpu_physics_started'])

    def test_evidence_is_exact_bytes_and_changed_hash_or_escape_is_refused(self):
        path='reports/'+RECORDED+'/execution/plan.json';raw=(ROOT/path).read_bytes();sha=hashlib.sha256(raw).hexdigest()
        status,response=self.request('/evidence?'+urlencode(dict(path=path,sha256=sha)))
        self.assertEqual(status,200);self.assertEqual(response,raw)
        self.assertEqual(self.request('/evidence?'+urlencode(dict(path=path,sha256='0'*64)))[0],409)
        self.assertEqual(self.request('/evidence?'+urlencode(dict(path='reports/../../README.md')))[0],400)

    def test_wrong_own_world_query_is_rejected(self):
        q=urlencode(dict(run=RECORDED,phase='execution',world=1,job='world-0-epoch-0-job-1'))
        self.assertEqual(self.request('/api/instrument?'+q)[0],400)


if __name__=='__main__':unittest.main()
