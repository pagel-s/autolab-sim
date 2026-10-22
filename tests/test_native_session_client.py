"""Process identity and interrupted-session evidence cannot be replaced by HTTP."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from labenv.native_session_client import NativeSessionClient,NativeWorkerError,NativeLabSession


class SessionClientTests(TestCase):
    def test_already_failed_worker_cannot_leave_session_marked_running(self):
        with tempfile.TemporaryDirectory() as folder:
            session=NativeLabSession(folder,num_worlds=2,stage='balance',port=0)
            session.report['status']='running'
            session.process=SimpleNamespace(poll=lambda:1,returncode=1,pid=12345)
            with patch('os.killpg',side_effect=AssertionError('Exited process must not be signalled')):session.close()
            report=json.loads((Path(folder)/'session.json').read_text())
            self.assertEqual(report['status'],'failed');self.assertEqual(report['returncode'],1)
            self.assertTrue(report['shutdown']['stopped'])

    def test_confirmed_worker_exit_uses_own_files_before_a_rebound_endpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);obs=dict(id=0,revision=3,status='science_completed',observations=[],commands=[])
            result=dict(world=0,epoch=0,reward=1.)
            (base/'public-control-final.json').write_text(json.dumps(dict(worlds=[obs])))
            (base/'terminal-evaluations.json').write_text(json.dumps([result]))
            client=NativeSessionClient('http://127.0.0.1:1',0,process=SimpleNamespace(poll=lambda:0),physical_output=base)
            with patch.object(client,'_fetch',side_effect=AssertionError('Exited owner must not query a possibly rebound endpoint')):
                self.assertEqual(client.observe(),obs);self.assertEqual(client._evaluation(0),result)

    def test_live_timeout_does_not_claim_exit_or_use_final_files(self):
        client=NativeSessionClient('http://127.0.0.1:1',0,process=SimpleNamespace(poll=lambda:None),physical_output='/tmp/unused')
        with patch.object(client,'_fetch',side_effect=TimeoutError('transient')),patch.object(client,'_final_observation',side_effect=AssertionError('Live owner must not use final-file fallback')):
            with self.assertRaises(TimeoutError):client.observe()

    def test_missing_final_snapshot_is_a_failure_not_a_terminal_success(self):
        with tempfile.TemporaryDirectory() as folder:
            client=NativeSessionClient('http://127.0.0.1:1',0,process=SimpleNamespace(poll=lambda:1),physical_output=folder)
            with self.assertRaises(NativeWorkerError):client.observe()

    def test_actual_navigation_abort_before_first_action_returns_without_reset_or_network(self):
        root=Path(__file__).resolve().parents[1];base=root/'reports/native-room-spatial-range-002/session/physical'
        client=NativeSessionClient('http://127.0.0.1:1',0,process=SimpleNamespace(poll=lambda:0),physical_output=base,episode_limit=1)
        with patch.object(client,'_fetch',side_effect=AssertionError('Exited worker must not be restarted or queried')):
            obs,info=client.reset()
        self.assertEqual(obs['status'],'aborted');self.assertEqual(obs['commands'],[])
        self.assertEqual(info['terminal_evaluation']['termination_reason'],'navigation_path_unavailable')
        self.assertEqual(info['terminal_evaluation']['reward'],0.);self.assertIsNone(info['terminal_evaluation']['scientifically_valid'])
        self.assertEqual(client.trace[-1]['status'],'terminal_before_action')
        with self.assertRaises(ValueError):client.step(dict(action='weigh'))
        with self.assertRaises(ValueError):client.reset()

    def test_terminal_episode_does_not_wait_for_an_impossible_boundary(self):
        client=NativeSessionClient('http://127.0.0.1:1',0)
        with patch.object(client,'observe',return_value=dict(status='aborted')):
            with self.assertRaisesRegex(NativeWorkerError,'Episode ended'):client._wait(lambda obs:False)
