"""Public harness constraints; no claim of physical qualification."""
import unittest
from pathlib import Path
from labenv import LabEnvironment, load_scenario
from labenv.symbolic_backend import SymbolicBackend
from labenv.public_affordances import available_actions
from labenv.robot_cell_console import RobotCellConsole
ROOT=Path(__file__).resolve().parents[1]

class PublicAffordanceTests(unittest.TestCase):
    def environment(self, domain='materials', fault='nominal'):
        env=LabEnvironment(load_scenario(ROOT/f'configs/{domain}.multi.environment.json'), SymbolicBackend())
        env.reset(seed=301,options={'fault':fault})
        return env

    def test_identity_gripper_and_workflow_constraints(self):
        for domain, destination in [('materials','balance'),('biology','incubator')]:
            env=self.environment(domain)
            menu=lambda:available_actions(env.observe())
            pick={'action':'pick','sample':'sample-0'}
            self.assertNotIn(pick,menu())
            env.step({'action':'inspect','sample':'sample-0'})
            self.assertIn(pick,menu())
            env.step(pick)
            self.assertFalse(any(a['action']=='pick' for a in menu()))
            placements=[a['destination'] for a in menu() if a['action']=='place']
            self.assertIn(destination,placements)
            self.assertNotIn('tested_rack',placements)
            self.assertIn({'action':'stop'},menu())

    def test_rejected_placement_does_not_unlock_measurement(self):
        env=self.environment(fault='misaligned_load')
        for action in [{'action':'inspect','sample':'sample-0'},
                       {'action':'pick','sample':'sample-0'},
                       {'action':'place','sample':'sample-0','destination':'balance'}]:
            env.step(action)
        menu=available_actions(env.observe())
        self.assertFalse(any(a['action']=='start_job' for a in menu))
        self.assertIn({'action':'pick','sample':'sample-0'},menu)

    def test_single_gripper_does_not_pick_for_an_occupied_destination(self):
        env=self.environment()
        for action in [
            {'action':'inspect','sample':'sample-0'},
            {'action':'inspect','sample':'sample-1'},
            {'action':'pick','sample':'sample-0'},
            {'action':'place','sample':'sample-0','destination':'balance'},
            {'action':'start_job','sample':'sample-0','step':'weigh','device':'balance'},
        ]:
            env.step(action)
        self.assertNotIn({'action':'pick','sample':'sample-1'},available_actions(env.observe()))
        job=next(iter(env.observe()['jobs']))
        env.step({'action':'await_job','job':job})
        env.step({'action':'read_result','job':job})
        self.assertIn({'action':'pick','sample':'sample-0'},available_actions(env.observe()))

    def test_workflow_mask_keeps_verified_sample_loaded_for_pending_measurement(self):
        env=self.environment()
        for action in [
            {'action':'inspect','sample':'sample-0'},
            {'action':'pick','sample':'sample-0'},
            {'action':'place','sample':'sample-0','destination':'balance'},
        ]:
            env.step(action)
        menu=available_actions(env.observe())
        self.assertNotIn({'action':'pick','sample':'sample-0'},menu)
        self.assertIn({'action':'start_job','sample':'sample-0','step':'weigh','device':'balance'},menu)

    def test_console_reset_preserves_real_backend_selection(self):
        env=self.environment()
        console=RobotCellConsole(env,301)
        console.action({'action':'inspect','sample':'sample-0'})
        self.assertEqual(len(console.state()['trace']),1)
        state=console.reset()
        self.assertEqual(state['trace'],[])
        self.assertFalse(state['observation']['samples'][0]['identity_verified'])
