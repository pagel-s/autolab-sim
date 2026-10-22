"""A queued coordinator interruption must leave terminal evidence, without GPU."""
import json
from pathlib import Path
import signal
import tempfile
from unittest import TestCase
from unittest.mock import patch

from scripts import qualify_native_session as runner


class QueuedSessionSignalTests(TestCase):
    def test_sigterm_during_start_records_failure_and_closes_own_session(self):
        handlers={};closed=[]
        def register(number,handler):handlers[number]=handler
        class QueuedSession:
            def __init__(self,*args,**kwargs):self.report={}
            def start(self):handlers[signal.SIGTERM](signal.SIGTERM,None)
            def close(self):closed.append(True)
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)/'interrupted'
            with patch('sys.argv',['qualify_native_session','--output',str(output),'--interface','native','--profile','reference']),patch.object(runner,'NativeLabSession',QueuedSession),patch.object(runner.signal,'signal',side_effect=register),patch.object(runner,'watch_owning_parent'):
                with self.assertRaisesRegex(KeyboardInterrupt,'signal 15'):runner.main()
            record=json.loads((output/'qualification.json').read_text())
            self.assertEqual(record['status'],'failed');self.assertEqual(record['interruption_signal'],15)
            self.assertIn('KeyboardInterrupt',record['traceback']);self.assertEqual(closed,[True])
