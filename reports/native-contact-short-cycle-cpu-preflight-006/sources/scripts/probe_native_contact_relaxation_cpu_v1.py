"""Predeclared bounded CPU comparison of original and underrelaxed VBD updates.

Three isolated workers use factors1,.5,.25, each with a held-pose priming step
and one first-contact step from the same112-reviewed107 checkpoint. The maximum
is SIX actual CPU steps. Material/contact/timestep/96iterations are unchanged,
but factors below1 explicitly CHANGE the iteration method. The cumulative
internal displacement and both position buffers remain coherent. Factor1 is a
literal no-op and must bitmatch the independently reviewed132 public-mode run.
No GPU, queue, service, model, old source or acceptance gate is changed. This
local diagnostic cannot qualify a full protocol, force channel or material.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import sys
import sysconfig
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import run_owned, watch_parent
from labenv.contact_stationarity_cpu_assessment_v1 import (
    DT, ITERATIONS, CHECKPOINT_INDEX, TARGET_INDEX,
    bounded_contacts, clean_owned_exit, observation_metrics, select_checkpoint,
    verify_checkpoint_binding,
)
from labenv.contact_relaxation_cpu_assessment_v1 import (
    may_run_next_predeclared_factor, validate_factor, verify_reference_binding, verify_reference_parity,
    verify_relaxation_state,
)

BASELINE = ROOT / 'reports/native-contact-protocol-probe-001/original-linear-substeps-64-iterations-96'
REVIEW = ROOT / 'reports/native-contact-protocol-independent-review-001/assessment.json'
NATIVE = ROOT / 'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages'
INTERPRETER = ROOT / '.cache/python-stability-001/install/bin/python3.12'
FACTORS = (1.0, .5, .25)
LABELS = ('alpha-1', 'alpha-0p5', 'alpha-0p25')
REFERENCE = ROOT / 'reports/native-contact-stationarity-cpu-001'
REFERENCE_REVIEW = ROOT / 'reports/native-contact-stationarity-cpu-independent-review-002/review.json'
REFERENCE_TERMINAL = ROOT / 'reports/native-contact-stationarity-cpu-independent-review-002/postterminal-review.json'
WALL_BUDGET_S = 240.0  # Cooperative check BETWEEN steps only; never a signal/kill.
CAPACITY = 512


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def save(path, value):
    temporary = Path(path).with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    temporary.replace(path)


def retain(path, folder):
    path = Path(path).resolve()
    relative = path.relative_to(ROOT)
    target = folder / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = path.read_bytes()
    value = hashlib.sha256(payload).hexdigest()
    if target.exists() and target.read_bytes() != payload:
        raise ValueError('A retained source/input copy changed')
    target.write_bytes(payload)
    return str(relative), value


def owned_modules():
    found = {Path(__file__).resolve(), ROOT / 'scripts/run_owned_command.py',
             ROOT / 'integrations/contact_cpu_bootstrap_v1/sitecustomize.py',
             ROOT / 'labenv/contact_stationarity_cpu_kernels_v1.py',
             ROOT / 'labenv/contact_relaxation_cpu_kernels_v1.py'}
    for module in list(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename:
            p = Path(filename).resolve()
            if (p.suffix == '.py' and p.is_relative_to(ROOT)
                    and p.relative_to(ROOT).parts[0] in ('labenv', 'scripts', 'integrations')):
                found.add(p)
    return found


def source_snapshot(folder, *, sdk=False):
    paths = owned_modules()
    if sdk:
        for module in list(sys.modules.values()):
            filename = getattr(module, '__file__', None)
            if filename:
                path = Path(filename).resolve()
                if path.suffix == '.py' and path.is_relative_to(NATIVE):
                    paths.add(path)
    return dict(retain(path, folder) for path in sorted(paths))


def verify_copies(folder, entries):
    return all(sha(ROOT / name) == value == sha(folder / name)
               for name, value in entries.items())


def arrays_of(value):
    return value.numpy().copy()


def checkpoint_inputs(folder):
    import numpy as np
    paths = [BASELINE / 'batch.json', BASELINE / 'substep-states.npz', REVIEW]
    pins = dict(retain(path, folder / 'frozen') for path in paths)
    baseline_copy = folder / 'frozen' / BASELINE.relative_to(ROOT)
    review = json.loads((folder / 'frozen' / REVIEW.relative_to(ROOT)).read_text())
    batch = json.loads((baseline_copy / 'batch.json').read_text())
    verify_checkpoint_binding(review, batch, pins, str(BASELINE.relative_to(ROOT)),
                              str(BASELINE / 'substep-states.npz'))
    with np.load(baseline_copy / 'substep-states.npz', allow_pickle=False) as source:
        raw = {name: source[name] for name in source.files}
    lineage = select_checkpoint(raw)
    return pins, batch, raw, lineage


def freeze_reference(folder):
    """Bind exactly the actual132 review's raw readset, not new unreviewed data."""
    reviewed = json.loads(REFERENCE_REVIEW.read_text())
    terminal = json.loads(REFERENCE_TERMINAL.read_text())
    paths = {REFERENCE_REVIEW, REFERENCE_TERMINAL}
    for mapping in (reviewed.get('input_sha256', {}), terminal.get('input_sha256', {})):
        for name, expected in mapping.items():
            if not isinstance(name, str) or name.startswith('/') or '..' in name.split('/'):
                raise ValueError('Reference source path is not canonically confined')
            path = (ROOT / name).resolve()
            if not path.is_relative_to(ROOT) or sha(path) != expected:
                raise ValueError('Original independently reviewed132 reference changed: ' + name)
            paths.add(path)
    pins = dict(retain(path, folder / 'frozen') for path in sorted(paths))
    verify_reference_binding(reviewed, pins)
    if (terminal.get('status') != 'passed' or terminal.get('recorded_host_absence_reproduced') is not True
            or terminal.get('scientific_qualification') is not False
            or terminal.get('physical_qualification') is not False):
        raise ValueError('The actual132 independent terminal closure is required')
    return pins


