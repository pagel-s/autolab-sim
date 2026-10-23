from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.cpu_text_model import validate_messages,choice_values
from labenv.scientific_program_author import ScientificProgramAuthor,program_task

ROOT=Path(__file__).resolve().parents[1]


class FixtureModel:
    def __init__(self,replies):self.replies=iter(replies);self.calls=[]
    def infer(self,messages,**settings):
        self.calls.append(dict(messages=deepcopy(messages),settings=deepcopy(settings)))
        return dict(text=next(self.replies),input_tokens=10,output_tokens=3)


def stop_program():return dict(schema_version='scientific-program-1',entry='end',max_steps=2,max_commands=1,nodes=dict(end=dict(kind='stop')))


def evidence():return dict(worlds=[dict(id=0,observations=[dict(type='external_support_sensor',force_N=.05)],completed=True)])


class CPURequestTests(unittest.TestCase):
    def test_role_text_boundary_rejects_tools_or_structured_side_channels(self):
        messages=[dict(role='user',content='A public protocol.')];self.assertEqual(validate_messages(messages),messages)
        for bad in [[dict(role='tool',content='private')],[dict(role='user',content={'truth':1})],[dict(role='user',content='x',private=1)]]:
            with self.assertRaises(ValueError):validate_messages(bad)

    def test_numbered_choice_grammar_does_not_select_an_action(self):
        response=dict(type='json_schema',json_schema=dict(schema=dict(type='object',properties=dict(choice=dict(type='integer',enum=[2,0,1])),required=['choice'],additionalProperties=False)))
        self.assertEqual(choice_values(response),[2,0,1]);self.assertIsNone(choice_values(None))
        response['json_schema']['schema']['properties']['choice']['enum']=[True]
        with self.assertRaises(ValueError):choice_values(response)


