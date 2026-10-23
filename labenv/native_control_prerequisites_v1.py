"""Typed, copied and hash-bound prerequisites for the first full native workflow.

These are the bounded four-world controls/reset qualifications, not evidence of
a complete mobile laboratory, learned manipulation or empirical device fidelity.
"""
import hashlib
import json
import math
from pathlib import Path


CONTROL_CHECKS = {
    'native_manager_environment', 'actual_articulations', 'all_control_groups_registered',
    'actual_wheel_motion_all_worlds', 'actual_joint_motion', 'two_episodes_per_world',
    'robot_grounded_every_sample', 'scientifically_valid_balance_episodes', 'own_world_resets',
    'actual_selected_scientific_lineage_cleared', 'unrelated_scientific_lineage_preserved',
    'accepted_actual_reading_exercised_before_reset', 'scientific_reset_does_not_advance_physics'}
ISOLATION_CHECKS = {
    'native_manager_environment', 'actual_articulations_per_world', 'all_control_groups_registered',
    'twelve_control_dimensions', 'actual_joint_groups_identified', 'actual_frame_shapes',
    'finite_motion_evidence', 'chassis_physically_grounded_every_sample', 'monotonic_physics_steps',
    'wheel_driven_translation_each_world', 'wheels_motion_each_world', 'arm_motion_each_world',
    'gripper_motion_each_world', 'explicit_motor_commands_each_world', 'selected_world_in_range',
    'selected_support_really_withdrawn', 'other_supports_unchanged_by_command',
    'selected_reading_invalidated', 'other_reading_lineage_preserved_by_command',
    'only_selected_reset_returned', 'reset_does_not_advance_physics',
    'other_world_physical_state_unchanged_by_reset', 'other_world_lineage_unchanged_by_reset',
    'neighbor_current_reading_present_before_reset', 'selected_lineage_reset',
    'selected_physical_defaults_restored', 'terminal_owned_worker_receipt',
    'current_and_copied_sources_match', 'frozen_inputs_match', 'predeclared_world_count'}


def receipt_kind(qualification):
    if qualification.get('status') != 'passed':
        raise ValueError('A bounded native prerequisite did not pass')
    if qualification.get('complete_mobile_workflow_qualified') is not False:
        raise ValueError('Bounded controls are not a complete mobile-workflow qualification')
    checks = qualification.get('checks')
    if not isinstance(checks, dict) or not checks or any(value is not True for value in checks.values()):
        raise ValueError('Every specific native control gate must actually pass')
    if set(checks) == CONTROL_CHECKS:
        if (qualification.get('num_envs') != 4
                or qualification.get('environment_class') != 'IsaacLabArenaManagerBasedRLEnv'
                or set(qualification.get('action_terms', [])) != {'instrument', 'wheels', 'arm', 'gripper'}
                or qualification.get('action_dim') != 12
                or qualification.get('metrics') != dict(num_episodes=8, success_rate=1.)
                or qualification.get('episodes_started_per_world') != [2] * 4):
            raise ValueError('Repeated real native controls were not qualified in four worlds')
        return 'controls'
    if set(checks) == ISOLATION_CHECKS and qualification.get('bounded_native_controls_qualified') is True:
        return 'isolation'
    raise ValueError('An arbitrary passed JSON is not a native controls prerequisite')