def frozen_reference(folder, pins):
    if not verify_copies(folder / 'frozen', pins):
        raise ValueError('A frozen input/reference file changed')
    reviewed = json.loads((folder / 'frozen' / REFERENCE_REVIEW.relative_to(ROOT)).read_text())
    verify_reference_binding(reviewed, pins)
    terminal = json.loads((folder / 'frozen' / REFERENCE_TERMINAL.relative_to(ROOT)).read_text())
    if (terminal.get('status') != 'passed' or terminal.get('recorded_host_absence_reproduced') is not True
            or terminal.get('scientific_qualification') is not False
            or terminal.get('physical_qualification') is not False
            or any(pins.get(name) != value for name, value in terminal.get('input_sha256', {}).items())):
        raise ValueError('The copied132 terminal closure no longer binds its exact source files')
    return folder / 'frozen' / REFERENCE.relative_to(ROOT) / 'public_notify'


def case(output, factor, captured_input):
    mode = 'public_notify'
    label = validate_factor(factor)
    import numpy as np
    import warp as wp
    import newton
    from newton.solvers import SolverVBD
    from newton._src.solvers.vbd import particle_vbd_kernels as pk
    from newton._src.solvers.vbd.vbd_coupling_kernels import (
        _harvest_vbd_body_particle_contact_forces_on_proxy_bodies_kernel as harvest,
    )
    from labenv.contact_stationarity_cpu_kernels_v1 import observe_tetrahedral_force
    from labenv.contact_relaxation_cpu_kernels_v1 import underrelax_cumulative_displacement

    runtime = {key: importlib.metadata.version(key) for key in ('newton', 'warp-lang', 'numpy')}
    if runtime != {'newton': '1.5.2', 'warp-lang': '1.16.0', 'numpy': '2.3.1'}:
        raise ValueError('Exact native scientific package versions required')
    if not all(Path(m.__file__).resolve().is_relative_to(NATIVE) for m in (np, wp, newton)):
        raise ValueError('Resolved packages did not come from the explicit native runtime')
    if Path(sys.executable).resolve() != INTERPRETER.resolve():
        raise ValueError('The separately built GCC interpreter is required')
    output.mkdir(parents=True, exist_ok=False)
    shared = Path(captured_input).resolve()
    admission = json.loads((shared / 'admission.json').read_text())
    if not verify_copies(shared / 'frozen', admission['input_sha256']):
        raise ValueError('Frozen source checkpoint input bytes changed')
    reference = frozen_reference(shared, admission['input_sha256'])
    baseline = shared / 'frozen' / BASELINE.relative_to(ROOT)
    batch = json.loads((baseline / 'batch.json').read_text())
    review = json.loads((shared / 'frozen' / REVIEW.relative_to(ROOT)).read_text())
    verify_checkpoint_binding(review, batch, admission['input_sha256'],
                              str(BASELINE.relative_to(ROOT)), str(BASELINE / 'substep-states.npz'))
    with np.load(baseline / 'substep-states.npz', allow_pickle=False) as source:
        a = {name: source[name] for name in source.files}
    lineage = select_checkpoint(a)
    source_hashes = source_snapshot(output / 'sources', sdk=True)
    before_owned = {str(p.relative_to(ROOT)) for p in owned_modules()}
    binary_paths = {Path(sys.executable).resolve(), Path(sysconfig.__file__).resolve()}
    for module in list(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename and str(filename).endswith('.so'):
            binary_paths.add(Path(filename).resolve())
    binary_paths.update(p.resolve() for p in (NATIVE / 'warp/bin').glob('*.so'))
    runtime_details = dict(versions=runtime, executable=str(Path(sys.executable).resolve()),
        python_version=sys.version, python_compiler=platform.python_compiler(),
        config_args=sysconfig.get_config_var('CONFIG_ARGS'),
        package_paths={m.__name__: str(Path(m.__file__).resolve()) for m in (np, wp, newton)},
        runtime_file_sha256={str(p): sha(p) for p in sorted(binary_paths)},
        bootstrap_path=str(ROOT / 'integrations/contact_cpu_bootstrap_v1/sitecustomize.py'),
        PYTHONPATH=os.environ.get('PYTHONPATH'), PYTHONNOUSERSITE=os.environ.get('PYTHONNOUSERSITE'),
        CUDA_VISIBLE_DEVICES=os.environ.get('CUDA_VISIBLE_DEVICES'))
    report = dict(schema_version='native-contact-conditioning-cpu-case-1', status='initializing', mode=mode, factor=factor, label=label,
        iteration_method_changed=factor != 1.0,
        scope=__doc__, runtime=runtime_details, source_sha256=source_hashes,
        input_sha256=admission['input_sha256'], lineage=lineage, actual_solver_step_calls=0,
        solver_step_invocations_issued=0,
        steps=[], force_acquisition_qualified=False, numerical_profile_qualified=False,
        full_native_lab_qualified=False, causal_explanation_qualified=False,
        original_solver_internal_history_restored=False, extra_observer_kernels_write_solver_inputs=False,
        gpu_used=False, physical_step_budget=2, cooperative_wall_budget_s=WALL_BUDGET_S,
        original_particle_iteration_calls=0, numerical_underrelaxation_stage_calls=0,
        original_iteration_artifacts=[], reference_factor1_bit_parity_complete=False)
    save(output / 'admission.json', report)
    started = time.monotonic()
    try:
        wp.config.kernel_cache_dir = str(output / 'warp-cpu-cache')
        wp.init(); wp.set_device('cpu'); newton.use_coord_layout_targets = True
        if wp.get_cuda_devices():
            raise ValueError('Unexpected visible CUDA device in CPU diagnostic')
        job = batch['inputs'][0]
        x, y, z = job['dimensions_m']; radius = .0003; thick = .006
        mu = job['young_pa'] / (2 * (1 + job['poisson']))
        lam = job['young_pa'] * job['poisson'] / ((1 + job['poisson']) * (1 - 2 * job['poisson']))
        b = newton.ModelBuilder(); b.gravity = wp.vec3(0., 0., 0.); b.begin_world()
        b.add_soft_grid(pos=wp.vec3(-x / 2, -y / 2, radius), rot=wp.quat_identity(), vel=wp.vec3(0., 0., 0.),
            dim_x=5, dim_y=5, dim_z=5, cell_x=x / 5, cell_y=y / 5, cell_z=z / 5,
            density=job['mass_kg'] / (x * y * z), k_mu=mu, k_lambda=lam,
            k_damp=.2, particle_radius=radius)
        cfg = newton.ModelBuilder.ShapeConfig(density=1000., ke=1e6, kd=.001, kf=100., mu=.05)
        checkpoint_body = a['body_q'][CHECKPOINT_INDEX, :2].copy()
        for i, label in enumerate(('lower', 'upper')):
            pose = checkpoint_body[i]
            body = b.add_body(xform=wp.transform(wp.vec3(*pose[:3]), wp.quat(*pose[3:])),
                              is_kinematic=True, label=label)
            b.add_shape_box(body, hx=max(.035, x), hy=max(.035, y), hz=thick / 2, cfg=cfg)
        b.end_world(); b.color(); model = b.finalize(device='cpu')
        model.soft_contact_ke = 1e6; model.soft_contact_kd = .001; model.soft_contact_mu = .05
        state = model.state(); other = model.state(); control = model.control()
        rest = arrays_of(state.particle_q); tets = arrays_of(model.tet_indices)
        if not np.array_equal(rest, a['rest_positions_m'][:216]) or not np.array_equal(tets, a['tetrahedra'][:625]):
            raise ValueError('Actual CPU construction differs from the exact declared checkpoint mesh')
        masses = a['particle_mass_kg'][:216].copy()
        model.particle_mass.assign(masses); model.particle_inv_mass.assign(1 / masses)
        state.particle_q.assign(a['node_q_m'][CHECKPOINT_INDEX, :216])
        state.particle_qd.assign(a['node_qd_m_s'][CHECKPOINT_INDEX, :216])
        state.body_q.assign(checkpoint_body)
        state.body_qd.assign(a['body_qd'][CHECKPOINT_INDEX, :2])
        model_raw = dict(rest_positions_m=rest, tetrahedra=tets,
            **{name: arrays_of(getattr(model, name)) for name in (
                'particle_mass', 'particle_inv_mass', 'particle_flags', 'particle_radius', 'particle_world',
                'particle_colors', 'tet_poses', 'tet_materials', 'tri_materials', 'edge_bending_properties',
                'body_flags', 'body_com', 'shape_body', 'shape_margin', 'gravity')})
        model_raw['particle_color_groups'] = np.concatenate([arrays_of(group) for group in model.particle_color_groups])
        model_raw['particle_color_group_sizes'] = np.asarray([group.size for group in model.particle_color_groups])
        if (model.particle_count != 216 or model.tet_count != 625 or model.body_count != 2
                or model.spring_count != 0 or np.any(model_raw['tri_materials'])
                or np.any(model_raw['edge_bending_properties']) or np.any(model_raw['body_flags'] != 2)):
            raise ValueError('Unsupported nonfixture topology, body flags, membrane, bending or springs')
        np.savez_compressed(output / 'actual-model.npz', **model_raw)
        pipeline = newton.CollisionPipeline(model, soft_contact_margin=.001, soft_contact_max=CAPACITY)
        contacts = pipeline.contacts()
        sample_files = []
        active_step = -1

        class ObservedSolver(SolverVBD):
            def _solve_particle_iteration(self, state_in, state_out, contacts, dt, iter_num):
                selected = iter_num in ITERATIONS
                pre = arrays_of(state_in.particle_q) if selected else None
                consumed_pre = arrays_of(self.body_q_prev) if selected else None
                consumed_body = arrays_of(state_in.body_q) if selected else None
                old_displacement = wp.clone(self.particle_displacements)
                super()._solve_particle_iteration(state_in, state_out, contacts, dt, iter_num)
                report['original_particle_iteration_calls'] += 1
                deliberate_guards = {
                    'body_q': state_in.body_q, 'body_qd': state_in.body_qd,
                    'body_history': self.body_q_prev, 'particle_anchor': self.particle_q_prev,
                    'inertia': self.inertia, 'forces': self.particle_forces,
                    'hessians': self.particle_hessians, 'penalty': self.body_particle_contact_penalty_k,
                }
                original = None
                if selected:
                    original = dict(original_q_before_m=pre,
                        original_q_after_m=arrays_of(state_in.particle_q),
                        displacement_before_m=arrays_of(old_displacement),
                        original_displacement_after_m=arrays_of(self.particle_displacements),
                        collision_reference_m=arrays_of(self.pos_prev_collision_detection),
                        **{'guard_' + name: arrays_of(value) for name, value in deliberate_guards.items()})
                    original_name = f'original-step-{active_step}-iteration-{iter_num:03d}.npz'
                    np.savez_compressed(output / original_name, **original)
                    report['original_iteration_artifacts'].append(dict(step=active_step, iteration=iter_num,
                        path=original_name, sha256=sha(output / original_name)))
                    save(output / 'qualification.json', report)
                if factor != 1.0:
                    # The original cumulative displacement is an input/output
                    # alias per node, as in the SDK truncation kernel. Each
                    # thread reads its original value before its own write.
                    wp.launch(underrelax_cumulative_displacement, dim=216,
                        inputs=[factor, old_displacement, self.particle_displacements,
                                self.pos_prev_collision_detection],
                        outputs=[self.particle_displacements, state_in.particle_q], device='cpu')
                    wp.copy(state_out.particle_q, state_in.particle_q)
                    report['numerical_underrelaxation_stage_calls'] += 1
                if not selected:
                    return
                deliberate_changed = [name for name, value in deliberate_guards.items()
                                      if not np.array_equal(original['guard_' + name], arrays_of(value))]
                count = int(contacts.soft_contact_count.numpy()[0])
                corners = arrays_of(contacts.soft_contact_indices)[:count]
                shapes = arrays_of(contacts.soft_contact_shape)[:count]
                bounded_contacts(count, corners, shapes, CAPACITY)
                guarded = {
                    'q': state_in.particle_q, 'qd': state_in.particle_qd,
                    'body_q': state_in.body_q, 'body_qd': state_in.body_qd,
                    'particle_anchor': self.particle_q_prev, 'inertia': self.inertia,
                    'body_history': self.body_q_prev, 'forces': self.particle_forces,
                    'hessians': self.particle_hessians, 'displacements': self.particle_displacements,
                    'penalty': self.body_particle_contact_penalty_k,
                }
                guard_before = {name: arrays_of(value) for name, value in guarded.items()}
                private_force = wp.zeros(216, dtype=wp.vec3, device='cpu')
                private_H = wp.zeros(216, dtype=wp.mat33, device='cpu')
                for color in range(len(model.particle_color_groups)):
                    wp.launch(pk.accumulate_particle_body_contact_force_and_hessian, dim=contacts.soft_contact_max,
                        inputs=[dt, color, self.particle_q_prev, state_in.particle_q, model.particle_colors,
                            self.friction_epsilon, model.particle_radius, contacts.soft_contact_indices,
                            contacts.soft_contact_count, contacts.soft_contact_max,
                            self.body_particle_contact_penalty_k, self.body_particle_contact_material_ke,
                            self.body_particle_contact_material_kd, self.body_particle_contact_material_mu,
                            model.shape_body, state_in.body_q, self.body_q_prev, state_in.body_qd, model.body_com,
                            contacts.soft_contact_shape, contacts.soft_contact_body_pos, contacts.soft_contact_body_vel,
                            contacts.soft_contact_normal, model.shape_margin, contacts.soft_contact_barycentric],
                        outputs=[private_force, private_H], device='cpu')
                elastic = wp.zeros(216, dtype=wp.vec3, device='cpu')
                damped = wp.zeros_like(elastic); material_H = wp.zeros(216, dtype=wp.mat33, device='cpu')
                wp.launch(observe_tetrahedral_force, dim=216,
                    inputs=[self.particle_q_prev, state_in.particle_q, model.tet_indices,
                            model.tet_poses, model.tet_materials, dt],
                    outputs=[elastic, damped, material_H], device='cpu')
                changed_guards = [name for name, before in guard_before.items()
                                  if not np.array_equal(before, arrays_of(guarded[name]))]
                raw = dict(**original,
                    relaxed_q_m=arrays_of(state_in.particle_q),
                    relaxed_displacement_m=arrays_of(self.particle_displacements),
                    state_out_q_m=arrays_of(state_out.particle_q),
                    numerical_factor=np.asarray(factor),
                    q_before_m=pre, q_after_m=arrays_of(state_in.particle_q),
                    previous_m=arrays_of(self.particle_q_prev), inertia_m=arrays_of(self.inertia),
                    input_particle_force_N=arrays_of(state_in.particle_f),
                    body_q=arrays_of(state_in.body_q), body_qd=arrays_of(state_in.body_qd),
                    body_history=arrays_of(self.body_q_prev), consumed_pre_body_history=consumed_pre,
                    consumed_pre_body_q=consumed_body, elastic_N=arrays_of(elastic),
                    damped_elastic_N=arrays_of(damped), damped_hessian_N_m=arrays_of(material_H),
                    contact_N=arrays_of(private_force), contact_hessian_N_m=arrays_of(private_H),
                    native_staggered_contact_buffer_N=guard_before['forces'],
                    native_staggered_contact_hessian_N_m=guard_before['hessians'],
                    native_cumulative_displacement_m=guard_before['displacements'],
                    mass_kg=arrays_of(model.particle_mass), inverse_mass_kg_inv=arrays_of(model.particle_inv_mass),
                    flags=arrays_of(model.particle_flags),
                    contact_count=np.asarray(count, dtype=np.int64), contact_indices=corners, contact_shape=shapes,
                    **{name: arrays_of(getattr(contacts, 'soft_' + name))[:count] for name in (
                        'contact_barycentric', 'contact_body_pos', 'contact_body_vel', 'contact_normal')},
                    **{name: arrays_of(getattr(self, name))[:count] for name in (
                        'body_particle_contact_penalty_k', 'body_particle_contact_material_ke',
                        'body_particle_contact_material_kd', 'body_particle_contact_material_mu')},
                    friction_epsilon=np.asarray(float(self.friction_epsilon)))
                for name in changed_guards:
                    raw['changed_observer_guard_before_' + name] = guard_before[name]
                    raw['changed_observer_guard_after_' + name] = arrays_of(guarded[name])
                relative = f'step-{active_step}-iteration-{iter_num:03d}.npz'
                # Retain the actual unexpected SDK state before metric assertions.
                # A rejected Hessian/nonfinite state remains diagnosable on disk.
                np.savez_compressed(output / relative, **raw)
                sample = dict(step=active_step, iteration=iter_num, path=relative,
                    sha256=sha(output / relative), status='raw_captured_metrics_pending',
                    observer_solver_input_write_guard_passed=not changed_guards,
                    changed_guard_names=changed_guards,
                    numerical_stage_undeclared_changed_guard_names=deliberate_changed,
                    actual_native_color_time_rhs_retained=False)
                sample_files.append(sample)
                report['samples'] = sample_files
                save(output / 'qualification.json', report)
                try:
                    if changed_guards:
                        raise ValueError('Observer mutated an actual guarded solver input/buffer')
                    if deliberate_changed:
                        raise ValueError('Numerical stage modified an undeclared force/history/input buffer')
                    method = verify_relaxation_state(raw, factor)
                    if factor == 1.0:
                        with np.load(reference / relative, allow_pickle=False) as old:
                            verify_reference_parity(raw, old, old.files)
                    metrics, derived = observation_metrics(raw, dt=dt)
                except BaseException as exc:
                    sample.update(status='failed_metric_or_write_guard', metric_error=repr(exc))
                    save(output / 'qualification.json', report)
                    raise
                metrics.update(
                    method_contract=method,
                    exact132_original_observation_parity=(True if factor == 1.0 else None),
                    actual_contact_count=count,
                    consumed_body_pose_unchanged_during_particle_iteration=bool(np.array_equal(consumed_body, raw['body_q'])),
                    consumed_history_unchanged_during_particle_iteration=bool(np.array_equal(consumed_pre, raw['body_history'])),
                    frozen_contact_buffer_differs_from_native_staggered_buffer_max_N=float(np.abs(
                        raw['contact_N'] - raw['native_staggered_contact_buffer_N']).max()))
                derived_name = f'derived-step-{active_step}-iteration-{iter_num:03d}.npz'
                np.savez_compressed(output / derived_name, **derived)
                sample.update(status='raw_and_metrics_complete', metrics=metrics,
                    derived_artifact=dict(path=derived_name, sha256=sha(output / derived_name)))

        solver = ObservedSolver(model, iterations=96, particle_enable_self_contact=False,
            particle_enable_tile_solve=False, rigid_contact_hard=False,
            rigid_body_particle_contact_buffer_size=CAPACITY)
        if solver.integrate_with_external_rigid_solver:
            raise ValueError('This diagnostic is bound to internal kinematic rigid coupling')
        mapping = wp.array([0, 1], dtype=int, device='cpu')
        public = wp.zeros(2, dtype=wp.spatial_vector, device='cpu')
        legacy = wp.zeros_like(public); corrected = wp.zeros_like(public)
        for active_step in range(2):
            if time.monotonic() - started > WALL_BUDGET_S:
                report['status'] = 'incomplete_cooperative_wall_budget'
                break
            target_body = checkpoint_body.copy() if active_step == 0 else a['body_q'][TARGET_INDEX, :2].copy()
            # Frozen107 drive zeros body velocity at each authored pose update.
            state.body_q.assign(target_body); state.body_qd.zero_()
            before = dict(q_m=arrays_of(state.particle_q), qd_m_s=arrays_of(state.particle_qd),
                body_q=arrays_of(state.body_q), body_qd=arrays_of(state.body_qd),
                history_before_notify=arrays_of(solver.body_q_prev))
            if mode == 'public_notify':
                solver.coupling_notify_input_state_update(state, newton.StateFlags.BODY_Q, dt=DT)
            before['history_after_notify'] = arrays_of(solver.body_q_prev)
            before['body_qd_after_notify'] = arrays_of(state.body_qd)
            step_velocity = wp.clone(state.body_qd)
            state.clear_forces(); pipeline.collide(state, contacts)
            # An exceptional/partial SDK call must remain distinct from a
            # successfully returned physical step. The issued count is saved
            # immediately before invocation and is a conservative cost bound.
            report['solver_step_invocations_issued'] += 1
            report['pending_solver_step_index'] = active_step
            save(output / 'qualification.json', report)
            solver.step(state, other, control, contacts, DT)
            state, other = other, state
            report['actual_solver_step_calls'] += 1
            report['pending_solver_step_index'] = None
            # The final particle iteration captured the actual consumed history;
            # post-finalize body_q_prev may now differ from that input history.
            with np.load(output / f'step-{active_step}-iteration-095.npz', allow_pickle=False) as observed:
                consumed_history = observed['body_history'].copy()
            history = wp.array(consumed_history, dtype=wp.transform, device='cpu')
            tail = [state.body_qd, model.body_com, float(solver.friction_epsilon),
                solver.body_particle_contact_penalty_k, solver.body_particle_contact_material_kd,
                solver.body_particle_contact_material_mu, contacts.soft_contact_count,
                contacts.soft_contact_indices, contacts.soft_contact_barycentric, contacts.soft_contact_shape,
                contacts.soft_contact_body_pos, contacts.soft_contact_body_vel, contacts.soft_contact_normal,
                model.shape_margin, model.shape_body]
            for history_arg, destination in ((history, corrected), (solver.body_q_prev, legacy)):
                destination.zero_()
                wp.launch(harvest, dim=contacts.soft_contact_max,
                    inputs=[DT, mapping, state.particle_q, solver.particle_q_prev, model.particle_radius,
                            state.body_q, history_arg] + tail, outputs=[destination], device='cpu')
            if mode == 'public_notify':
                solver.coupling_harvest_proxy_wrenches(mapping, public, body_qd_before=step_velocity,
                    state=other, state_out=state, contacts=contacts, dt=DT)
            raw_step = dict(**{f'input_{k}': v for k, v in before.items()},
                output_q_m=arrays_of(state.particle_q), output_qd_m_s=arrays_of(state.particle_qd),
                output_body_q=arrays_of(state.body_q), output_body_qd=arrays_of(state.body_qd),
                finalized_body_history=arrays_of(solver.body_q_prev),
                actual_consumed_body_history=consumed_history,
                corrected_consumed_history_wrench=arrays_of(corrected),
                legacy_postfinalize_wrench=arrays_of(legacy))
            if mode == 'public_notify':
                raw_step['public_wrench'] = arrays_of(public)
            path = output / f'actual-step-{active_step}.npz'
            np.savez_compressed(path, **raw_step)
            report['steps'].append(dict(step=active_step,
                role='held_pose_priming' if active_step == 0 else 'first_contact_drive',
                path=path.name, sha256=sha(path),
                maximum_nodal_drift_from_107_checkpoint_m=float(np.linalg.norm(
                    raw_step['output_q_m'] - a['node_q_m'][CHECKPOINT_INDEX, :216], axis=1).max()),
                corrected_legacy_maximum_wrench_difference=float(np.abs(arrays_of(corrected) - arrays_of(legacy)).max()),
                public_corrected_maximum_wrench_difference=(float(np.abs(arrays_of(public) - arrays_of(corrected)).max())
                    if mode == 'public_notify' else None),
                reference132_step_bit_parity_pending=factor == 1.0))
            save(output / 'qualification.json', report)
            if factor == 1.0:
                try:
                    with np.load(reference / f'actual-step-{active_step}.npz', allow_pickle=False) as old:
                        verify_reference_parity(raw_step, old, old.files)
                    report['steps'][-1].update(reference132_step_bit_parity_pending=False,
                        reference132_step_bit_parity=True)
                except BaseException as exc:
                    report['steps'][-1]['reference132_step_bit_parity_error'] = repr(exc)
                    save(output / 'qualification.json', report)
                    raise
        report['samples'] = sample_files
        report['nonvacuous_driven_contact_observed'] = any(
            item['step'] == 1 and item['metrics']['actual_contact_count'] > 0
            and abs(item['metrics']['fixed_state_contact_z_sum_N']) > 1e-6 for item in sample_files)
        unchanged = (verify_copies(output / 'sources', source_hashes)
            and verify_copies(shared / 'frozen', admission['input_sha256'])
            and {str(p.relative_to(ROOT)) for p in owned_modules()} == before_owned
            and all(sha(p) == value for p, value in runtime_details['runtime_file_sha256'].items()))
        report.update(source_and_input_bytes_unchanged=unchanged,
            wall_seconds=time.monotonic() - started,
            actual_model_artifact=dict(path='actual-model.npz', sha256=sha(output / 'actual-model.npz')))
        if report['status'] != 'incomplete_cooperative_wall_budget':
            if (not unchanged or report['actual_solver_step_calls'] != 2
                    or report['solver_step_invocations_issued'] != 2
                    or len(sample_files) != 2 * len(ITERATIONS)
                    or report['original_particle_iteration_calls'] != 192
                    or len(report['original_iteration_artifacts']) != 18
                    or report['numerical_underrelaxation_stage_calls'] != (0 if factor == 1.0 else 192)
                    or not report['nonvacuous_driven_contact_observed']):
                raise ValueError('Actual step, observer or provenance completeness failed')
            if factor == 1.0:
                if (not all(item.get('reference132_step_bit_parity') is True for item in report['steps'])
                        or not all(item['metrics'].get('exact132_original_observation_parity') is True for item in sample_files)):
                    raise ValueError('Factor1 exact132 reference completeness failed')
                report['reference_factor1_bit_parity_complete'] = True
            report['status'] = 'completed_diagnostic_unqualified'
    except BaseException as exc:
        report.update(status='failed_runtime', error=repr(exc), wall_seconds=time.monotonic() - started)
        raise
    finally:
        report['samples'] = locals().get('sample_files', [])
        save(output / 'qualification.json', report)
    return 0 if report['status'] == 'completed_diagnostic_unqualified' else 1


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--factor', type=float, choices=FACTORS)
    parser.add_argument('--captured-input', type=Path)
    args = parser.parse_args()
    if os.environ.get('CUDA_VISIBLE_DEVICES') != '' or os.environ.get('PYTHONNOUSERSITE') != '1':
        raise ValueError('Explicit hidden CUDA and disabled user site required')
    if args.factor is not None:
        if args.captured_input is None:
            parser.error('Worker requires the exact shared frozen input folder')
        return case(args.output.resolve(), args.factor, args.captured_input)
    out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    inputs, batch, raw, lineage = checkpoint_inputs(out)
    reference_inputs = freeze_reference(out)
    for name, value in reference_inputs.items():
        if name in inputs and inputs[name] != value:
            raise ValueError('Reference and107 checkpoint lineage collide')
        inputs[name] = value
    sources = source_snapshot(out / 'sources')
    admission = dict(schema_version='native-contact-conditioning-cpu-admission-1', scope=__doc__,
        source_sha256=sources, input_sha256=inputs, checkpoint_lineage=lineage,
        world=0, job=batch['inputs'][0], factors=list(FACTORS), labels=list(LABELS), total_physical_step_budget=6,
        timestep_s=DT, iterations=96, selected_iterations=list(ITERATIONS), contact_capacity=CAPACITY,
        wall_budget_check='cooperative between SDK steps only; no timeout signals/kill/restart',
        explicit_cleanup_policy='Existing owned wrapper may forward explicit user/parent interruption and perform exception cleanup; any such event invalidates this diagnostic and never triggers retry',
        runtime_executable=str(INTERPRETER.resolve()), created_utc=datetime.now(timezone.utc).isoformat())
    save(out / 'admission.json', admission)
    del raw
    records = []
    for factor, label in zip(FACTORS, LABELS):
        command = [str(INTERPRETER), '-X', 'faulthandler', '-u', str(Path(__file__).resolve()),
                   '--output', str(out / label), '--factor', str(factor), '--captured-input', str(out)]
        record = run_owned(command, out / f'owner-{label}', cwd=ROOT)
        records.append(record)
        if not may_run_next_predeclared_factor(record):
            break
    outcomes = {}
    for factor, label in zip(FACTORS, LABELS):
        p = out / label / 'qualification.json'
        if p.is_file():
            outcomes[label] = json.loads(p.read_text())
    steps = sum(value.get('actual_solver_step_calls', 0) for value in outcomes.values())
    issued = sum(value.get('solver_step_invocations_issued', 0) for value in outcomes.values())
    passed = (len(records) == 3 and all(clean_owned_exit(r) for r in records)
        and len(outcomes) == 3 and all(v.get('status') == 'completed_diagnostic_unqualified' for v in outcomes.values())
        and steps == issued == 6 and outcomes.get('alpha-1', {}).get('reference_factor1_bit_parity_complete') is True
        and verify_copies(out / 'sources', sources)
        and verify_copies(out / 'frozen', inputs))
    result = dict(schema_version='native-contact-conditioning-cpu-diagnostic-1',
        status='completed_diagnostic_unqualified' if passed else 'incomplete_or_failed',
        diagnostic_capture_complete=passed, actual_solver_step_calls=steps, physical_step_budget=6,
        solver_step_invocations_issued=issued,
        case_status={label: value['status'] for label, value in outcomes.items()},
        input_sha256=inputs, source_sha256=sources,
        case_qualification_sha256={label: sha(out / label / 'qualification.json') for label in outcomes},
        owned_worker_receipts=[str((out / f'owner-{label}' / 'owner.json').relative_to(out)) for label in LABELS[:len(records)]],
        force_acquisition_qualified=False, numerical_profile_qualified=False,
        full_native_lab_qualified=False, causal_explanation_qualified=False,
        no_gpu_or_existing_job_changes=True, scope=__doc__)
    save(out / 'qualification.json', result)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
