"""Exercise exact action methods without claiming a launched native manager.

Only the unchanged method AST is loaded because importing the SDK action class
requires a live Kit application. Real Torch CPU buffers exercise consumption and
reset retention; no mocked number is presented as a physical observation.
"""
import ast
from pathlib import Path
from types import SimpleNamespace
import unittest
import torch
from labenv.native_source_skill_protocol_v1 import SKILLS


def action_method(name):
    path=Path(__file__).resolve().parents[1]/'integrations/arena/furnished_source_workflow_v1.py'
    tree=ast.parse(path.read_text())
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef)and n.name=='SourceWorkflowAction')
    function=next(n for n in cls.body if isinstance(n,ast.FunctionDef)and n.name==name)
    namespace={'torch':torch,'SKILLS':SKILLS}
    exec(compile(ast.Module(body=[function],type_ignores=[]),str(path),'exec'),namespace)
    return namespace[name]


class SourceActionEvidenceTests(unittest.TestCase):
    def fixture(self,code,*,ready=False,awaiting=False):
        report=dict(scientific_actions=[],native_source_action_buffers=[])
        states=[dict(epoch=2,ready=ready,awaiting_action=awaiting)]
        workflow=SimpleNamespace(states=states,report=report,apply_count=0)
        def request(world,value):
            if value:
                report['scientific_actions'].append(dict(world=world,epoch=states[world]['epoch'],code=value,step=80))
        def apply():workflow.apply_count+=1
        workflow.request,workflow.apply=request,apply
        env=SimpleNamespace(_sim_step_counter=81,furnished_workflow=workflow)
        action=SimpleNamespace(_env=env,_raw=torch.tensor([[float(code)]]),
            _processed=torch.tensor([[float(code)]]),pending=True,explicit=True)
        return action,workflow

    def test_consumed_terminal_buffer_survives_native_reset_without_duplicate_request(self):
        action,workflow=self.fixture(9,awaiting=True)
        apply=action_method('apply_actions');apply(action)
        self.assertFalse(action.pending)
        self.assertEqual(workflow.report['native_source_action_buffers'],[dict(
            step=80,sdk_step=81,world=0,epoch=2,code=9,raw_actions=[[9.]],processed_actions=[[9.]],
            scientific_action_start=0,scientific_action_end=1)])
        # Native reset clears live action buffers and advances the state epoch.
        action._raw.zero_();action._processed.zero_();workflow.states[0]['epoch']=3
        apply(action)
        self.assertEqual(len(workflow.report['scientific_actions']),1)
        self.assertEqual(workflow.report['native_source_action_buffers'][0]['raw_actions'],[[9.]])
        self.assertEqual(workflow.report['native_source_action_buffers'][0]['epoch'],2)
        self.assertEqual(workflow.apply_count,2)

    def test_boundary_idle_is_retained_and_motor_integration_idle_does_not_inflate_choices(self):
        for boundary in (False,True):
            action,workflow=self.fixture(0,awaiting=boundary)
            action_method('apply_actions')(action)
            self.assertEqual(workflow.report['scientific_actions'],[])
            self.assertEqual(len(workflow.report['native_source_action_buffers']),int(boundary))
            if boundary:
                row=workflow.report['native_source_action_buffers'][0]
                self.assertEqual(row['scientific_action_start'],row['scientific_action_end'])

    def test_invalid_native_action_buffers_are_not_delivered(self):
        process=action_method('process_actions')
        action,_=self.fixture(0)
        for values in ([[float('nan')]],[[float('inf')]],[[True,False]],[[1.5]],[[-1.]],[[10.]]):
            with self.subTest(values=values),self.assertRaises(ValueError):
                process(action,torch.tensor(values,dtype=torch.float32))
        for value in range(10):
            process(action,torch.tensor([[float(value)]]))
            self.assertEqual(action._raw.item(),value)


if __name__=='__main__':unittest.main()