def _hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _normal_raw_checks(qualification, frames):
    if len(frames) < 2 or any(len(frame['odometry']) != 4 or len(frame['joints']) != 4 for frame in frames):
        raise ValueError('Actual four-world bounded control frames are missing')
    if not all(len(pose) == 7 and all(type(v) in (int, float) and math.isfinite(v) for v in pose)
               and .12 < pose[2] < .25 for frame in frames for pose in frame['odometry']):
        raise ValueError('Native control evidence contains nonfinite poses or a falling chassis')
    if not all(all(type(v) in (int, float) and math.isfinite(v) for v in joints) for frame in frames for joints in frame['joints']):
        raise ValueError('Native control joint evidence is nonfinite')
    displacement = [max(math.dist(frame['odometry'][world][:2], frames[0]['odometry'][world][:2]) for frame in frames) for world in range(4)]
    motion = max(abs(value - frames[0]['joints'][world][joint]) for frame in frames for world in range(4) for joint, value in enumerate(frame['joints'][world]))
    if (not all(value > .005 for value in displacement) or motion <= .001
            or any(not math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12) for a, b in zip(displacement, qualification['maximum_displacement_m_per_world']))
            or not math.isclose(motion, qualification['maximum_joint_change_rad'], rel_tol=1e-12, abs_tol=1e-12)
            or min(p[2] for frame in frames for p in frame['odometry']) != qualification['minimum_chassis_height_m']):
        raise ValueError('Raw native movement differs from the qualified motion summary')
    rows = qualification['scientific_reset_lineage']
    if (not rows or not any(row['other_worlds'] for row in rows)
            or [row['worlds'] for row in rows] != qualification['reset_events']
            or any(sum(world in row['worlds'] for row in rows) != 2 for world in range(4))):
        raise ValueError('Actual repeated native episode/reset identity is missing')
    if not any(row['before']['accepted'][world] is True and row['before']['mass'][world] is not None
               for row in rows for world in row['worlds']):
        raise ValueError('No actual accepted reading was exercised before a selected reset')
    for row in rows:
        if (len(set(row['worlds'])) != len(row['worlds']) or len(set(row['other_worlds'])) != len(row['other_worlds'])
                or set(row['worlds']) & set(row['other_worlds'])
                or set(row['worlds']) | set(row['other_worlds']) != set(range(4))):
            raise ValueError('Native reset does not partition selected and neighboring worlds')
        if row['physics_step_before'] != row['physics_step_after']:
            raise ValueError('Native scientific reset advanced physics')
        for world in row['worlds']:
            if (row['after']['revision'][world] != 0 or row['after']['reading_revision'][world] != -1
                    or row['after']['mass'][world] is not None or row['after']['accepted'][world] is not False):
                raise ValueError('Selected native scientific lineage survived reset')
        if any(row['before'][field][world] != row['after'][field][world]
               for field in row['before'] for world in row['other_worlds']):
            raise ValueError('A native reset changed neighboring scientific lineage')


def _inspect(root, qualification_path):
    root, qualification_path = Path(root).resolve(), Path(qualification_path).resolve()
    qualification_path.relative_to(root / 'reports')
    folder = qualification_path.parent
    if qualification_path.name != 'qualification.json':
        raise ValueError('Exact owned native qualification receipt required')
    qualification = json.loads(qualification_path.read_bytes())
    kind = receipt_kind(qualification)
    admission = json.loads((folder / 'admission.json').read_bytes())
    worker = json.loads((folder / 'worker' / 'owner.json').read_bytes())
    entry = 'qualify_furnished_manager_v3.py' if kind == 'controls' else 'qualify_furnished_manager_isolation_v3.py'
    expected = [str(root / 'vendor/IsaacLab-Arena/.venv/bin/python'), '-X', 'faulthandler', '-u',
        str(root / 'integrations/arena' / entry), '--worker', '--output', str(folder), '--num-envs', '4']
    if (admission.get('num_envs') != 4 or worker.get('status') != 'exited' or worker.get('returncode') != 0
            or worker.get('termination_signal') or worker.get('interruption_signal') or worker.get('command') != expected
            or type(worker.get('owned_pid')) is not int or worker['owned_pid'] <= 0
            or type(worker.get('owned_start_ticks')) is not int or worker['owned_start_ticks'] <= 0
            or worker.get('stopped') is not True):
        raise ValueError('Native prerequisite lacks its exact completed owned worker identity')
    sources = admission.get('source_sha256', {})
    required = {'integrations/arena/' + entry, 'integrations/arena/furnished_manager_v3.py'}
    if not required <= set(sources):
        raise ValueError('Native prerequisite did not bind the qualified v3 control implementation')
    direct = {
        'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/world-0/native-room.usdc': 'source-room.usdc',
        'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/world-0/station-network.json': 'network.json',
        'configs/facilities/native-mobile-backend.json': 'backend.json'}
    paths = {qualification_path, folder / 'admission.json', folder / 'worker/owner.json', folder / 'manager-room.usdc',
             folder / 'source-room.usdc', folder / 'network.json', folder / 'backend.json'}
    for name, sha in sources.items():
        if not isinstance(name, str) or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('A native prerequisite source key is not a canonical retained relative path')
        current = (root / name).resolve()
        current.relative_to(root)
        direct_copy = name in direct and kind == 'controls'
        boundary = folder if direct_copy else folder / 'sources'
        copied = (folder / direct[name] if direct_copy else folder / 'sources' / name).resolve()
        copied.relative_to(boundary)
        if _hash(current) != sha or _hash(copied) != sha:
            raise ValueError('A native prerequisite source or input changed:' + name)
        paths.update((current, copied))
    for name, sha in admission.get('frozen_input_sha256', {}).items():
        if not isinstance(name, str) or Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('A native prerequisite input key is not canonical and relative')
        path = (folder / name).resolve()
        path.relative_to(folder)
        if _hash(path) != sha:
            raise ValueError('A bounded native frozen input changed')
        paths.add(path)
    if kind == 'isolation':
        from integrations.arena.furnished_manager_audit_v2 import audit
        reassessed = audit(folder, root)
        if reassessed != qualification:
            raise ValueError('Independent native isolation assessment differs from its saved receipt')
        paths.add(folder / 'evidence.json')
    else:
        path = folder / 'trajectories.json'
        _normal_raw_checks(qualification, json.loads(path.read_bytes()))
        if _hash(folder / 'manager-room.usdc') != qualification['scene_template_sha256']:
            raise ValueError('Qualified native scene bytes changed')
        paths.add(path)
    return kind, folder, paths


