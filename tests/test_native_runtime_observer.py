import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from labenv.native_runtime_observer import room_runtime


class NativeRuntimeObserverTests(unittest.TestCase):
    def test_diagnostic_python_flags_require_a_real_script_not_command_payload(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);transfer=root/'reports/transfer';physical=transfer/'execution/session/physical';physical.mkdir(parents=True)
            (physical.parent/'session.json').write_text(json.dumps(dict(coordinator_pid=100,owned_pid=200,session_id='diagnostic')))
            script=str(root/'scripts/execute_room_probe.py')
            a=['python',script,'--output',str(transfer)]
            b=['python',str(root/'scripts/qualify_native_labs.py'),'--output',str(physical),'--control-session-id','diagnostic','--control-protocol','2']
            identities={100:dict(command=a,start_ticks=10),200:dict(command=b,start_ticks=20)}
            with patch('labenv.native_runtime_observer.process_identity',side_effect=identities.get),patch('labenv.native_runtime_observer.parent_pid',return_value=100):
                for flags in ([],['-u'],['-X','faulthandler'],['-X','faulthandler','-u'],['-u','-X','faulthandler']):
                    a[:]=['python',*flags,script,'--output',str(transfer)]
                    self.assertTrue(room_runtime(root,physical)['both_processes_verified'],flags)
                for flags in (['-c','pass'],['-m','unrelated'],['-X','unknown'],['-X'],['-u','-u'],['-X','faulthandler','-X','faulthandler']):
                    a[:]=['python',*flags,script,'--output',str(transfer)]
                    self.assertFalse(room_runtime(root,physical)['both_processes_verified'],flags)

    def test_probe_transfer_owner_requires_exact_execution_phase_and_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);transfer=root/'reports/transfer';physical=transfer/'execution/session/physical';physical.mkdir(parents=True)
            (physical.parent/'session.json').write_text(json.dumps(dict(coordinator_pid=100,owned_pid=200,session_id='transfer-session')))
            a=['python','-u',str(root/'scripts/execute_room_probe.py'),'--output',str(transfer)]
            b=['python',str(root/'scripts/qualify_native_labs.py'),'--output',str(physical),'--control-session-id','transfer-session','--control-protocol','2']
            identities={100:dict(command=a,start_ticks=10),200:dict(command=b,start_ticks=20)}
            with patch('labenv.native_runtime_observer.process_identity',side_effect=identities.get),patch('labenv.native_runtime_observer.parent_pid',return_value=100):
                self.assertTrue(room_runtime(root,physical)['both_processes_verified'])
                a[-1]=str(transfer.parent/'another-transfer');self.assertFalse(room_runtime(root,physical)['both_processes_verified'])
                a[-1]=str(transfer);b[-3]='another-session';self.assertFalse(room_runtime(root,physical)['both_processes_verified'])
                b[-3]='transfer-session'
                with patch('labenv.native_runtime_observer.parent_pid',return_value=999):self.assertFalse(room_runtime(root,physical)['both_processes_verified'])
                wrong=transfer/'final-execution/session/physical';wrong.mkdir(parents=True)
                (wrong.parent/'session.json').write_text((physical.parent/'session.json').read_text());b[3]=str(wrong)
                self.assertFalse(room_runtime(root,wrong)['both_processes_verified'])

    def test_upstream_arena_owner_requires_exact_output_uuid_and_native_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);physical=root/'reports/arena/session/physical';physical.mkdir(parents=True)
            (physical.parent/'session.json').write_text(json.dumps(dict(coordinator_pid=100,owned_pid=200,session_id='arena-session')))
            a=['python','-u',str(root/'scripts/qualify_room_arena_runner.py'),'--output',str(physical.parent.parent)]
            b=['python',str(root/'scripts/qualify_native_labs.py'),'--output',str(physical),'--control-session-id','arena-session','--control-protocol','2']
            identities={100:dict(command=a,start_ticks=10),200:dict(command=b,start_ticks=20)}
            with patch('labenv.native_runtime_observer.process_identity',side_effect=identities.get),patch('labenv.native_runtime_observer.parent_pid',return_value=100):
                self.assertTrue(room_runtime(root,physical)['both_processes_verified'])
                for command,old,new in ((a,str(physical.parent.parent),str(root/'reports/another-arena')),(b,'arena-session','another-session')):
                    index=command.index(old);command[index]=new
                    self.assertFalse(room_runtime(root,physical)['both_processes_verified']);command[index]=old
                with patch('labenv.native_runtime_observer.parent_pid',return_value=999):self.assertFalse(room_runtime(root,physical)['both_processes_verified'])

    def test_campaign_owner_must_match_exact_nested_physical_phase(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);campaign=root/'reports/native-room-plan-campaign-tools-test';physical=campaign/'development-rehearsal/session/physical';physical.mkdir(parents=True)
            (physical.parent/'session.json').write_text(json.dumps(dict(coordinator_pid=100,owned_pid=200,session_id='ownphase')))
            a=['python','-u',str(root/'scripts/run_room_tool_campaign.py'),'--output',str(campaign)]
            b=['python',str(root/'scripts/qualify_native_labs.py'),'--output',str(physical),'--control-session-id','ownphase','--control-protocol','2']
            identities={100:dict(command=a,start_ticks=10),200:dict(command=b,start_ticks=20)}
            with patch('labenv.native_runtime_observer.process_identity',side_effect=identities.get),patch('labenv.native_runtime_observer.parent_pid',return_value=100):
                self.assertTrue(room_runtime(root,physical)['both_processes_verified'])
                a[-1]=str(campaign.parent/'another-campaign');self.assertFalse(room_runtime(root,physical)['both_processes_verified'])
                a[-1]=str(campaign);a[2]=str(root/'scripts/qualify_room_episodes.py');self.assertFalse(room_runtime(root,physical)['both_processes_verified'])

    def test_liveness_requires_both_commands_uuid_output_and_os_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);physical=root/'reports/native-room-test/session/physical';physical.mkdir(parents=True)
            (physical.parent/'session.json').write_text(json.dumps(dict(status='running',coordinator_pid=100,owned_pid=200,session_id='actualsession')))
            a=['python','-u',str(root/'scripts/qualify_range_room.py'),'--output',str(physical.parent.parent)]
            b=['python',str(root/'scripts/qualify_native_labs.py'),'--output',str(physical),'--control-session-id','actualsession','--control-protocol','2']
            identities={100:dict(command=a,start_ticks=10),200:dict(command=b,start_ticks=20)}
            with patch('labenv.native_runtime_observer.process_identity',side_effect=identities.get),patch('labenv.native_runtime_observer.parent_pid',return_value=100):
                self.assertTrue(room_runtime(root,physical)['both_processes_verified'])
                for old,new in [('actualsession','another-session'),(str(physical),str(physical.parent)),(str(root/'scripts/qualify_native_labs.py'),'unrelated.py')]:
                    index=b.index(old);b[index]=new
                    self.assertFalse(room_runtime(root,physical)['both_processes_verified']);b[index]=old
                b+=['--output',str(physical)];self.assertFalse(room_runtime(root,physical)['both_processes_verified']);del b[-2:]
                saved=identities.pop(100);self.assertFalse(room_runtime(root,physical)['both_processes_verified']);identities[100]=saved
                with patch('labenv.native_runtime_observer.parent_pid',return_value=999):self.assertFalse(room_runtime(root,physical)['both_processes_verified'])

    def test_recorded_running_status_alone_never_establishes_liveness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);physical=root/'reports/native-room-test/session/physical';physical.mkdir(parents=True)
            (physical.parent/'session.json').write_text(json.dumps(dict(status='running',coordinator_pid=100,owned_pid=200,session_id='actualsession')))
            with patch('labenv.native_runtime_observer.process_identity',return_value=None):self.assertFalse(room_runtime(root,physical)['both_processes_verified'])
            self.assertFalse(room_runtime(root,root/'outside/session/physical')['both_processes_verified'])


if __name__=='__main__':unittest.main()
