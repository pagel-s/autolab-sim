"""Independent finite-evidence audit of native furnished-room controls and resets.

This does not certify a complete laboratory workflow, learned control, empirical
instrument fidelity, collision safety, or useful scientific-agent decisions.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path


def _maximum_difference(left, right):
    if isinstance(left, list) and isinstance(right, list):
        if len(left) != len(right):
            raise ValueError('Different state shapes')
        return max((_maximum_difference(a, b) for a, b in zip(left, right)), default=0.)
    if left is None or right is None:
        return 0. if left is right else float('inf')
    return abs(float(left) - float(right))


def assess(record):
    """Recompute evidence checks without trusting producer pass/fail fields."""
    n = record['num_envs']
    if type(n) is not int or not 2 <= n <= 16:
        raise ValueError('Expected two to sixteen independent worlds')
    frames = record['frames']
    names = record['joint_names']
    if not frames or len(set(names)) != len(names):
        raise ValueError('Actual frames and distinct runtime joint names required')
    groups = {
        'wheels': [i for i, name in enumerate(names) if name in ('leftJoint', 'rightJoint')],
        'arm': [i for i, name in enumerate(names) if name.startswith('panda_joint')],
        'gripper': [i for i, name in enumerate(names) if name.startswith('panda_finger_joint')],
    }
    checks = {}
    checks['native_manager_environment'] = record['environment_class'] == 'IsaacLabArenaManagerBasedRLEnv'
    checks['actual_articulations_per_world'] = record['articulation_instances'] == n
    checks['all_control_groups_registered'] = set(record['action_terms']) == {'instrument', 'wheels', 'arm', 'gripper'}
    checks['twelve_control_dimensions'] = record['action_dim'] == 12
    checks['actual_joint_groups_identified'] = [len(groups[k]) for k in ('wheels', 'arm', 'gripper')] == [2, 7, 2]
    expected_shapes = all(
        len(frame['robot_pose']) == n and len(frame['joints']) == n
        and all(len(p) == 7 for p in frame['robot_pose'])
        and all(len(q) == len(names) for q in frame['joints'])
        and len(frame['action']) == n and all(len(a) == 12 for a in frame['action'])
        for frame in frames
    )
    checks['actual_frame_shapes'] = expected_shapes
    checks['finite_motion_evidence'] = all(
        math.isfinite(value)
        for frame in frames for field in ('robot_pose', 'joints', 'action')
        for row in frame[field] for value in row
    )
    checks['chassis_physically_grounded_every_sample'] = all(.12 < pose[2] < .25 for frame in frames for pose in frame['robot_pose'])
    checks['monotonic_physics_steps'] = all(b['physics_step'] > a['physics_step'] for a, b in zip(frames, frames[1:]))
    initial = frames[0]
    displacement = [max(math.dist(frame['robot_pose'][w][:2], initial['robot_pose'][w][:2]) for frame in frames) for w in range(n)]
    motion = {group: [max(abs(frame['joints'][w][j] - initial['joints'][w][j]) for frame in frames for j in indices)
                      if indices else 0. for w in range(n)] for group, indices in groups.items()}
    checks['wheel_driven_translation_each_world'] = all(.005 < d < .3 for d in displacement)
    for group, minimum in (('wheels', .01), ('arm', .001), ('gripper', .001)):
        checks[group + '_motion_each_world'] = all(d > minimum for d in motion[group])
    checks['explicit_motor_commands_each_world'] = all(
        any(any(abs(row[j]) > 0 for j in range(1, 12)) for frame in frames for row in [frame['action'][w]])
        for w in range(n)
    )
    before, after = record['intervention_before'], record['intervention_after']
    target = record['target_world']
    checks['selected_world_in_range'] = type(target) is int and 0 <= target < n
    checks['selected_support_really_withdrawn'] = before['support_pose'][target][2] - after['support_pose'][target][2] > .025
    checks['other_supports_unchanged_by_command'] = all(
        _maximum_difference(before['support_pose'][w], after['support_pose'][w]) < 1e-6 for w in range(n) if w != target
    )
    checks['selected_reading_invalidated'] = (
        before['accepted'][target] is True and after['accepted'][target] is False
        and before['reading_revision'][target] == before['revision'][target]
        and after['revision'][target] == before['revision'][target] + 1
        and after['reading_revision'][target] != after['revision'][target]
    )
    checks['other_reading_lineage_preserved_by_command'] = all(
        before[field][w] == after[field][w]
        for field in ('revision', 'reading_revision', 'mass', 'accepted') for w in range(n) if w != target
    )
    before, after = record['reset_before'], record['reset_after']
    checks['only_selected_reset_returned'] = record['reset_env_ids'] == [target]
    checks['reset_does_not_advance_physics'] = before['physics_step'] == after['physics_step']
    checks['other_world_physical_state_unchanged_by_reset'] = all(
        _maximum_difference(before[field][w], after[field][w]) < 1e-6
        for field in ('robot_pose', 'robot_velocity', 'joints', 'joint_velocity', 'sample_pose', 'sample_velocity', 'support_pose')
        for w in range(n) if w != target
    )
    checks['other_world_lineage_unchanged_by_reset'] = all(
        before[field][w] == after[field][w]
        for field in ('revision', 'reading_revision', 'mass', 'accepted') for w in range(n) if w != target
    )
    checks['neighbor_current_reading_present_before_reset'] = any(
        before['reading_revision'][w] == before['revision'][w] and before['mass'][w] is not None
        for w in range(n) if w != target
    )
    checks['selected_lineage_reset'] = (
        after['revision'][target] == 0 and after['reading_revision'][target] == -1
        and after['mass'][target] is None and after['accepted'][target] is False
    )
    defaults = record['selected_default_state']
    checks['selected_physical_defaults_restored'] = all(
        _maximum_difference(after[field][target], value) < 1e-5 for field, value in defaults.items()
    )
    return dict(
        status='passed' if all(checks.values()) else 'failed_checks',
        bounded_native_controls_qualified=all(checks.values()), checks=checks,
        maximum_translation_m_per_world=displacement, maximum_joint_change_per_group=motion,
        complete_mobile_workflow_qualified=False, learned_control_qualified=False,
        collision_safety_qualified=False, empirical_instrument_fidelity_qualified=False,
    )


def audit(folder, root):
    folder, root = Path(folder).resolve(), Path(root).resolve()
    admission = json.loads((folder / 'admission.json').read_text())
    record = json.loads((folder / 'evidence.json').read_text())
    result = assess(record)
    owner = json.loads((folder / 'worker/owner.json').read_text())
    receipt = owner.get('status') == 'exited' and owner.get('returncode') == 0 and owner.get('termination_signal') is None and owner.get('interruption_signal') is None
    sources = all(
        hashlib.sha256(path.read_bytes()).hexdigest() == digest
        for name, digest in admission['source_sha256'].items()
        for path in (root / name, folder / 'sources' / name)
    )
    inputs = all(hashlib.sha256((folder / name).read_bytes()).hexdigest() == digest for name, digest in admission['frozen_input_sha256'].items())
    result['checks'].update(terminal_owned_worker_receipt=receipt, current_and_copied_sources_match=sources, frozen_inputs_match=inputs,
                            predeclared_world_count=record['num_envs'] == admission['num_envs'])
    result['bounded_native_controls_qualified'] = all(result['checks'].values())
    result['status'] = 'passed' if result['bounded_native_controls_qualified'] else 'failed_checks'
    result['evidence_sha256'] = hashlib.sha256((folder / 'evidence.json').read_bytes()).hexdigest()
    result['scope'] = __doc__
    return result
