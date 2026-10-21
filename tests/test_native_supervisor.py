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
