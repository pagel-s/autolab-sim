from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.native_plan_session import deliver_plan,execute_plan
from labenv.native_plan_campaign_audit import plan_matches_session


class Client:
    def __init__(self):self.commands=[];self.resets=0
    def reset(self):self.resets+=1
    def step(self,command):
        self.commands.append(deepcopy(command));last=command['action']=='accept_result'
        return dict(commands=self.commands),0,False,last,dict(terminal_evaluation={'status':'budget_exhausted'}) if last else {}


class PlanSessionTests(unittest.TestCase):
    def plan(self):
        return dict(schema_version='native-scientific-plan-1',commands=[dict(action='weigh'),dict(action='elastic_test',force_N=-50000),dict(action='accept_result')])
    def test_refusal_does_not_insert_repair_or_acceptance(self):
        plan=self.plan();original=deepcopy(plan);client=Client();result=deliver_plan(client,plan)
        self.assertEqual(client.commands,original['commands']);self.assertEqual(plan,original)
        self.assertEqual(client.resets,1);self.assertEqual(result['terminal_evaluation']['status'],'budget_exhausted')
    def test_audit_rejects_replacement_commands_and_looser_budget(self):
        plan=self.plan();physical=dict(command_budget=3,completed_episodes=[dict(requested_commands=deepcopy(plan['commands']))])
        self.assertTrue(plan_matches_session(plan,physical))
        physical['completed_episodes'][0]['requested_commands'].insert(0,dict(action='withdraw_support'))
        self.assertFalse(plan_matches_session(plan,physical))
        physical['completed_episodes'][0]['requested_commands']=deepcopy(plan['commands']);physical['command_budget']=20
        self.assertFalse(plan_matches_session(plan,physical))
    def test_malformed_plan_cannot_reset_or_start_physics(self):
        client=Client()
        with self.assertRaises(ValueError):deliver_plan(client,dict(schema_version='native-scientific-plan-1',commands=[dict(action='weigh')]))
        self.assertEqual(client.resets,0);self.assertEqual(client.commands,[])
    def test_empty_case_set_fails_before_creating_a_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cases=root/'cases.json';cases.write_text(json.dumps(dict(schema_version='native-physical-cases-1',split='evaluation',cases=[])))
            with self.assertRaisesRegex(ValueError,'1..16'):execute_plan(root/'output',self.plan(),cases)
            self.assertFalse((root/'output').exists())