class ProgramAuthorTests(unittest.TestCase):
    def test_typed_workspace_supplies_structure_without_overriding_bad_science(self):
        program=dict(schema_version='scientific-program-1',entry='accept',max_steps=3,max_commands=1,
            nodes=dict(accept=dict(kind='command',command=dict(action='accept_result'),next='end'),end=dict(kind='stop')))
        model=FixtureModel(['Submit.','{"choice": 1}',json.dumps(program)])
        with tempfile.TemporaryDirectory()as tmp:
            author=ScientificProgramAuthor(model,Path(tmp)/'author.json',dict(goal='Task'),dict(commands=[]),evidence(),presentation='workspace-3')
            self.assertEqual(author.run(),program)
            context=author.report['decisions'][0]['context'];schema=context['output_json_schema']
            self.assertEqual(schema['properties']['entry']['type'],'string')
            self.assertEqual(schema['properties']['nodes']['type'],'object')
            self.assertIsNone(context['last_requested_archived_record'])
            self.assertFalse(author.report['scientific_validity_evaluated'])
            self.assertEqual(len(model.calls),3)

    def test_typed_workspace_rejects_original_list_and_quoted_command_failure(self):
        program=dict(schema_version='scientific-program-1',entry=0,max_steps=2,max_commands=1,
            nodes=[dict(kind='command',command='{"action":"weigh"}',next=1),dict(kind='stop')])
        text=json.dumps(program);model=FixtureModel(['Submit.','{"choice": 1}',text])
        with tempfile.TemporaryDirectory()as tmp:
            author=ScientificProgramAuthor(model,Path(tmp)/'author.json',dict(goal='Task'),dict(commands=[]),evidence(),presentation='workspace-3')
            with self.assertRaises(ValueError):author.run()
            self.assertEqual(author.report['decisions'][0]['calls'][-1]['inference']['text'],text)
            self.assertNotIn('program',author.report)
            self.assertEqual(len(model.calls),3)

    def test_explicit_workspace_marks_duplicate_reads_without_masking_the_tool(self):
        model=FixtureModel(['Read old record.','{"choice": 0}','Read it again.','{"choice": 1}','Submit now.','{"choice": 1}',json.dumps(stop_program())])
        with tempfile.TemporaryDirectory()as tmp:
            author=ScientificProgramAuthor(model,Path(tmp)/'author.json',dict(goal='Task'),dict(commands=[]),evidence(),presentation='workspace-2')
            author.run();context=author.report['decisions'][2]['context']
            self.assertEqual(context['workspace']['stage'],'AUTHORING_A_PROGRAM');self.assertEqual(context['workspace']['new_measurements_acquired_here'],0)
            self.assertEqual(context['archived_record_read_counts'],{'0':2});self.assertEqual(context['last_read_receipt']['previous_reads'],1)
            self.assertFalse(context['last_read_receipt']['new_lab_measurement']);self.assertNotIn('record',context['last_read_receipt'])
            self.assertIn(dict(tool='read_archived_record',world=0),author.report['decisions'][2]['choices'])

    def test_public_contract_defines_the_actual_initial_balance_port(self):
        network=json.loads((ROOT/'reports/native-room-model-episodes-001/session/frozen-worlds/world-0/station-network.json').read_text())
        task=program_task(network)
        self.assertEqual(task['balance_port'],network['transfer']['destination'])
        self.assertEqual(task['operation_contracts']['initial_delivery']['destination'],task['balance_port'])

    def test_inspection_is_model_selected_and_exact_record_is_supplied(self):
        model=FixtureModel(['Inspect record zero.','{"choice": 0}','Propose a bounded program.','{"choice": 0}',json.dumps(stop_program())])
        with tempfile.TemporaryDirectory()as tmp:
            author=ScientificProgramAuthor(model,Path(tmp)/'author.json',dict(goal='A public task.'),dict(commands=[]),evidence())
            result=author.run();self.assertEqual(result,stop_program());self.assertEqual(len(author.report['inspection_receipts']),1)
            self.assertEqual(author.report['decisions'][1]['context']['last_requested_public_record'],evidence()['worlds'][0])
            self.assertFalse(author.report['has_observation_branches']);self.assertFalse(author.report['physical_execution'])

    def test_proposal_without_inspection_is_not_given_unrequested_records(self):
        model=FixtureModel(['Propose now.','{"choice": 1}',json.dumps(stop_program())])
        with tempfile.TemporaryDirectory()as tmp:
            author=ScientificProgramAuthor(model,Path(tmp)/'author.json',dict(goal='Task'),dict(commands=[]),evidence())
            author.run();self.assertEqual(author.report['inspection_receipts'],[])
            self.assertIsNone(author.report['decisions'][0]['context']['last_requested_public_record'])

    def test_invalid_model_program_is_preserved_without_repair_or_retry(self):
        model=FixtureModel(['Propose.','{"choice": 1}','{"schema_version":"invented"}'])
        with tempfile.TemporaryDirectory()as tmp:
            author=ScientificProgramAuthor(model,Path(tmp)/'author.json',dict(goal='Task'),dict(commands=[]),evidence())
            with self.assertRaises(ValueError):author.run()
            saved=json.loads(author.output.read_text());self.assertEqual(saved['status'],'failed');self.assertEqual(len(model.calls),3)
            self.assertEqual(saved['decisions'][-1]['calls'][-1]['inference']['text'],'{"schema_version":"invented"}')
            self.assertNotIn('program',saved)

    def test_inspection_budget_exhaustion_does_not_insert_a_program(self):
        model=FixtureModel(['Inspect.','{"choice": 0}'])
        with tempfile.TemporaryDirectory()as tmp:
            author=ScientificProgramAuthor(model,Path(tmp)/'author.json',dict(goal='Task'),dict(commands=[]),evidence(),max_decisions=1)
            with self.assertRaises(ValueError):author.run()
            self.assertEqual(author.report['status'],'failed');self.assertNotIn('program',author.report)


if __name__=='__main__':unittest.main()
