"""Actual local HTTP with an explicit stub; no model/physical success inferred."""
from copy import deepcopy
import hashlib
from http.server import BaseHTTPRequestHandler,HTTPServer
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest

from labenv.native_control_audit import contains_private_fields
from labenv.native_scientific_plan import validate_physical_cases
from labenv.remote_model import RemoteTextModel
from labenv.room_agent_audit import request_identity
from labenv.room_rehearsal_author import RoomProcedureAuthor,planning_task,authoring_menu
from labenv.room_rehearsal_tool_audit import assess_author

ROOT=Path(__file__).resolve().parents[1]


class RoomRehearsalToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.network=json.loads((ROOT/'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/world-0/station-network.json').read_text())
        cls.public=json.loads((ROOT/'reports/native-room-plan-campaign-001/final-execution/public-observations.json').read_text())

    def setUp(self):
        self.selections=[];self.requests=[];self.proposals=[];outer=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def do_POST(self):
                raw=self.rfile.read(int(self.headers['Content-Length']));body=json.loads(raw);outer.requests.append((raw,body))
                if body.get('response_format'):
                    packet=next(json.loads(m['content']) for m in reversed(body['messages']) if m['role']=='user' and m['content'].startswith('{') and '"choices"' in m['content']);wanted=outer.selections.pop(0)
                    choice=next(int(i) for i,c in packet['choices'].items() if c==wanted);response=json.dumps(dict(choice=choice))
                elif body['messages'][-1]['content'].startswith('You selected propose_complete_plan.'):
                    response=outer.proposals.pop(0)
                else:response='Explicit software stub only; selecting the supplied test choice.'
                data=json.dumps(dict(model='unit-stub-only',choices=[dict(message=dict(content=response))],usage=dict(prompt_tokens=7,completion_tokens=3))).encode()
                self.send_response(200);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        self.server=HTTPServer(('127.0.0.1',0),Handler);self.thread=Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.temp=tempfile.TemporaryDirectory();self.output=Path(self.temp.name)/'author.json';self.task=planning_task(self.network)
        self.model=RemoteTextModel(f'http://127.0.0.1:{self.server.server_port}/v1','unit-stub-only',key_environment='AUTOLAB_LOCAL_NO_KEY')

    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join(timeout=5);self.temp.cleanup()

    def append(self,action,**kwargs):return dict(tool='append_command',command=dict(action=action,**kwargs))

    def initial(self,rehearse=False):
        self.selections=[self.append('accept_result'),dict(tool='rehearse_plan' if rehearse else 'execute_final')]
        author=RoomProcedureAuthor(self.model,self.output,self.task);plan=author.run();self.assertEqual(author.request_rehearsal(plan),rehearse)
        return author,json.loads(self.output.read_text())

    def test_unsafe_initial_acceptance_and_declining_rehearsal_are_not_repaired(self):
        _,report=self.initial();self.assertEqual(report['plan']['commands'],[dict(action='accept_result')])
        checks,_=assess_author(report,self.task,'unit-stub-only');self.assertTrue(all(c['passed'] for c in checks),checks)

    def test_ledger_draft_preserves_every_selected_step_and_audits_actual_requests(self):
        self.selections=[self.append('weigh'),self.append('weigh'),self.append('accept_result'),dict(tool='execute_final')]
        author=RoomProcedureAuthor(self.model,self.output,self.task,presentation='evidence-ledger-2');plan=author.run();author.request_rehearsal(plan)
        self.assertEqual(plan['commands'],[dict(action='weigh'),dict(action='weigh'),dict(action='accept_result')])
        report=json.loads(self.output.read_text());checks,identities=assess_author(report,self.task,'unit-stub-only')
        self.assertTrue(all(c['passed'] for c in checks),checks)
        self.assertEqual([r[0] for r in identities],[hashlib.sha256(raw).hexdigest() for raw,_ in self.requests])
        report['decisions'][2]['messages'][2]['content']=report['decisions'][2]['messages'][2]['content'].replace('2. {"action": "weigh"}','2. {"action": "withdraw_support"}')
        checks,_=assess_author(report,self.task,'unit-stub-only');self.assertFalse(all(c['passed'] for c in checks))

    def test_requested_draft_check_is_public_unexecuted_and_bound_to_its_exact_prefix(self):
        task=planning_task(self.network,presentation='evidence-ledger-3')
        self.selections=[self.append('weigh'),dict(tool='inspect_draft'),self.append('accept_result'),dict(tool='execute_final')]
        author=RoomProcedureAuthor(self.model,self.output,task,presentation='evidence-ledger-3');plan=author.run();author.request_rehearsal(plan)
        report=json.loads(self.output.read_text());inspection=report['decisions'][1]['draft_inspection']
        self.assertEqual(inspection['commands_checked'],1);self.assertEqual(inspection['execution'],'not_executed')
        self.assertEqual(plan['commands'],[dict(action='weigh'),dict(action='accept_result')])
        checks,_=assess_author(report,task,'unit-stub-only');self.assertTrue(all(c['passed'] for c in checks),checks)
        report['decisions'][1]['draft_inspection']['commands_checked']=0
        checks,_=assess_author(report,task,'unit-stub-only');self.assertFalse(all(c['passed'] for c in checks))

    def test_draft_inspection_is_unavailable_in_older_versions_and_never_forced(self):
        self.assertNotIn(dict(tool='inspect_draft'),authoring_menu(self.task,0))
        task=planning_task(self.network,presentation='evidence-ledger-3')
        self.assertIn(dict(tool='inspect_draft'),authoring_menu(task,0,presentation='evidence-ledger-3'))
        self.selections=[self.append('accept_result'),dict(tool='execute_final')]
        author=RoomProcedureAuthor(self.model,self.output,task,presentation='evidence-ledger-3');plan=author.run();author.request_rehearsal(plan)
        self.assertEqual(plan['commands'],[dict(action='accept_result')])
        report=json.loads(self.output.read_text());checks,_=assess_author(report,task,'unit-stub-only')
        self.assertTrue(all(c['passed'] for c in checks),checks)

    def test_actual_received_wire_requests_match_audited_prompts_and_usage(self):
        _,report=self.initial(rehearse=True);checks,identities=assess_author(report,self.task,'unit-stub-only')
        self.assertTrue(all(c['passed'] for c in checks),checks);self.assertEqual(len(identities),4)
        for expected,(raw,body) in zip(identities,self.requests):
            self.assertEqual(expected[0],hashlib.sha256(raw).hexdigest())
            self.assertEqual(expected[1],hashlib.sha256(json.dumps(body['messages'],sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest())

    def test_only_model_requested_development_world_reaches_revision_prompt(self):
        previous=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')])
        self.selections=[dict(tool='inspect_rehearsal_world',world=1),self.append('accept_result')]
        author=RoomProcedureAuthor(self.model,self.output,self.task,previous=previous,rehearsal=self.public);author.run();report=json.loads(self.output.read_text())
        first=json.loads(report['decisions'][0]['messages'][1]['content']);second=json.loads(report['decisions'][1]['messages'][1]['content'])
        self.assertIsNone(first['public_rehearsal_world']);self.assertEqual(second['public_rehearsal_world'],self.public['worlds'][1])
        checks,_=assess_author(report,self.task,'unit-stub-only',previous=previous,rehearsal=self.public);self.assertTrue(all(c['passed'] for c in checks),checks)
        with self.assertRaises(ValueError):author.request_rehearsal(report['plan'])

    def test_substituted_public_world_is_rejected_by_independent_prompt_audit(self):
        previous=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')])
        self.selections=[dict(tool='inspect_rehearsal_world',world=1),self.append('accept_result')]
        RoomProcedureAuthor(self.model,self.output,self.task,previous=previous,rehearsal=self.public).run();report=json.loads(self.output.read_text())
        packet=json.loads(report['decisions'][1]['messages'][1]['content']);packet['public_rehearsal_world']=self.public['worlds'][0]
        report['decisions'][1]['messages'][1]['content']=json.dumps(packet)
        checks,_=assess_author(report,self.task,'unit-stub-only',previous=previous,rehearsal=self.public);self.assertFalse(all(c['passed'] for c in checks))

    def test_modified_plan_or_actual_choice_cannot_pass(self):
        _,report=self.initial();report['plan']['commands'].insert(0,dict(action='withdraw_support'))
        checks,_=assess_author(report,self.task,'unit-stub-only');self.assertFalse(all(c['passed'] for c in checks))
        report=json.loads(self.output.read_text());call=report['decisions'][0]['calls'][-1];call['request_settings']['max_tokens']+=1
        checks,_=assess_author(report,self.task,'unit-stub-only');self.assertFalse(all(c['passed'] for c in checks))
        self.assertNotEqual(request_identity(call,'unit-stub-only')[0],hashlib.sha256(self.requests[1][0]).hexdigest())

    def test_exhausted_command_budget_never_inserts_acceptance(self):
        self.selections=[self.append('weigh')]*20
        with self.assertRaises(ValueError):RoomProcedureAuthor(self.model,self.output,self.task).run()
        report=json.loads(self.output.read_text());self.assertEqual(report['status'],'failed');self.assertNotIn('plan',report)
        self.assertEqual(len(report['decisions']),20);self.assertTrue(all(d['selected']['command']==dict(action='weigh') for d in report['decisions']))

    def test_private_truth_and_reordered_world_records_are_refused(self):
        previous=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')]);public=deepcopy(self.public)
        public['worlds'].reverse()
        with self.assertRaises(ValueError):RoomProcedureAuthor(self.model,self.output,self.task,previous=previous,rehearsal=public)
        public=deepcopy(self.public);public['private_evaluator_truth']={'true_mass':999}
        with self.assertRaises(ValueError):RoomProcedureAuthor(self.model,self.output,self.task,previous=previous,rehearsal=public)
        public=deepcopy(self.public);public['worlds'][0]['id']=False
        with self.assertRaises(ValueError):RoomProcedureAuthor(self.model,self.output,self.task,previous=previous,rehearsal=public)

    def test_all_commands_remain_available_and_evaluation_cases_are_not_task_fields(self):
        a=authoring_menu(self.task,0,4);b=authoring_menu(self.task,7,4);self.assertCountEqual(a,b)
        self.assertIn(self.append('spatial_compression',strain=.25),a);self.assertIn(self.append('accept_result'),a)
        self.assertFalse(contains_private_fields(self.task));self.assertNotIn('physical_cases',self.task)
        dev=json.loads((ROOT/'configs/experiments/room-tools-development.json').read_text());evaluation=json.loads((ROOT/'configs/experiments/room-tools-evaluation.json').read_text())
        validate_physical_cases(dev,4);validate_physical_cases(evaluation,4)
        self.assertFalse({c['id'] for c in dev['cases']}&{c['id'] for c in evaluation['cases']})

    def test_explicit_v4_edits_preserve_unsafe_choices_and_stale_requested_inspection(self):
        task=planning_task(self.network,presentation='evidence-ledger-4')
        self.selections=[self.append('weigh'),dict(tool='inspect_draft'),dict(tool='undo_last_draft_command'),
            self.append('spatial_compression',strain=.25),dict(tool='clear_draft'),self.append('accept_result'),dict(tool='execute_final')]
        author=RoomProcedureAuthor(self.model,self.output,task,presentation='evidence-ledger-4');plan=author.run();author.request_rehearsal(plan)
        self.assertEqual(plan['commands'],[dict(action='accept_result')])
        report=json.loads(self.output.read_text());checks,_=assess_author(report,task,'unit-stub-only');self.assertTrue(all(c['passed']for c in checks),checks)
        packet=next(json.loads(m['content'])for m in report['decisions'][3]['messages']if m['role']=='user'and m['content'].startswith('{')and '"requested_inspection_matches_current_draft"'in m['content'])
        self.assertFalse(packet['requested_inspection_matches_current_draft'])
        for row in report['decisions']:self.assertIn(self.append('spatial_compression',strain=.25),row['choices'])
        report['decisions'][2]['draft_edit']['commands_after']=[dict(action='withdraw_support')]
        checks,_=assess_author(report,task,'unit-stub-only');self.assertFalse(all(c['passed']for c in checks))

    def test_v4_capacity_refusal_allows_model_selected_undo_without_inserted_acceptance(self):
        task=planning_task(self.network,presentation='evidence-ledger-4')
        self.selections=[self.append('weigh')]*21+[dict(tool='undo_last_draft_command'),self.append('accept_result'),dict(tool='execute_final')]
        author=RoomProcedureAuthor(self.model,self.output,task,presentation='evidence-ledger-4');plan=author.run();author.request_rehearsal(plan)
        self.assertEqual(plan['commands'],[dict(action='weigh')]*19+[dict(action='accept_result')])
        report=json.loads(self.output.read_text());self.assertEqual(report['decisions'][20]['draft_append_result']['status'],'refused')
        self.assertEqual(len(report['decisions']),23)
        checks,_=assess_author(report,task,'unit-stub-only');self.assertTrue(all(c['passed']for c in checks),checks)

    def test_v4_frozen_reread_receipts_do_not_create_new_physics_or_extra_credit(self):
        task=planning_task(self.network,presentation='evidence-ledger-4')
        previous=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')])
        self.selections=[dict(tool='inspect_rehearsal_world',world=1),dict(tool='inspect_rehearsal_world',world=1),dict(tool='undo_last_draft_command'),self.append('accept_result')]
        author=RoomProcedureAuthor(self.model,self.output,task,previous=previous,rehearsal=self.public,presentation='evidence-ledger-4');author.run()
        report=json.loads(self.output.read_text());a=report['decisions'][0]['rehearsal_inspection_receipt'];b=report['decisions'][1]['rehearsal_inspection_receipt']
        self.assertFalse(a['identical_to_previous_read']);self.assertTrue(b['identical_to_previous_read']);self.assertEqual(b['request_number_for_world'],2)
        self.assertEqual(a['record_sha256'],b['record_sha256']);self.assertFalse(b['advances_execution'])
        self.assertEqual(report['decisions'][2]['draft_edit']['status'],'no_effect')
        checks,_=assess_author(report,task,'unit-stub-only',previous=previous,rehearsal=self.public);self.assertTrue(all(c['passed']for c in checks),checks)
        with self.assertRaises(ValueError):author.request_rehearsal(report['plan'])
        report['decisions'][1]['rehearsal_inspection_receipt']['advances_execution']=True
        checks,_=assess_author(report,task,'unit-stub-only',previous=previous,rehearsal=self.public);self.assertFalse(all(c['passed']for c in checks))

    def test_historical_v3_wire_prompts_stay_identical_after_edit_tools_are_added(self):
        record=json.loads((ROOT/'reports/room-decision-workspace-002/author.json').read_text())
        task=planning_task(self.network,presentation='evidence-ledger-3')
        checks,_=assess_author(record,task,'qwen3-14b-nf4');self.assertTrue(all(c['passed']for c in checks),checks)
        self.assertNotIn(dict(tool='clear_draft'),authoring_menu(task,0,presentation='evidence-ledger-3'))

    def test_v5_stage_contract_and_requested_world_are_bound_to_actual_wire_calls(self):
        task=planning_task(self.network,presentation='evidence-ledger-5')
        phase=ROOT/'reports/native-room-plan-campaign-tools-002/development-rehearsal'
        previous=json.loads((phase/'plan.json').read_text());public=json.loads((phase/'public-observations.json').read_text())
        self.selections=[dict(tool='inspect_rehearsal_world',world=3),self.append('accept_result')]
        author=RoomProcedureAuthor(self.model,self.output,task,previous=previous,rehearsal=public,presentation='evidence-ledger-5')
        self.assertEqual(author.run()['commands'],[dict(action='accept_result')])
        record=json.loads(self.output.read_text());context=json.loads(record['decisions'][1]['messages'][2]['content'])['procedure_context']
        self.assertEqual(context['loaded_world'],3);self.assertEqual(context['requested_worlds_so_far'],[3])
        checks,identities=assess_author(record,task,'unit-stub-only',previous=previous,rehearsal=public)
        self.assertTrue(all(c['passed']for c in checks),checks)
        self.assertEqual([r[0]for r in identities],[hashlib.sha256(raw).hexdigest()for raw,_ in self.requests])
        packet=json.loads(record['decisions'][1]['messages'][2]['content']);packet['procedure_context']['loaded_world']=0
        record['decisions'][1]['messages'][2]['content']=json.dumps(packet)
        checks,_=assess_author(record,task,'unit-stub-only',previous=previous,rehearsal=public)
        self.assertFalse(all(c['passed']for c in checks))

    def test_historical_v4_revision_wire_prompts_remain_identical(self):
        folder=ROOT/'reports/room-decision-workspace-004'
        record=json.loads((folder/'author.json').read_text());task=planning_task(self.network,presentation='evidence-ledger-4')
        checks,_=assess_author(record,task,'qwen3-14b-nf4',previous=json.loads((folder/'frozen-revision-plan.json').read_text()),rehearsal=json.loads((folder/'frozen-revision-public.json').read_text()))
        self.assertTrue(all(c['passed']for c in checks),checks)

    def test_whole_proposal_uses_actual_json_response_without_scientific_repair(self):
        task=planning_task(self.network,presentation='evidence-ledger-6')
        unsafe=dict(schema_version='native-scientific-plan-1',commands=[dict(action='spatial_compression',strain=.25),dict(action='accept_result')])
        self.selections=[self.append('weigh'),dict(tool='propose_complete_plan'),dict(tool='execute_final')]
        self.proposals=[json.dumps(unsafe)]
        author=RoomProcedureAuthor(self.model,self.output,task,presentation='evidence-ledger-6')
        self.assertEqual(author.run(),unsafe);author.request_rehearsal(unsafe)
        report=json.loads(self.output.read_text());self.assertEqual(report['decisions'][1]['draft_replacement']['commands_before'],[dict(action='weigh')])
        checks,identities=assess_author(report,task,'unit-stub-only')
        self.assertTrue(all(c['passed']for c in checks),checks)
        self.assertEqual([r[0]for r in identities],[hashlib.sha256(raw).hexdigest()for raw,_ in self.requests])
        report['decisions'][1]['calls'][2]['inference']['text']=json.dumps(dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')]))
        checks,_=assess_author(report,task,'unit-stub-only');self.assertFalse(all(c['passed']for c in checks))

    def test_bad_whole_proposal_is_preserved_and_never_retried_or_repaired(self):
        task=planning_task(self.network,presentation='evidence-ledger-6')
        self.selections=[dict(tool='propose_complete_plan')];self.proposals=['{"commands":[]}']
        author=RoomProcedureAuthor(self.model,self.output,task,presentation='evidence-ledger-6')
        with self.assertRaises(ValueError):author.run()
        report=json.loads(self.output.read_text());self.assertEqual(report['status'],'failed');self.assertNotIn('plan',report)
        self.assertEqual(len(self.requests),3);self.assertEqual(report['decisions'][0]['calls'][2]['inference']['text'],'{"commands":[]}')

    def test_reasoned_authoring_budgets_are_explicit_and_wire_bound(self):
        task=planning_task(self.network,presentation='evidence-ledger-6')
        plan=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')])
        self.selections=[dict(tool='propose_complete_plan'),dict(tool='execute_final')];self.proposals=[json.dumps(plan)]
        author=RoomProcedureAuthor(self.model,self.output,task,presentation='evidence-ledger-6',inference_budget='reasoned')
        self.assertEqual(author.run(),plan);author.request_rehearsal(plan)
        report=json.loads(self.output.read_text());self.assertEqual(report['inference_budget'],'reasoned')
        self.assertEqual([body['max_tokens']for _,body in self.requests],[1024,1024,2048,1024,1024])
        checks,identities=assess_author(report,task,'unit-stub-only');self.assertTrue(all(c['passed']for c in checks),checks)
        self.assertEqual([r[0]for r in identities],[hashlib.sha256(raw).hexdigest()for raw,_ in self.requests])
        report['inference_budget']='standard';checks,_=assess_author(report,task,'unit-stub-only')
        self.assertFalse(all(c['passed']for c in checks))


if __name__=='__main__':unittest.main()
