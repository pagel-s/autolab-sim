from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.native_placement_agent import NativePlacementVisualAgent,placement_command_menu,placement_observation
from labenv.native_control_audit import contains_private_fields


class PlacementAgentTests(unittest.TestCase):
    def test_placement_agent_can_persist_its_distinct_menu_and_projection_contract(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'agent.json'
            agent=NativePlacementVisualAgent(None,'pinned',0,path,camera_endpoint='http://127.0.0.1:1')
            agent.save();report=json.loads(path.read_text())
            self.assertEqual(report['agent_kind'],'native_placement_visual')
            self.assertIn('nine',report['syntax_assistance'])
            self.assertEqual(report['decisions'],[])
    def test_first_public_placement_context_has_no_case_specific_pose_or_deposit_proxy(self):
        public=dict(id=0,revision=1,status='awaiting_action',commands=[],observations=[
            dict(type='episode',epoch=0,command_budget=12),
            dict(type='deposit',station='measurement',error_m=.0001,support_force_N=.08),
            dict(type='instrument_state',mass_current=False,assay_current=False,support_revision=0)])
        other=deepcopy(public);other['observations'].pop(1)
        self.assertEqual(placement_observation(public),placement_observation(other))
        self.assertEqual(len(public['observations']),3)
    def test_later_projection_keeps_actual_measurements_but_removes_exact_position(self):
        public=dict(observations=[dict(type='balance',mass_kg=.0025,quality=dict(sample_position_m=[2.371,3.2,.63],force_span_fraction=.01)),
            dict(type='command_result',status='refused',reason='loaded_released_specimen_required')])
        projected=placement_observation(public)
        self.assertEqual(projected['observations'][0]['mass_kg'],.0025)
        self.assertEqual(projected['observations'][0]['quality'],dict(force_span_fraction=.01))
        self.assertNotIn('sample_position_m',str(projected));self.assertFalse(contains_private_fields(projected))
        self.assertIn('sample_position_m',public['observations'][0]['quality'])
    def test_no_recovery_mask_or_unsafe_load_removal(self):
        first=placement_command_menu(0,1);second=placement_command_menu(1,1)
        self.assertEqual(len(first),9);self.assertNotEqual(first,second)
        for action in ('accept_result','recenter_on_balance','weigh','inspect_support','withdraw_support'):
            self.assertIn(dict(action=action),first)
        self.assertIn(dict(action='elastic_test',force_N=-50000),first)
        self.assertEqual({str(x) for x in first},{str(x) for x in second})
