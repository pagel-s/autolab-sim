"""Reject cross-world mutations and fake control coverage in native evidence."""
from copy import deepcopy
import unittest

from integrations.arena.furnished_manager_audit import assess
from integrations.arena.furnished_manager_audit_v2 import assess as assess_grounded


def evidence():
    names = ['leftJoint', 'rightJoint', *(f'panda_joint{i}' for i in range(1, 8)),
             'panda_finger_joint1', 'panda_finger_joint2']
    pose = [[0., 0., .18, 1., 0., 0., 0.], [0., 0., .18, 1., 0., 0., 0.]]
    state = dict(physics_step=0, robot_pose=deepcopy(pose), robot_velocity=[[0.] * 6 for _ in range(2)],
                 joints=[[0.] * 11 for _ in range(2)], joint_velocity=[[0.] * 11 for _ in range(2)],
                 sample_pose=deepcopy(pose), sample_velocity=[[0.] * 6 for _ in range(2)],
                 support_pose=deepcopy(pose), revision=[0, 0], reading_revision=[0, -1], mass=[.003, None],
                 accepted=[True, False])
    first = deepcopy(state)
    first['action'] = [[0., *([.5] * 11)] for _ in range(2)]
    last = deepcopy(first)
    last['physics_step'] = 4
    for world in range(2):
        last['robot_pose'][world][0] = .02
        last['joints'][world] = [.1] * 11
    after = deepcopy(state)
    after['support_pose'][0][2] -= .03
    after['revision'][0] += 1
    after['accepted'][0] = False
    reset_before = deepcopy(after)
    reset_before['mass'] = [.008, .008]
    reset_before['reading_revision'] = [1, 0]
    reset_after = deepcopy(reset_before)
    reset_after['revision'][0] = 0
    reset_after['reading_revision'][0] = -1
    reset_after['mass'][0] = None
    reset_after['support_pose'][0] = deepcopy(pose[0])
    return dict(num_envs=2, frames=[first, last], joint_names=names,
                environment_class='IsaacLabArenaManagerBasedRLEnv', articulation_instances=2,
                action_terms=['instrument', 'wheels', 'arm', 'gripper'], action_dim=12,
                intervention_before=state, intervention_after=after, target_world=0,
                reset_before=reset_before, reset_after=reset_after, reset_env_ids=[0],
                selected_default_state={field: deepcopy(reset_after[field][0]) for field in
                                        ('robot_pose', 'sample_pose', 'support_pose', 'joints', 'robot_velocity', 'sample_velocity')})


class FurnishedNativeAuditTests(unittest.TestCase):
    def test_bounded_qualification_never_expands_to_full_workflow_or_safety(self):
        result = assess(evidence())
        self.assertTrue(result['bounded_native_controls_qualified'])
        self.assertFalse(result['complete_mobile_workflow_qualified'])
        self.assertFalse(result['learned_control_qualified'])
        self.assertFalse(result['collision_safety_qualified'])

    def test_detects_other_world_teleport_during_selected_reset(self):
        record = evidence()
        record['reset_after']['robot_pose'][1][0] = .001
        self.assertFalse(assess(record)['checks']['other_world_physical_state_unchanged_by_reset'])

    def test_detects_other_world_lineage_cleared_by_selected_reset(self):
        record = evidence()
        record['reset_after']['mass'][1] = None
        record['reset_after']['reading_revision'][1] = -1
        self.assertFalse(assess(record)['checks']['other_world_lineage_unchanged_by_reset'])

    def test_rejects_arm_only_motion_as_complete_motor_group_coverage(self):
        record = evidence()
        for world in range(2):
            record['frames'][1]['joints'][world][-2:] = [0., 0.]
        result = assess(record)
        self.assertTrue(result['checks']['arm_motion_each_world'])
        self.assertFalse(result['checks']['gripper_motion_each_world'])
        self.assertFalse(result['bounded_native_controls_qualified'])

    def test_intervention_must_invalidate_previously_accepted_reading(self):
        record = evidence()
        record['intervention_after']['accepted'][0] = True
        self.assertFalse(assess(record)['checks']['selected_reading_invalidated'])

    def test_selected_command_cannot_move_neighbor_support(self):
        record = evidence()
        record['intervention_after']['support_pose'][1][2] -= .03
        self.assertFalse(assess(record)['checks']['other_supports_unchanged_by_command'])

    def test_grounded_v2_rejects_actual_freefall_failure_even_with_control_motion(self):
        record = evidence()
        self.assertTrue(assess_grounded(record)['bounded_native_controls_qualified'])
        for frame in record['frames']:
            for pose in frame['robot_pose']:
                pose[2] = -44.96107864379883
        result = assess_grounded(record)
        self.assertFalse(result['checks']['chassis_physically_grounded_every_sample'])
        self.assertFalse(result['bounded_native_controls_qualified'])


if __name__ == '__main__':
    unittest.main()
