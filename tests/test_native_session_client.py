"""Process identity and interrupted-session evidence cannot be replaced by HTTP."""
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from labenv.native_session_client import NativeSessionClient,NativeWorkerError


class SessionClientTests(TestCase):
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
