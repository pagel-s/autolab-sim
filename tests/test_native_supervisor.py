import json
import os
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from http.server import HTTPServer
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from types import SimpleNamespace
from labenv.native_supervisor import NativeSupervisor,validate_spec,build_command
from labenv.research_catalog import handler_for
from labenv.research_viewer import Console


class SupervisorTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.supervisor=NativeSupervisor(self.root)
    def tearDown(self):
        for p in self.supervisor.children.values():
            if p.poll() is None:p.terminate();p.wait(timeout=5)
        self.tmp.cleanup()
    def spec(self):return dict(kind='reference',worlds=4,provider='linear')
    def benign(self,root,spec,out):return [__import__('sys').executable,'-c','import time;time.sleep(30)']
    def test_unsupported_commands_and_agent_provider_combinations_rejected(self):
        for spec in [dict(kind='shell',worlds=4,provider='linear'),dict(kind='reference',worlds=True,provider='linear'),
                     dict(kind='reference',worlds=4,provider='linear',path='/tmp/x'),dict(kind='agent_rehearsal',worlds=8,provider='hyperelastic')]:
            with self.assertRaises(ValueError):validate_spec(spec)
        cmd=build_command(self.root,dict(kind='reference',worlds=4,provider='hyperelastic'),self.root/'out')
        self.assertIn('hyperelastic',cmd);self.assertNotIn('sh',cmd)
    def test_pid_identity_survives_observer_restart_and_stop_is_owned(self):
        with patch('labenv.native_supervisor.build_command',self.benign):job=self.supervisor.launch(self.spec())
        restored=NativeSupervisor(self.root)
        self.assertTrue(restored.snapshot()['jobs'][0]['live_process_verified'])
        restored.stop(job['id']);self.supervisor.children[job['id']].wait(timeout=5);restored.refresh()
        self.assertEqual(restored.snapshot()['jobs'][0]['status'],'stopped')
    def test_reused_or_wrong_pid_identity_is_never_signalled(self):
        with patch('labenv.native_supervisor.build_command',self.benign):job=self.supervisor.launch(self.spec())
        path=self.supervisor._path(job['id']);record=json.loads(path.read_text());record['start_ticks']+=1;path.write_text(json.dumps(record))
        with self.assertRaises(ValueError):self.supervisor.stop(job['id'])
        self.assertIsNone(self.supervisor.children[job['id']].poll())
    def test_file_saying_completed_does_not_override_live_process_or_fabricate_audit(self):
        with patch('labenv.native_supervisor.build_command',self.benign):job=self.supervisor.launch(self.spec())
        out=self.root/job['output'];out.mkdir(parents=True)
        (out/'qualification.json').write_text(json.dumps(dict(status='passed',workflow_qualified=True)))
        self.supervisor.refresh();row=self.supervisor.snapshot()['jobs'][0]
        self.assertTrue(row['live_process_verified']);self.assertNotEqual(row['status'],'completed');self.assertIsNone(row['audit_status'])
    def test_failed_coordinator_is_not_promoted_by_a_successful_child_file(self):
        with patch('labenv.native_supervisor.build_command',self.benign):job=self.supervisor.launch(dict(kind='agent_design',worlds=4,provider='linear'))
        process=self.supervisor.children[job['id']];process.terminate();process.wait(timeout=5)
        out=self.root/job['output'];(out/'final-execution').mkdir(parents=True)
        (out/'campaign.json').write_text(json.dumps(dict(status='failed',error='coordinator lost')))
        (out/'final-execution/qualification.json').write_text(json.dumps(dict(status='evaluated',operations_completed=True)))
        self.supervisor.refresh();record=self.supervisor.snapshot()['jobs'][0]
        self.assertEqual(record['status'],'failed');self.assertEqual(record['error'],'coordinator lost');self.assertIsNone(record['audit_status'])

    def test_materials_preset_uses_qualified_fixed_cell_command_and_no_native_provider(self):
        spec=dict(kind='materials_scientist',worlds=1,provider='recorded')
        self.assertEqual(validate_spec(spec),spec)
        cmd=build_command(self.root,spec,self.root/'out')
        self.assertIn(str(self.root/'scripts/run_materials_scientist.py'),cmd)
        self.assertEqual(cmd[cmd.index('--budget')+1],'6')
        self.assertNotIn('--num-envs',cmd)
        for bad in (dict(spec,worlds=True),dict(spec,worlds=4),dict(spec,provider='linear')):
            with self.assertRaises(ValueError):validate_spec(bad)

    def test_native_materials_preset_is_local_and_has_bounded_full_mobile_batches(self):
        spec=dict(kind='native_materials',worlds=2,provider='recorded')
        self.assertEqual(validate_spec(spec),spec)
        command=build_command(self.root,spec,self.root/'out')
        self.assertEqual(command[0],str(self.root/'vendor/IsaacLab/.venv/bin/python'))
        self.assertEqual(command[1],str(self.root/'scripts/run_native_materials_campaign.py'))
        for flag,value in (('--budget','6'),('--candidate-count','12'),('--batch-size','2')):
            self.assertEqual(command[command.index(flag)+1],value)
        self.assertNotIn('--model-endpoint',command);self.assertNotIn('--stage',command)
        for bad in (dict(spec,worlds=True),dict(spec,worlds=1),dict(spec,provider='linear')):
            with self.assertRaises(ValueError):validate_spec(bad)

    def test_native_materials_queue_restores_owner_and_failed_root_is_not_promoted(self):
        with patch('labenv.native_supervisor.build_command',self.benign):
            job=self.supervisor.launch(dict(kind='native_materials',worlds=2,provider='recorded'))
        out=self.root/job['output'];out.mkdir(parents=True)
        (out/'qualification.json').write_text(json.dumps(dict(status='waiting_for_gpu_lease')))
        restored=NativeSupervisor(self.root);restored.refresh();row=restored.snapshot()['jobs'][0]
        self.assertEqual(row['status'],'queued');self.assertTrue(row['live_process_verified'])
        self.assertIn('view=materialsSearch',row['viewer_url'])
        self.assertTrue(row['output'].startswith('reports/native-materials-campaign-operator-'))
        (out/'qualification.json').write_text(json.dumps(dict(status='failed',error='Actual physical trial interrupted')))
        (out/'campaign-audit.json').write_text(json.dumps(dict(status='passed')))
        process=self.supervisor.children[job['id']];process.terminate();process.wait(timeout=5)
        restored.refresh();row=restored.snapshot()['jobs'][0]
        self.assertEqual(row['status'],'failed');self.assertEqual(row['error'],'Actual physical trial interrupted')
        self.assertIsNone(row['audit_status'])

    def test_native_materials_finalization_reaudits_and_preserves_unscored_status(self):
        out=self.root/'completed';out.mkdir()
        (out/'qualification.json').write_text(json.dumps(dict(status='completed')))
        (out/'campaign-audit.json').write_text(json.dumps(dict(status='qualified_with_truncations',execution_integrity_passed=True,complete_mobile_campaign=True)))
        with patch('labenv.native_supervisor.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout='Audited')) as ran:
            self.assertEqual(self.supervisor._finalize_native_materials(out),'qualified_with_truncations')
            self.assertEqual(ran.call_count,1);self.assertIn('audit_native_materials.py',str(ran.call_args))
        with patch('labenv.native_supervisor.subprocess.run',return_value=SimpleNamespace(returncode=1,stdout='Rejected')):
            with self.assertRaises(ValueError):self.supervisor._finalize_native_materials(out)

    def test_materials_queue_and_viewer_survive_observer_restart(self):
        with patch('labenv.native_supervisor.build_command',self.benign):
            job=self.supervisor.launch(dict(kind='materials_scientist',worlds=1,provider='recorded'))
        out=self.root/job['output'];out.mkdir(parents=True)
        (out/'qualification.json').write_text(json.dumps(dict(status='waiting_for_gpu_lease')))
        restored=NativeSupervisor(self.root);restored.refresh();row=restored.snapshot()['jobs'][0]
        self.assertEqual(row['status'],'queued');self.assertIn('view=materialsSearch',row['viewer_url'])
        self.assertTrue(row['output'].startswith('reports/materials-scientist-operator-'))
        restored.stop(job['id']);self.supervisor.children[job['id']].wait(timeout=5);restored.refresh()
        self.assertEqual(restored.snapshot()['jobs'][0]['status'],'stopped')

    def test_failed_scientist_cannot_be_promoted_by_child_or_audit_artifacts(self):
        with patch('labenv.native_supervisor.build_command',self.benign):
            job=self.supervisor.launch(dict(kind='materials_scientist',worlds=1,provider='recorded'))
        process=self.supervisor.children[job['id']];process.terminate();process.wait(timeout=5)
        out=self.root/job['output'];(out/'campaign').mkdir(parents=True)
        (out/'qualification.json').write_text(json.dumps(dict(status='failed',error='Model acquisition interrupted')))
        (out/'campaign/qualification.json').write_text(json.dumps(dict(status='completed')))
        (out/'scientist-audit.json').write_text(json.dumps(dict(status='passed')))
        self.supervisor.refresh();row=self.supervisor.snapshot()['jobs'][0]
        self.assertEqual(row['status'],'failed');self.assertEqual(row['error'],'Model acquisition interrupted')
        self.assertIsNone(row['audit_status'])

    def test_materials_finalization_requires_both_actual_auditor_processes(self):
        out=self.root/'completed';out.mkdir()
        (out/'qualification.json').write_text(json.dumps(dict(status='completed',model_shutdown=dict(stopped=True),worker_shutdown=dict(stopped=True))))
        (out/'scientist-audit.json').write_text(json.dumps(dict(status='passed')))
        with patch('labenv.native_supervisor.subprocess.run',return_value=SimpleNamespace(returncode=0,stdout='Audited')) as ran:
            self.assertEqual(self.supervisor._finalize_materials(out),'passed')
            self.assertEqual(ran.call_count,2)
            self.assertIn('audit_adaptive_materials.py',str(ran.call_args_list[0]))
            self.assertIn('audit_materials_scientist.py',str(ran.call_args_list[1]))
        with patch('labenv.native_supervisor.subprocess.run',return_value=SimpleNamespace(returncode=1,stdout='Rejected')) as ran:
            with self.assertRaises(ValueError):self.supervisor._finalize_materials(out)
            self.assertEqual(ran.call_count,1)


class OperatorHttpTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.supervisor=NativeSupervisor(Path(self.tmp.name))
        self.server=HTTPServer(('127.0.0.1',0),handler_for(Console(),self.supervisor))
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.url=f'http://127.0.0.1:{self.server.server_port}'
    def tearDown(self):self.server.shutdown();self.server.server_close();self.thread.join();self.tmp.cleanup()
    def test_origin_content_type_and_no_arbitrary_fields(self):
        for body,headers in [(dict(kind='reference',worlds=4,provider='linear'),{'Origin':'https://example.org','Content-Type':'application/json'}),
                             (dict(kind='reference',worlds=4,provider='linear'),{}),
                             (dict(kind='reference',worlds=4,provider='linear',command='shell'),{'Content-Type':'application/json'})]:
            req=Request(self.url+'/api/native/jobs/start',data=json.dumps(body).encode(),headers=headers)
            with self.assertRaises(HTTPError):urlopen(req,timeout=5)
        with urlopen(self.url+'/api/native/jobs',timeout=5) as r:data=json.load(r)
        self.assertTrue(data['enabled']);self.assertEqual(data['jobs'],[])
