import json
import unittest
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from labenv.native_session_control import NativeSessionControl


class SessionControlTests(unittest.TestCase):
    def test_refused_acceptance_consumes_budget_without_forcing_recovery_or_affecting_another_world(self):
        control=NativeSessionControl(2,max_commands=2)
        control.ready(0,[]);control.ready(1,[]);other=control.observe(1)
        first=control.submit(0,1,dict(action='accept_result'))
        self.assertEqual(first['attempt_id'],'world-0-epoch-0-command-1')
        self.assertEqual(control.take(0)['kind'],'accept')
        events=[dict(step=1,outcome='operation_finished',attempt_id=first['attempt_id'],status='refused',reason='current_mass_and_assay_required')]
        self.assertTrue(control.ready(0,events))
        obs=control.observe(0)
        self.assertEqual(next(o for o in obs['observations'] if o['type']=='command_result')['status'],'refused')
        self.assertEqual(control.observe(1),other)
        # The final slot can still be any operation, including an unsafe load.
        control.submit(0,2,dict(action='elastic_test',force_N=-50000));control.take(0)
        self.assertFalse(control.ready(0,events))
        self.assertEqual(control.observe(0)['status'],'executing')
        result=control.finish(0,events,stage='balance',operational_success=False,
            scientifically_valid=None,status='budget_exhausted',reason='command_budget')
        self.assertTrue(result['truncated']);self.assertEqual(result['reward'],0)
        self.assertEqual(control.observe(1),other)

    def test_reset_requires_terminal_revision_and_preserves_other_world_and_closed_reward(self):
        control=NativeSessionControl(2,max_episodes=2)
        control.ready(0,[]);control.ready(1,[]);other=control.observe(1)
        with self.assertRaises(ValueError):control.request_reset(0,1)
        control.submit(0,1,dict(action='accept_result'));control.take(0)
        with self.assertRaises(ValueError):control.evaluation(0,0)
        closed=control.finish(0,[],stage='balance',operational_success=True,scientifically_valid=False)
        self.assertTrue(closed['terminated']);self.assertEqual(closed['reward'],0)
        terminal=control.observe(0)
        self.assertEqual(set(terminal),{'id','revision','status','observations','commands'})
        with self.assertRaises(ValueError):control.request_reset(0,terminal['revision']-1)
        control.request_reset(0,terminal['revision'])
        self.assertEqual(control.take_reset(0),1)
        self.assertEqual(control.observe(0)['commands'],[])
        self.assertEqual(control.observe(1),other)
        self.assertEqual(control.evaluation(0,0),closed)
        control.ready(0,[])
        with self.assertRaises(ValueError):control.submit(0,terminal['revision'],dict(action='weigh'))
        control.finish(0,[],stage='balance',operational_success=True,scientifically_valid=True)
        with self.assertRaises(ValueError):control.request_reset(0,control.observe(0)['revision'])

    def test_terminal_reward_is_not_a_public_sensor_and_refuses_bad_metadata(self):
        control=NativeSessionControl(1)
        control.ready(0,[])
        with self.assertRaises(ValueError):control.finish(0,[],stage='balance',operational_success=True,scientifically_valid=True,monitored_contact_N=-1)
        result=control.finish(0,[],stage='balance',operational_success=True,scientifically_valid=True)
        self.assertEqual(result['reward'],1.)
        self.assertNotIn('scientifically_valid',json.dumps(control.observe(0)))
        self.assertNotIn('reward',control.observe(0))
        self.assertTrue(control.all_finished())
        control.acknowledge(0,control.observe(0)['revision'])
        self.assertTrue(control.terminals_acknowledged())

    def test_operational_freshness_does_not_claim_a_reading_is_unbiased(self):
        control=NativeSessionControl(1)
        events=[dict(step=1,action='weigh'),dict(step=2,outcome='mass',mass_kg=.003,revision=0)]
        control.ready(0,events)
        state=control.observe(0)['observations'][-1]
        self.assertTrue(state['mass_current']);self.assertFalse(state['assay_current'])
        self.assertNotIn('scientifically_valid',state)
        control.submit(0,1,dict(action='weigh'));control.take(0)
        events += [dict(step=3,action='weigh'),dict(step=4,outcome='measurement_quality_failed',quality={})]
        control.ready(0,events)
        self.assertFalse(control.observe(0)['observations'][-1]['mass_current'])

    def test_http_episode_interfaces_never_allow_reset_during_execution(self):
        control=NativeSessionControl(1,max_episodes=2);port=control.serve(0)
        try:
            endpoint=f'http://127.0.0.1:{port}'
            control.ready(0,[])
            with self.assertRaises(HTTPError):urlopen(Request(endpoint+'/reset',data=b'{"world":0,"revision":1}',headers={'Content-Type':'application/json'}))
            with self.assertRaises(HTTPError):urlopen(endpoint+'/world/0/evaluation?epoch=0')
            control.finish(0,[],stage='balance',operational_success=True,scientifically_valid=True)
            with urlopen(endpoint+'/world/0/evaluation?epoch=0') as response:self.assertEqual(json.load(response)['reward'],1)
            body=json.dumps(dict(world=0,revision=control.observe(0)['revision'])).encode()
            with urlopen(Request(endpoint+'/reset',data=body,headers={'Content-Type':'application/json'})) as response:self.assertEqual(response.status,202)
        finally:control.close()
