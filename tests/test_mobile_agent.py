"""Safety-relevant command recording and budget boundaries without a simulator."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from labenv.mobile_agent import MobileAgent,ROOT

class FakeVideo:
    seconds=0.
    label=''

class MobileCommandTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory(dir=ROOT/'reports')
        self.output=Path(self.directory.name)
        self.mock=patch('labenv.mobile_agent.RemoteTextModel').start().return_value
        self.video=FakeVideo()
    def tearDown(self):
        patch.stopall();self.directory.cleanup()
    def agent(self,budget=3):
        return MobileAgent('http://unused/v1','test','test-revision',self.output,self.video,lambda:dict(physics_steps=10),budget)
    def test_inspection_is_recorded_without_advancing_to_navigation(self):
        self.mock.infer.side_effect=[dict(text='{"choice": 1}'),dict(text='{"choice": 0}')]
        agent=self.agent();command=agent.choose([dict(action='navigate',waypoint=2)])
        self.assertEqual(command,dict(action='navigate',waypoint=2))
        self.assertEqual(len(agent.trace),1);self.assertEqual(agent.trace[0]['action'],'inspect')
        with self.assertRaises(RuntimeError):agent.choose([dict(action='navigate',waypoint=1)])
        agent.finish(dict(outcome='accepted'));agent.close(dict(status='passed'))
        result=json.loads((self.output/'results.json').read_text())
        self.assertTrue(result['episodes'][0]['score']['operational_success'])
        self.assertIsNone(result['episodes'][0]['score']['scientifically_valid'])
    def test_repeated_inspection_exhausts_budget_without_motion(self):
        self.mock.infer.return_value=dict(text='{"choice": 1}')
        agent=self.agent(budget=1)
        with self.assertRaisesRegex(RuntimeError,'budget'):agent.choose([dict(action='navigate',waypoint=2)])
        agent.close(dict(status='failed',error='budget'))
        self.assertEqual([t['action'] for t in agent.trace],['inspect'])
        self.assertEqual(len(agent.calls),1)
    def test_physical_failure_cannot_be_reported_as_scientific_success(self):
        agent=MobileAgent('http://unused/v1','test','test-revision',self.output,self.video,lambda:dict(physics_steps=10),scientific=True)
        agent.close(dict(status='failed',error='final docking check failed',scientific_process=dict(scientifically_valid=True)))
        result=json.loads((self.output/'results.json').read_text())
        self.assertFalse(result['episodes'][0]['score']['scientifically_valid'])
        self.assertFalse(result['episodes'][0]['score']['operational_success'])
    def test_extra_command_fields_are_not_accepted(self):
        self.mock.infer.return_value=dict(text='{"choice": 0,"action":"teleport"}')
        agent=self.agent()
        with self.assertRaises(ValueError):agent.choose([dict(action='navigate',waypoint=2)])
        self.assertIsNone(agent.pending)

if __name__=='__main__':unittest.main()