def capture_control_prerequisites(root, qualification_paths, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    output.relative_to(root)
    if (output / 'control-prerequisites.json').exists() or (output / 'prerequisites').exists():
        raise ValueError('Refuse to overwrite existing prerequisite evidence')
    if len(qualification_paths) != 2 or len({str(Path(p).resolve()) for p in qualification_paths}) != 2:
        raise ValueError('Exactly the repeated-control and isolation qualifications are required')
    manifest = dict(schema_version='native-control-prerequisites-1', status='passed',
        bounded_controls_qualified=True, complete_mobile_workflow_qualified=False,
        scope='Two typed closed bounded native controls/reset prerequisites; not full-workflow or empirical qualification', prerequisites={})
    for path in qualification_paths:
        kind, folder, paths = _inspect(root, path)
        if kind in manifest['prerequisites']:
            raise ValueError('Two receipts of the same bounded-control type are insufficient')
        artifacts = []
        for original in sorted(paths):
            name = str(original.relative_to(root))
            copied = Path('prerequisites') / kind / 'tree' / name
            target = output / copied
            target.parent.mkdir(parents=True, exist_ok=True)
            raw = original.read_bytes()
            target.write_bytes(raw)
            artifacts.append(dict(original_path=name, copied_path=str(copied), sha256=hashlib.sha256(raw).hexdigest()))
        manifest['prerequisites'][kind] = dict(source_folder=str(folder.relative_to(root)),
            qualification_sha256=_hash(folder / 'qualification.json'), admission_sha256=_hash(folder / 'admission.json'),
            worker_sha256=_hash(folder / 'worker/owner.json'), artifacts=artifacts)
    if set(manifest['prerequisites']) != {'controls', 'isolation'}:
        raise ValueError('Both actual native prerequisite types are mandatory')
    path = output / 'control-prerequisites.json'
    path.write_text(json.dumps(manifest, indent=2) + '\n')
    return manifest


def verify_control_prerequisites(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    manifest = json.loads((output / 'control-prerequisites.json').read_bytes())
    if (manifest.get('schema_version') != 'native-control-prerequisites-1' or manifest.get('status') != 'passed'
            or manifest.get('bounded_controls_qualified') is not True
            or manifest.get('complete_mobile_workflow_qualified') is not False
            or set(manifest.get('prerequisites', {})) != {'controls', 'isolation'}):
        raise ValueError('Typed copied native control prerequisites are absent')
    for expected_kind, row in manifest['prerequisites'].items():
        folder = (root / row['source_folder']).resolve()
        kind, actual_folder, paths = _inspect(root, folder / 'qualification.json')
        if kind != expected_kind or actual_folder != folder or not row['artifacts']:
            raise ValueError('Native control prerequisite type/identity changed')
        if row['qualification_sha256'] != _hash(folder / 'qualification.json') or row['admission_sha256'] != _hash(folder / 'admission.json') or row['worker_sha256'] != _hash(folder / 'worker/owner.json'):
            raise ValueError('A pinned bounded native receipt changed')
        if {item['original_path'] for item in row['artifacts']} != {str(path.relative_to(root)) for path in paths}:
            raise ValueError('A native prerequisite raw artifact was omitted')
        for item in row['artifacts']:
            expected_copy = str(Path('prerequisites') / kind / 'tree' / item['original_path'])
            if item['copied_path'] != expected_copy:
                raise ValueError('Native prerequisite copy does not have its canonical owned identity')
            original, copied = (root / item['original_path']).resolve(), (output / item['copied_path']).resolve()
            original.relative_to(root)
            copied.relative_to(output / 'prerequisites' / kind)
            if _hash(original) != item['sha256'] or _hash(copied) != item['sha256']:
                raise ValueError('An original or copied native prerequisite artifact changed')
    return manifest
