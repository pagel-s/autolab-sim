"""Deployment options only; model process and health replies are explicit stubs."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock,patch

from labenv.owned_local_model import OwnedLocalModel


class OwnedLocalModelOptionsTests(unittest.TestCase):
    def test_standard_and_reasoned_deployments_use_declared_caps(self):
        for thinking in(False,True):
            with self.subTest(thinking=thinking),tempfile.TemporaryDirectory()as tmp:
                lease=Mock();lease.child_options.return_value={}
                owned=OwnedLocalModel(Path(tmp)/'service-owner',lease,thinking=thinking)
                owned.path=Path(tmp)
                process=Mock();process.pid=12345;process.poll.return_value=None
                health=dict(status='ready',model=owned.model,revision=owned.revision,thinking=thinking,
                    thought_token_cap=512 if thinking else None,max_output_tokens=2048 if thinking else 1024)
                with patch('labenv.owned_local_model.socket.socket'),patch('labenv.owned_local_model.subprocess.Popen',return_value=process)as start,patch('labenv.owned_local_model.urlopen',return_value=io.BytesIO(json.dumps(health).encode())):
                    owned.start();command=start.call_args.args[0]
                    self.assertEqual(command[command.index('--max-output-tokens')+1],'2048'if thinking else'1024')
                    self.assertEqual('--thinking'in command,thinking)
                    if thinking:self.assertEqual(command[command.index('--thought-token-cap')+1],'512')
                    process.poll.return_value=0;process.returncode=0;owned.close()
                self.assertEqual(owned.manifest['status'],'stopped')

    def test_non_boolean_reasoning_mode_is_rejected(self):
        with self.assertRaises(ValueError):OwnedLocalModel('/tmp/not-created',Mock(),thinking=1)


if __name__=='__main__':unittest.main()
