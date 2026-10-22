from copy import deepcopy
import unittest

from labenv.native_placement import validate_placement_cases,displaced_position,recenter_steps
from labenv.native_scientific_plan import compile_plan,public_rehearsal_evidence
from labenv.native_control_audit import contains_private_fields


class NativePlacementTests(unittest.TestCase):
    def test_public_action_cannot_inject_poses_and_invalidates_only_after_motion_starts(self):
        action=dict(action='recenter_on_balance')
        self.assertEqual(compile_plan(dict(schema_version='native-scientific-plan-1',commands=[action,dict(action='accept_result')]))[0]['kind'],'recenter')
        with self.assertRaises(ValueError):compile_plan(dict(schema_version='native-scientific-plan-1',commands=[dict(action,target_m=[0,0,0]),dict(action='accept_result')]))
        events=[dict(outcome='mass',step=1,mass_kg=.003,revision=0),dict(action='recenter',step=2)]
        def public():return public_rehearsal_evidence(dict(control_protocol_version=2,worlds=[dict(id=0,events=events)]))['worlds'][0]['observations']
        self.assertTrue(public()[-1]['mass_current'])
        events.append(dict(outcome='loading_recovery_started',step=3,revision=1,sample_position_m=[2.371,3.2,.63]))
        result=public();self.assertFalse(result[-1]['mass_current']);self.assertFalse(result[-1]['assay_current']);self.assertEqual(result[-1]['support_revision'],1)
        self.assertFalse(contains_private_fields(result));self.assertTrue(contains_private_fields(dict(placement_offset_x_m=.021)))
    def test_frozen_cases_reject_unbounded_or_duplicate_perturbations(self):
        cases=dict(schema_version='native-placement-cases-1',split='development',cases=[
            dict(id='clear',placement_offset_x_m=0.),dict(id='overhang',placement_offset_x_m=.021)])
        validate_placement_cases(cases,2)
        for value in (True,float('nan'),-.001,.025):
            changed=deepcopy(cases);changed['cases'][1]['placement_offset_x_m']=value
            with self.assertRaises(ValueError):validate_placement_cases(changed,2)
        changed=deepcopy(cases);changed['cases'][1]['id']='clear'
        with self.assertRaises(ValueError):validate_placement_cases(changed,2)

    def test_regrasp_uses_observed_pose_and_keeps_physical_custody_checks(self):
        nominal=[2.35,3.2,.63];observed=displaced_position(nominal,.021)
        original=deepcopy(observed);steps=recenter_steps(observed,nominal)
        self.assertEqual(observed,original);self.assertEqual(nominal,[2.35,3.2,.63])
        self.assertAlmostEqual(steps[2]['target_m'][0],observed[0])
        self.assertAlmostEqual(steps[3]['target_m'][2],observed[2]+.021)
        self.assertEqual(steps[5]['kind'],'check_grasp')
        self.assertEqual(steps[7]['kind'],'check_lift')
        self.assertEqual(steps[-1],dict(kind='deposit',station='measurement'))
        self.assertAlmostEqual(steps[8]['target_m'][0],nominal[0])
        self.assertTrue(all(step['kind'] in ('feet','fingers','tcp','check_grasp','check_lift','deposit') for step in steps))

    def test_fallen_or_distant_specimen_is_refused_without_pose_repair(self):
        nominal=[2.35,3.2,.63]
        for observed in ([2.40,3.2,.63],[2.35,3.2,.60],[float('nan'),3.2,.63]):
            with self.assertRaises(ValueError):recenter_steps(observed,nominal)
