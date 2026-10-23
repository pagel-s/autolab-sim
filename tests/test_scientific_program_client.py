"""Use the actual loopback native API to check program stop/error transport."""
from copy import deepcopy
from pathlib import Path
import tempfile
import threading
import time
import unittest

from labenv.native_session_client import NativeSessionClient
from labenv.native_session_control import NativeSessionControl
from labenv.scientific_program import run_program
from labenv.scientific_program_client import ProgramClient
from labenv.scientific_program_audit import audit_trace


class NativeProgramAbortTests(unittest.TestCase):
    def test_program_stop_and_step_budget_use_real_native_abort_and_ack(self):
        for loop in (False,True):
            with self.subTest(loop=loop),tempfile.TemporaryDirectory()as tmp:
                events=[dict(outcome='episode_started',epoch=0,command_budget=2,step=0)]
                control=NativeSessionControl(2,max_commands=2);port=control.serve(0)
                control.ready(0,events);control.ready(1,events);other=control.observe(1)
                errors=[];cancel=threading.Event()
                def worker():
                    try:
                        while not cancel.wait(.01):
                            reason=control.take_abort(0)
                            if reason is not None:
                                control.finish(0,events,stage='workflow',operational_success=False,scientifically_valid=None,status='aborted',reason=reason)
                                return
                    except BaseException as exc:errors.append(exc)
                thread=threading.Thread(target=worker,daemon=True);thread.start()
                try:
                    native=NativeSessionClient(f'http://127.0.0.1:{port}',0,timeout=3)
                    program=dict(schema_version='scientific-program-1',entry='end',max_steps=2,max_commands=1,nodes=dict(end=dict(kind='stop')))
                    if loop:program['nodes']['end']=dict(kind='branch',condition=dict(field='balance.mass_kg',operator='available'),if_true='end',if_false='end')
                    journal=run_program(ProgramClient(native),program,Path(tmp)/'program.json')
                    self.assertEqual(journal['status'],'policy_error')
                    self.assertEqual(control.observe(1),other);self.assertTrue(control.worlds[0]['terminal_ack'])
                    trace=dict(world=0,protocol_version=2,events=deepcopy(native.trace))
                    result=audit_trace(program,journal,trace,journal['terminal_evaluation'],require_native_abort=True)
                    self.assertTrue(result['causal_integrity_passed'],result['error'])
                    self.assertFalse(result['physical_qualification']);self.assertEqual(journal['commands_attempted'],0)
                    for mode in ('missing_request','wrong_native_reason','false_success'):
                        changed=deepcopy(trace)
                        if mode=='missing_request':changed['events'].pop()
                        elif mode=='wrong_native_reason':changed['events'][-1]['request']['reason']='operator_abort'
                        else:changed['events'][-1]['terminal_evaluation']['scientifically_valid']=True
                        self.assertFalse(audit_trace(program,journal,changed,journal['terminal_evaluation'],require_native_abort=True)['causal_integrity_passed'])
                finally:cancel.set();thread.join(3);control.close()
                self.assertFalse(errors)

    def test_unknown_program_failure_cannot_be_translated_into_an_abort(self):
        class NoTransport:
            world=0
            def observe(self):raise AssertionError('Unknown reason reached transport')
        with self.assertRaises(ValueError):ProgramClient(NoTransport()).abort('invented_recovery')


if __name__=='__main__':unittest.main()
