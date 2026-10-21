import json
import hashlib
import threading
import unittest
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from labenv.native_control import NativeScientificControl
from scripts.run_native_controlled import decide


class NativeControlTests(unittest.TestCase):
    def test_camera_bytes_are_bound_to_own_world_revision_and_physics_step(self):
        control=NativeScientificControl(2);port=control.serve(0)
        try:
            raw=b'captured PNG bytes';control.ready(0,[],dict(side=dict(png=raw,step=240)))
            endpoint=f'http://127.0.0.1:{port}'
            with urlopen(endpoint+'/world/0/camera/side?revision=1') as response:
                self.assertEqual(response.read(),raw);self.assertEqual(response.headers['X-Physics-Step'],'240')
                self.assertEqual(response.headers['X-Image-SHA256'],hashlib.sha256(raw).hexdigest())
            self.assertNotIn('cameras',control.observe(0))
            for path in ('/world/1/camera/side?revision=1','/world/0/camera/side?revision=0','/world/0/camera/unknown?revision=1'):
                with self.assertRaises(HTTPError) as caught:urlopen(endpoint+path)
                caught.exception.close()
            control.submit(0,1,dict(action='weigh'))
            with self.assertRaises(ValueError):control.camera(0,'side',1)
        finally:control.close()
    def test_sensor_release_is_per_world_and_excludes_private_evidence(self):
        control=NativeScientificControl(2)
        control.ready(0,[dict(outcome='mass',step=1,mass_kg=.003,revision=0,hidden_true_mass=.008),
                         dict(outcome='support_observation',step=2,external_support_force_N=.05,external_vertical_force_N=.05)])
        obs=control.observe(0)
        self.assertEqual(obs['status'],'awaiting_action');self.assertEqual(control.observe(1)['observations'],[])
        self.assertNotIn('hidden',json.dumps(obs));self.assertNotIn('.008',json.dumps(obs))
        obs['observations'].clear();self.assertEqual(len(control.observe(0)['observations']),2)

    def test_no_stale_duplicate_cross_world_or_unsolicited_command(self):
        control=NativeScientificControl(2);control.ready(0,[])
        for world,rev in [(1,1),(0,0)]:
            with self.assertRaises(ValueError):control.submit(world,rev,dict(action='weigh'))
        control.submit(0,1,dict(action='weigh'))
        with self.assertRaises(ValueError):control.submit(0,1,dict(action='weigh'))
        self.assertIsNone(control.take(1));self.assertEqual(control.take(0)['kind'],'weigh');self.assertIsNone(control.take(0))
        control.ready(0,[])
        with self.assertRaises(ValueError):control.submit(0,1,dict(action='weigh'))
        control.submit(0,2,dict(action='accept_result'))

    def test_command_budget_accepts_unsafe_science_but_never_inserts_recovery(self):
        control=NativeScientificControl(1,max_commands=2);control.ready(0,[])
        control.submit(0,1,dict(action='elastic_test',force_N=-50000));self.assertEqual(control.take(0)['force_N'],-50000)
        control.ready(0,[])
        with self.assertRaises(ValueError):control.submit(0,2,dict(action='inspect_support'))
        control.submit(0,2,dict(action='accept_result'));self.assertEqual([c['action'] for c in control.observe(0)['commands']],['elastic_test','accept_result'])
        control.archived(0,[])
        with self.assertRaises(ValueError):control.submit(0,3,dict(action='weigh'))

    def test_reference_response_depends_on_released_sensor_not_private_mass(self):
        public=dict(id=2,commands=[dict(action='weigh'),dict(action='inspect_support')],
            observations=[dict(type='external_support_sensor',force_N=.04),dict(type='balance',step=1,revision=0,mass_kg=.003)])
        self.assertEqual(decide(public),dict(action='withdraw_support'))
        public['observations'][0]['force_N']=0
        self.assertEqual(decide(public),dict(action='elastic_test',force_N=-30))

    def test_refused_acquisition_returns_own_public_feedback_and_cannot_reuse_old_mass(self):
        control=NativeScientificControl(2)
        control.ready(0,[]);control.ready(1,[]);other=control.observe(1)
        control.submit(0,1,dict(action='weigh'));control.take(0)
        events=[dict(step=1,outcome='mass',mass_kg=.003,revision=0),
                dict(step=2,outcome='measurement_quality_failed',quality=dict(force_span_fraction=.033,max_force_span_fraction=.02))]
        control.ready(0,events);public=control.observe(0)
        self.assertEqual(public['revision'],2)
        self.assertEqual(public['observations'][-1]['type'],'measurement_refused')
        self.assertEqual(control.observe(1),other)
        self.assertEqual(decide(public),dict(action='inspect_support'))
        public['commands'].append(dict(action='inspect_support'))
        public['observations'].append(dict(type='external_support_sensor',force_N=.05))
        self.assertEqual(decide(public),dict(action='withdraw_support'))
        public['observations'][-1]['force_N']=0
        self.assertEqual(decide(public),dict(action='weigh'))

    def test_independent_http_channels_and_browser_rejection(self):
        control=NativeScientificControl(2);port=control.serve(0)
        try:
            control.ready(1,[])
            endpoint=f'http://127.0.0.1:{port}'
            with urlopen(endpoint+'/world/1') as r:obs=json.load(r)
            body=json.dumps(dict(world=1,revision=obs['revision'],command=dict(action='inspect_support'))).encode()
            with self.assertRaises(HTTPError):urlopen(Request(endpoint+'/action',data=body,headers={'Origin':'http://localhost'}))
            with urlopen(Request(endpoint+'/action',data=body)) as r:self.assertEqual(r.status,202)
            self.assertEqual(control.take(1)['kind'],'inspect');self.assertIsNone(control.take(0))
        finally:control.close()
