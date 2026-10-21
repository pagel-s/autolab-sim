from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from labenv.native_agent import NativeScientificAgent,command_menu


class FakeModel:
    def __init__(self,action):self.action=action;self.calls=[]
    def infer(self,messages,**settings):
        self.calls.append(dict(messages=deepcopy(messages),settings=deepcopy(settings)))
        if 'allowed_outputs' in settings:
            menu=json.loads(messages[1]['content'])['choices']
            index=next(int(i) for i,c in menu.items() if c['action']==self.action)
            text=json.dumps(dict(choice=index))
        else:text='This is the model-selected public explanation.'
        return dict(text=text,input_tokens=10,output_tokens=5,seconds=.01)


class NativeAgentTests(unittest.TestCase):
    def obs(self,world=0,revision=1):return dict(id=world,revision=revision,status='awaiting_action',observations=[],commands=[])
    def test_every_command_remains_selectable_and_unsafe_choices_are_not_repaired(self):
        for action in ('accept_result','withdraw_support','weigh'):
            with self.subTest(action=action),tempfile.TemporaryDirectory() as tmp:
                model=FakeModel(action);file=Path(tmp)/'agent.json';agent=NativeScientificAgent(model,'pinned',0,file)
                self.assertEqual(agent.act(self.obs()),dict(action=action))
                report=json.loads(file.read_text());self.assertEqual(report['cost']['calls'],2)
                self.assertEqual(report['cost']['input_tokens'],20);self.assertEqual(report['cost']['output_tokens'],10)
                self.assertEqual(report['decisions'][0]['explanation'],'This is the model-selected public explanation.')
                self.assertEqual(len(model.calls[1]['settings']['allowed_outputs']),8)
                self.assertEqual(len(model.calls),2)
    def test_rotating_numbering_preserves_all_actions_and_loads(self):
        sets=[{json.dumps(c,sort_keys=True) for c in command_menu(w,r)} for w,r in ((0,1),(1,1),(0,2))]
        self.assertEqual(sets[0],sets[1]);self.assertEqual(sets[0],sets[2])
        self.assertNotEqual(command_menu(0,1),command_menu(1,1))
        self.assertIn(json.dumps(dict(action='elastic_test',force_N=-50000),sort_keys=True),sets[0])
    def test_cross_world_stale_and_evaluator_inputs_rejected_before_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            model=FakeModel('weigh');agent=NativeScientificAgent(model,'pinned',0,Path(tmp)/'agent.json')
            for observation in (self.obs(1),dict(self.obs(),scientific_evaluation={'valid':True}),dict(self.obs(),id=False)):
                with self.assertRaises(ValueError):agent.act(observation)
            self.assertEqual(model.calls,[])
            agent.act(self.obs())
            with self.assertRaises(ValueError):agent.act(self.obs())
            self.assertEqual(len(model.calls),2)
    def test_failed_request_is_frozen_and_does_not_trigger_retry(self):
        class Failed:
            def infer(self,*args,**kwargs):raise OSError('declared server unavailable')
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'agent.json';agent=NativeScientificAgent(Failed(),'pinned',0,path)
            with self.assertRaises(OSError):agent.act(self.obs())
            data=json.loads(path.read_text());row=data['decisions'][0]
            self.assertEqual(row['status'],'failed');self.assertEqual(len(row['calls']),1)
            self.assertEqual(row['calls'][0]['status'],'failed');self.assertTrue(row['calls'][0]['messages'])
            self.assertIsNone(data['cost']['input_tokens'])
    def test_worlds_have_independent_contexts_and_declared_call_budgets(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=NativeScientificAgent(FakeModel('weigh'),'pinned',0,Path(tmp)/'a.json',max_actions=1)
            b=NativeScientificAgent(FakeModel('inspect_support'),'pinned',1,Path(tmp)/'b.json')
            a.act(self.obs());b.act(self.obs(1))
            with self.assertRaises(ValueError):a.act(self.obs(revision=2))
            self.assertEqual(b.trace[0]['observation']['commands'],[])
            self.assertEqual(b.trace[0]['command']['action'],'inspect_support')
