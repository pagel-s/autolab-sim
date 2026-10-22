"""Real HTTP transport with an explicit stub; no real-model/physics claim."""
from copy import deepcopy
import hashlib
from http.server import BaseHTTPRequestHandler,HTTPServer
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest

from labenv.native_control_audit import contains_private_fields
from labenv.remote_model import RemoteTextModel
from labenv.room_agent import NativeRoomScientificAgent,command_menu,room_task
from labenv.room_agent_audit import assess_decisions,request_identity,task_outcomes

ROOT=Path(__file__).resolve().parents[1]


class RoomAgentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=ROOT/'reports/native-room-spatial-heterogeneous-001/session'
        cls.network=json.loads((base/'frozen-worlds/world-0/station-network.json').read_text())
        journal=json.loads((base/'client-world-0.json').read_text())
        cls.observation=next(e['observation'] for e in journal['events'] if e.get('kind')=='action')

    def setUp(self):
        self.requests=[];self.action='weigh';outer=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                raw=self.rfile.read(int(self.headers['Content-Length']));body=json.loads(raw);outer.requests.append((raw,body))
                if body.get('response_format'):
                    choices=next(json.loads(m['content'])['choices'] for m in reversed(body['messages']) if m['role']=='user' and m['content'].startswith('{') and '"choices"' in m['content'])
                    choice=next(int(i) for i,c in choices.items() if c['action']==outer.action)
                    response=json.dumps(dict(choice=choice))
                else:response='Explicit unit-test stub explanation; no model inference.'
                data=json.dumps(dict(model='unit-stub-only',choices=[dict(message=dict(content=response))],usage=dict(prompt_tokens=7,completion_tokens=3))).encode()
                self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        self.server=HTTPServer(('127.0.0.1',0),Handler);self.thread=Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.folder=tempfile.TemporaryDirectory();self.path=Path(self.folder.name)/'agent.json'
        model=RemoteTextModel(f'http://127.0.0.1:{self.server.server_port}/v1','unit-stub-only',key_environment='AUTOLAB_LOCAL_NO_KEY')
        self.agent=NativeRoomScientificAgent(model,'unit-stub-revision',0,self.path,network=self.network)

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join(timeout=5);self.folder.cleanup()

    def selected(self):
        command=self.agent.act(deepcopy(self.observation));report=json.loads(self.path.read_text())
        actions=[dict(command=command,observation=deepcopy(self.observation))]
        return report,actions

    def test_unsafe_acceptance_is_delivered_without_scientific_repair(self):
        self.action='accept_result';report,actions=self.selected()
        self.assertEqual(actions[0]['command'],dict(action='accept_result'));self.assertEqual(len(self.requests),2)
        checks,_=assess_decisions(report,actions,room_task(self.network),'unit-stub-only')
        self.assertTrue(all(c['passed'] for c in checks))

    def test_every_received_http_body_matches_recorded_request_identity(self):
        report,_=self.selected()
        for call,(raw,body) in zip(report['decisions'][0]['calls'],self.requests):
            wire,semantic,*_=request_identity(call,'unit-stub-only')
            self.assertEqual(wire,hashlib.sha256(raw).hexdigest())
            self.assertEqual(semantic,hashlib.sha256(json.dumps(body['messages'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest())
        changed=deepcopy(report['decisions'][0]['calls'][0]);changed['request_settings']['max_tokens']+=1
        self.assertNotEqual(request_identity(changed,'unit-stub-only')[0],hashlib.sha256(self.requests[0][0]).hexdigest())

    def test_changed_delivered_command_is_rejected_by_model_audit(self):
        report,actions=self.selected();actions[0]['command']=dict(action='withdraw_support')
        checks,_=assess_decisions(report,actions,room_task(self.network),'unit-stub-only')
        self.assertFalse(all(c['passed'] for c in checks))

    def test_ledger_interface_is_audited_and_still_delivers_unsafe_choice(self):
        self.agent.presentation='evidence-ledger-2';self.action='accept_result';report,actions=self.selected()
        self.assertEqual(actions[0]['command'],dict(action='accept_result'))
        checks,_=assess_decisions(report,actions,room_task(self.network),'unit-stub-only')
        self.assertTrue(all(c['passed'] for c in checks),checks)
        report['public_presentation']='structured-json-1'
        checks,_=assess_decisions(report,actions,room_task(self.network),'unit-stub-only')
        self.assertFalse(all(c['passed'] for c in checks))

    def test_modified_latest_device_reply_in_wire_prompt_fails_audit(self):
        self.agent.presentation='evidence-ledger-2';report,actions=self.selected()
        call=report['decisions'][0]['calls'][0]
        call['messages'][2]['content']=call['messages'][2]['content'].replace('"station": "measurement"','"station": "compression"')
        checks,_=assess_decisions(report,actions,room_task(self.network),'unit-stub-only')
        self.assertFalse(all(c['passed'] for c in checks))

    def test_changed_reported_inference_cost_is_rejected(self):
        report,actions=self.selected();report['cost']['input_tokens']+=1
        checks,_=assess_decisions(report,actions,room_task(self.network),'unit-stub-only')
        self.assertFalse(next(c['passed'] for c in checks if c['name']=='reported_request_cost_matches_original_calls'))

    def test_cross_world_context_substitution_is_rejected(self):
        report,actions=self.selected();report['decisions'][0]['observation']['id']=1
        checks,_=assess_decisions(report,actions,room_task(self.network),'unit-stub-only')
        self.assertFalse(all(c['passed'] for c in checks))

    def test_private_network_fields_never_enter_public_task(self):
        network=deepcopy(self.network);network['private_evaluator_truth']={'true_mass':123,'score':1}
        self.assertEqual(room_task(network),room_task(self.network));self.assertFalse(contains_private_fields(room_task(network)))

    def test_historical_single_epoch_pass_cannot_authorize_independent_room_agents(self):
        from scripts.run_room_session_agents import qualified_bundle
        prior=ROOT/'reports/native-room-spatial-heterogeneous-001'
        with self.assertRaises(FileNotFoundError):qualified_bundle(prior/'session/frozen-worlds/worlds.json',prior)

    def test_menu_remains_unmasked_across_numbering_and_measurements(self):
        task=room_task(self.network)
        a=command_menu(task,0,1);b=command_menu(task,1,2)
        self.assertCountEqual(a,b);self.assertNotEqual(a,b)
        self.assertIn(dict(action='move_sample',destination='preparation'),a)
        self.assertIn(dict(action='spatial_compression',strain=.25),a)

    def test_valid_measurement_at_wrong_strain_does_not_satisfy_task(self):
        physical=dict(completed_episodes=[dict(id=0,epoch=1,events=[dict(outcome='assay_submitted',job_id='a',parameters=dict(max_strain=.05)),dict(outcome='assay',job_id='a')],
            terminal_evaluation=dict(status='archived',operational_success=True,scientifically_valid=True))])
        result=task_outcomes(physical)[0]
        self.assertTrue(result['measurement_valid']);self.assertFalse(result['task_valid']);self.assertEqual(result['epoch'],1)
        physical['completed_episodes'][0]['events'][0]['parameters']['max_strain']=.08
        self.assertTrue(task_outcomes(physical)[0]['task_valid'])

    def test_failed_archive_is_separate_from_measurement_validity(self):
        physical=dict(completed_episodes=[dict(id=1,epoch=0,events=[dict(outcome='assay_submitted',job_id='a',parameters=dict(max_strain=.08)),dict(outcome='assay',job_id='a')],
            terminal_evaluation=dict(status='aborted',operational_success=False,scientifically_valid=True))])
        result=task_outcomes(physical)[0]
        self.assertTrue(result['measurement_valid']);self.assertTrue(result['target_strain_matched']);self.assertFalse(result['task_valid'])


if __name__=='__main__':unittest.main()
