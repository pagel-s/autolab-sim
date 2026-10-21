import json
import unittest
from scripts.plan_native_experiment import query_plan


class Responses:
    def __init__(self,responses):self.responses=iter(responses);self.calls=[]
    def infer(self,messages,max_tokens):
        self.calls.append((messages,max_tokens));return dict(text=next(self.responses))


class PlanningReviewTests(unittest.TestCase):
    def test_array_wire_adapter_preserves_every_model_command(self):
        commands=[dict(action='weigh'),dict(action='elastic_test',force_N=-5000),dict(action='accept_result')]
        wire=json.dumps(dict(rationale='declared model choice',request_rehearsal=False,plan=commands))
        decision,calls=query_plan(Responses([wire]),[])
        self.assertEqual(decision['plan']['commands'],commands)
        self.assertEqual(json.loads(calls[0]['inference']['text'])['plan'],commands)
        self.assertIn('container_only',calls[0]['format_normalization'])
    def decision(self,commands):
        return json.dumps(dict(rationale='Observed measurements require assessment',request_rehearsal=False,
            plan=dict(schema_version='native-scientific-plan-1',commands=commands)))
    def test_unsafe_model_plan_is_not_silently_repaired(self):
        text=self.decision([dict(action='weigh'),dict(action='elastic_test',force_N=-30),dict(action='accept_result')])
        model=Responses([text,text]);decision,calls=query_plan(model,[dict(role='user',content='public data')],reviews=1)
        self.assertEqual(decision,json.loads(text));self.assertEqual(len(calls),2)
        self.assertNotIn('withdraw_support',str(model.calls[1][0][-1]))
    def test_only_model_authored_revision_changes_commands_and_cost_is_explicit(self):
        initial=self.decision([dict(action='accept_result')])
        revised=self.decision([dict(action='withdraw_support'),dict(action='weigh'),dict(action='elastic_test',force_N=-30),dict(action='accept_result')])
        model=Responses([initial,revised]);decision,calls=query_plan(model,[dict(role='user',content='public data')],reviews=1,max_tokens=2048)
        self.assertEqual(decision,json.loads(revised));self.assertEqual([c[1] for c in model.calls],[2048,2048])
        self.assertEqual(calls[1]['messages'][-2]['content'],initial)
    def test_malformed_json_is_retained_and_does_not_trigger_an_implicit_retry(self):
        model=Responses(['not JSON']);retained=[]
        with self.assertRaises(ValueError):query_plan(model,[],reviews=2,on_call=lambda calls:retained.extend(calls))
        self.assertEqual(len(model.calls),1);self.assertEqual(retained[0]['inference']['text'],'not JSON')
