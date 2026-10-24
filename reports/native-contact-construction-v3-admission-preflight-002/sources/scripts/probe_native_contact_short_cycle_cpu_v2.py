"""Version2 admission domains for the same four fixed CPU VBD short cycles.

This accelerated synthetic 8% elastic path changes the iteration method and
physical trajectory. It is neither the legacy107 protocol nor an empirical
material assay. All approach/loading/return work is retained. The producer
records attributed arithmetic; a separate independent assessor owns gates.
"""
import argparse
from datetime import datetime, timezone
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
from labenv.contact_stationarity_cpu_assessment_v1 import bounded_contacts, clean_owned_exit
from labenv.contact_relaxation_cpu_assessment_v1 import (
    may_run_next_predeclared_factor, verify_relaxation_state)
from labenv.contact_short_cycle_contract_v1 import (
    PROFILES, FACTOR, CAPACITY, MAX_SDK_CALLS, MAX_ORIGINAL_ITERATIONS,
    WORKER_BUDGET_S, MATRIX_BUDGET_S, declaration, profile,
    position_at_step, sampled_step_indices, elastic_evidence, attributed_summary)
from scripts.probe_native_contact_relaxation_cpu_v1 import (
    sha, save, retain, source_snapshot as inherited_source_snapshot, owned_modules, verify_copies, arrays_of,
    NATIVE, INTERPRETER)

REVIEW = ROOT / 'reports/native-contact-conditioning-cpu-independent-review-001/review.json'
TERMINAL_REVIEW = ROOT / 'reports/native-contact-conditioning-cpu-independent-review-001/postterminal-review.json'
DESIGN = ROOT / 'reports/native-contact-short-cycle-design-001/design.md'
APPROVAL = ROOT / 'reports/native-contact-short-cycle-design-001/root-approval.json'
BASELINE = ROOT / 'reports/native-contact-protocol-probe-001/original-linear-substeps-64-iterations-96/batch.json'
INDEPENDENT_GATES = (ROOT / 'labenv/contact_short_cycle_audit_v2.py',
    ROOT / 'scripts/assess_native_contact_short_cycle_cpu_v2.py',
    ROOT / 'labenv/contact_short_cycle_audit_v1.py')
SOFTWARE_GATE = ROOT / 'reports/software-qualification-169/qualification.json'
BOOTSTRAP = 'integrations/contact_cpu_bootstrap_v1/sitecustomize.py'
BOOTSTRAP_SHA256 = 'b6959dd9d3629ece5b383ec197eb5e0b97338b6bdf2ea0134d62822c5bfb901c'
BOOTSTRAP_CASE = 'reports/native-contact-conditioning-cpu-001/alpha-0p25/qualification.json'
BOOTSTRAP_COPY = 'reports/native-contact-conditioning-cpu-001/alpha-0p25/sources/' + BOOTSTRAP
PRIOR_REVIEW_SHA256 = '978ebb80463814f1a5a741814529fd313dd9748ec9a1d92a7d25ef9e882533c1'
PRIOR_CASE_SHA256 = 'c6faebe368acb8bcc87604de0150e2cda6eb022ddaa7a6a8861ec46ed4a161e7'
BOOTSTRAP_CHECK = 'alpha-0p25_exact_current_copied_sources_and_runtime_bytes'
FAILED141 = ROOT / 'reports/development-owned-qualification-141/refusal-closure.json'
SELECTED_ITERATIONS = (0, 1, 3, 7, 15, 31, 47, 63, 95, 191)
MODEL_KEYS = ('particle_mass', 'particle_inv_mass', 'particle_flags', 'particle_radius',
    'particle_world', 'particle_colors', 'tet_poses', 'tet_materials', 'tri_materials',
    'edge_bending_properties', 'body_flags', 'body_com', 'body_world', 'shape_body',
    'shape_margin', 'shape_scale', 'shape_type', 'shape_world', 'gravity')
CONTACT_KEYS = ('contact_indices', 'contact_barycentric', 'contact_shape',
    'contact_body_pos', 'contact_body_vel', 'contact_normal')
COEFFICIENT_KEYS = ('body_particle_contact_penalty_k', 'body_particle_contact_material_ke',
    'body_particle_contact_material_kd', 'body_particle_contact_material_mu')



def source_snapshot(folder, *, sdk=False):
    # Pin the independent gate before execution without importing or running it.
    found = inherited_source_snapshot(folder, sdk=sdk)
    found.update(dict(retain(path, folder) for path in INDEPENDENT_GATES))
    return found


def verify_native_bootstrap(output, binding):
    """A distinct actual-native source domain, never an exception for arbitrary files."""
    required = {str(REVIEW.relative_to(ROOT)), BOOTSTRAP_CASE, BOOTSTRAP, BOOTSTRAP_COPY}
    if (binding.get('schema_version') != 'native-contact-short-cycle-bootstrap-binding-1'
            or binding.get('path') != BOOTSTRAP or binding.get('sha256') != BOOTSTRAP_SHA256
            or binding.get('domain') != 'independently_observed_actual_native_CPU_135'
            or binding.get('software_gate_exercised_native_bootstrap') is not False
            or binding.get('bootstrap_path') != BOOTSTRAP or binding.get('bootstrap_sha256') != BOOTSTRAP_SHA256
            or binding.get('prior_review_path') != str(REVIEW.relative_to(ROOT))
            or binding.get('prior_review_sha256') != PRIOR_REVIEW_SHA256
            or binding.get('prior_case_path') != BOOTSTRAP_CASE
            or binding.get('prior_case_sha256') != PRIOR_CASE_SHA256
            or binding.get('prior_source_copy_path') != BOOTSTRAP_COPY
            or binding.get('prior_source_check') != BOOTSTRAP_CHECK
            or binding.get('bound_sha256', {}).get(str(REVIEW.relative_to(ROOT))) != PRIOR_REVIEW_SHA256
            or binding.get('bound_sha256', {}).get(BOOTSTRAP_CASE) != PRIOR_CASE_SHA256
            or set(binding.get('bound_sha256', {})) != required
            or not verify_copies(output / 'frozen', binding['bound_sha256'])):
        raise ValueError('The sole separately qualified native bootstrap domain is not exactly bound')
    frozen = output / 'frozen'
    review = json.loads((frozen / REVIEW.relative_to(ROOT)).read_text())
    case = json.loads((frozen / BOOTSTRAP_CASE).read_text())
    if (review.get('status') != 'passed_retained_diagnostic_evidence'
            or review.get('check_count') != 378
            or not any(row.get('name') == BOOTSTRAP_CHECK and row.get('passed') is True for row in review['checks'])
            or review['input_sha256'].get(BOOTSTRAP_CASE) != binding['bound_sha256'][BOOTSTRAP_CASE]
            or case.get('status') != 'completed_diagnostic_unqualified'
            or case.get('actual_solver_step_calls') != 2
            or case.get('source_and_input_bytes_unchanged') is not True
            or case['source_sha256'].get(BOOTSTRAP) != BOOTSTRAP_SHA256
            or case['runtime'].get('bootstrap_path') != str(ROOT / BOOTSTRAP)
            or case['runtime'].get('PYTHONPATH') != str((ROOT / BOOTSTRAP).parent)
            or binding['bound_sha256'][BOOTSTRAP] != BOOTSTRAP_SHA256
            or binding['bound_sha256'][BOOTSTRAP_COPY] != BOOTSTRAP_SHA256):
        raise ValueError('Actual135 independently reviewed source/runtime lineage does not bind this exact native bootstrap')
    return True


def freeze_native_bootstrap(output, inputs):
    names = [str(REVIEW.relative_to(ROOT)), BOOTSTRAP_CASE, BOOTSTRAP, BOOTSTRAP_COPY]
    pins = dict(retain(ROOT / name, output / 'frozen') for name in names)
    if any(name in inputs and inputs[name] != digest for name, digest in pins.items()):
        raise ValueError('Native bootstrap lineage collides with an existing frozen input')
    binding = dict(schema_version='native-contact-short-cycle-bootstrap-binding-1',
        path=BOOTSTRAP, sha256=BOOTSTRAP_SHA256, bound_sha256=pins,
        bootstrap_path=BOOTSTRAP, bootstrap_sha256=BOOTSTRAP_SHA256,
        prior_review_path=str(REVIEW.relative_to(ROOT)), prior_review_sha256=PRIOR_REVIEW_SHA256,
        prior_case_path=BOOTSTRAP_CASE, prior_case_sha256=PRIOR_CASE_SHA256,
        prior_source_copy_path=BOOTSTRAP_COPY, prior_source_check=BOOTSTRAP_CHECK,
        domain='independently_observed_actual_native_CPU_135',
        software_gate_exercised_native_bootstrap=False,
        limitation='Software169 qualifies ordinary application sources; actual132/135 native CPU evidence separately binds this bootstrap. No software169 native-execution, force or material qualification is inferred.')
    verify_native_bootstrap(output, binding)
    return binding, pins


def freeze_failure141(output):
    value = json.loads(FAILED141.read_text())
    if (value.get('status') != 'preserved_pre_admission_source_guard_failure'
            or value.get('actual_SDK_calls') != 0 or value.get('native_workers_created') != 0
            or value.get('restarted') is not False):
        raise ValueError('The original141 zero-SDK refusal must remain preserved')
    paths = {FAILED141}
    for name, digest in value['input_sha256'].items():
        p = ROOT / name
        if Path(name).is_absolute() or '..' in Path(name).parts or sha(p) != digest:
            raise ValueError('Original141 refusal evidence changed')
        paths.add(p)
    return dict(retain(p, output / 'frozen') for p in sorted(paths))


def freeze_software_gate(output, sources, binding):
    verify_native_bootstrap(output, binding)
    value = json.loads(SOFTWARE_GATE.read_text())
    ordinary = {name: digest for name, digest in sources.items() if name != BOOTSTRAP}
    if (sources.get(BOOTSTRAP) != BOOTSTRAP_SHA256
            or value.get('status') != 'passed' or type(value.get('test_count')) is not int or value['test_count'] <= 0
            or type(value.get('supervision', {}).get('owned_pid')) is not int
            or value['supervision']['owned_pid'] <= 1
            or type(value['supervision'].get('owned_start_ticks')) is not int
            or value['supervision']['owned_start_ticks'] <= 0
            or value.get('failures') != 0 or value.get('errors') != 0 or value.get('skipped') != 0
            or value.get('sources_unchanged_during_run') is not True
            or not clean_owned_exit(value.get('supervision', {}))
            or any(value.get('source_sha256', {}).get(name) != digest for name, digest in ordinary.items())
            or (BOOTSTRAP in value.get('source_sha256', {}) and value['source_sha256'][BOOTSTRAP] != BOOTSTRAP_SHA256)):
        raise ValueError('Actual gate169 must bind every ordinary executed/independent source; only the exact separately qualified native bootstrap may be outside it')
    return dict([retain(SOFTWARE_GATE, output / 'frozen')])


def journal(path, row):
    with path.open('a') as stream:
        stream.write(json.dumps(row, allow_nan=False, separators=(',', ':')) + '\n')
        stream.flush()


def freeze_inputs(output):
    review = json.loads(REVIEW.read_text())
    terminal = json.loads(TERMINAL_REVIEW.read_text())
    if (review.get('status') != 'passed_retained_diagnostic_evidence' or review.get('check_count') != 378
            or review.get('force_acquisition_qualified') is not False
            or terminal.get('status') != 'passed'):
        raise ValueError('Exact independently reviewed135 local-method evidence required, without force qualification')
    paths = {REVIEW, TERMINAL_REVIEW, DESIGN, APPROVAL, BASELINE}
    for name, value in {**review['input_sha256'], **terminal['input_sha256']}.items():
        path = ROOT / name
        if (Path(name).is_absolute() or '..' in Path(name).parts
                or not path.resolve().is_relative_to(ROOT) or sha(path) != value):
            raise ValueError('Reviewed135 input changed or escaped root: ' + name)
        paths.add(path)
    pins = dict(retain(p, output / 'frozen') for p in sorted(paths))
    approval = json.loads(APPROVAL.read_text())
    if approval.get('design_sha256') != sha(DESIGN):
        raise ValueError('The approved short-cycle declaration changed')
    job = json.loads(BASELINE.read_text())['inputs'][0]
    if (job.get('young_pa') != 50000 or job.get('poisson') != .3 or job.get('cells') != 5
            or job.get('max_strain') != .08 or not .007999 < job.get('mass_kg', 0) < .008001
            or len(job.get('dimensions_m', [])) != 3
            or not all(type(v) in (int, float) and .02 <= v <= .08 for v in job['dimensions_m'])):
        raise ValueError('Exact bounded8g/50kPa source solid construction inputs required')
    return pins, job


def runtime_snapshot(output):
    import numpy as np
    import warp as wp
    import newton
    versions = {key: importlib.metadata.version(key) for key in ('newton', 'warp-lang', 'numpy')}
    if versions != {'newton': '1.5.2', 'warp-lang': '1.16.0', 'numpy': '2.3.1'}:
        raise ValueError('Exact scientific runtime versions required')
    if (Path(sys.executable).resolve() != INTERPRETER.resolve()
            or not all(Path(m.__file__).resolve().is_relative_to(NATIVE) for m in (np, wp, newton))):
        raise ValueError('Explicit isolated GCC interpreter and native package paths required')
    paths = {Path(sys.executable).resolve(), Path(sysconfig.__file__).resolve()}
    for m in list(sys.modules.values()):
        name = getattr(m, '__file__', None)
        if name and name.endswith('.so'):
            paths.add(Path(name).resolve())
    paths.update(p.resolve() for p in (NATIVE / 'warp/bin').glob('*.so'))
    return dict(versions=versions, executable=str(Path(sys.executable).resolve()),
        python_version=sys.version, python_compiler=platform.python_compiler(),
        config_args=sysconfig.get_config_var('CONFIG_ARGS'),
        package_paths={m.__name__: str(Path(m.__file__).resolve()) for m in (np, wp, newton)},
        runtime_file_sha256={str(p): sha(p) for p in sorted(paths)},
        bootstrap_path=str(ROOT / 'integrations/contact_cpu_bootstrap_v1/sitecustomize.py'),
        PYTHONPATH=os.environ.get('PYTHONPATH'), PYTHONNOUSERSITE=os.environ.get('PYTHONNOUSERSITE'),
        CUDA_VISIBLE_DEVICES=os.environ.get('CUDA_VISIBLE_DEVICES'))


def case(output, substeps, iterations, shared):
    import numpy as np
    import warp as wp
    import newton
    from newton.solvers import SolverVBD
    from newton._src.solvers.vbd import particle_vbd_kernels as pk
    from newton._src.solvers.vbd.vbd_coupling_kernels import (
        _harvest_vbd_body_particle_contact_forces_on_proxy_bodies_kernel as harvest)
    from labenv.contact_stationarity_cpu_kernels_v1 import observe_tetrahedral_force
    from labenv.contact_relaxation_cpu_kernels_v1 import underrelax_cumulative_displacement

    cfg = profile(substeps, iterations); dt = cfg['dt_s']
    output.mkdir(parents=True, exist_ok=False)
    (output / 'steps').mkdir(); (output / 'iterations').mkdir()
    admission = json.loads((shared / 'admission.json').read_text())
    if admission['declaration'] != declaration() or not verify_copies(shared / 'frozen', admission['input_sha256']):
        raise ValueError('Exact fixed declaration and frozen input closure required')
    verify_native_bootstrap(shared, admission['native_bootstrap_source_binding'])
    runtime = runtime_snapshot(output)
    sources = source_snapshot(output / 'sources', sdk=True)
    before_owned = {str(p.relative_to(ROOT)) for p in owned_modules()}
    report = dict(schema_version='native-contact-short-cycle-cpu-case-2', status='initializing',
        profile=cfg, scope=__doc__, runtime=runtime, source_sha256=sources,
        native_bootstrap_source_binding=admission['native_bootstrap_source_binding'],
        input_sha256=admission['input_sha256'], actual_solver_step_calls=0,
        solver_step_invocations_issued=0, original_particle_iteration_calls=0,
        numerical_underrelaxation_stage_calls=0, sampled_iterations=list(SELECTED_ITERATIONS),
        sampled_step_indices=sorted(sampled_step_indices(substeps)), steps=[], iteration_records=0,
        force_acquisition_qualified=False, numerical_profile_qualified=False,
        full_native_lab_qualified=False, causal_explanation_qualified=False,
        GPU_qualification=False, gpu_used=False, extra_observer_kernels_write_solver_inputs=False,
        cooperative_wall_budget_s=WORKER_BUDGET_S, input_body_qd_convention='zero before public BODY_Q notification',
        intermediate_state_scope='last iteration every step plus selected iterations at fixed snapshot steps; not all native intermediate states')
    save(output / 'admission.json', report)
    started = time.monotonic()
    try:
        wp.config.kernel_cache_dir = str(output / 'warp-cpu-cache')
        wp.init(); wp.set_device('cpu'); newton.use_coord_layout_targets = True
        report['actual_Warp_device'] = str(wp.get_device())
        report['visible_CUDA_devices'] = [str(d) for d in wp.get_cuda_devices()]
        if report['actual_Warp_device'] != 'cpu' or report['visible_CUDA_devices']:
            raise ValueError('Unexpected visible CUDA device')
        job = admission['construction_job']; x, y, z = job['dimensions_m']
        mu = 50000. / 2.6; lam = 50000. * .3 / (1.3 * .4)
        builder = newton.ModelBuilder(); builder.gravity = wp.vec3(0., 0., 0.); builder.begin_world()
        builder.add_soft_grid(pos=wp.vec3(-x / 2, -y / 2, .0003), rot=wp.quat_identity(),
            vel=wp.vec3(0., 0., 0.), dim_x=5, dim_y=5, dim_z=5,
            cell_x=x / 5, cell_y=y / 5, cell_z=z / 5,
            density=job['mass_kg'] / (x * y * z), k_mu=mu, k_lambda=lam,
            k_damp=.2, particle_radius=.0003)
        shape_cfg = newton.ModelBuilder.ShapeConfig(density=1000., ke=1e6, kd=.001, kf=100., mu=.05)
        upper, _ = position_at_step(0, substeps, z)
        for name, centre in (('lower', -.003), ('upper', upper)):
            body = builder.add_body(xform=wp.transform(wp.vec3(0., 0., centre), wp.quat_identity()),
                                    is_kinematic=True, label=name)
            builder.add_shape_box(body, hx=max(.035, x), hy=max(.035, y), hz=.003, cfg=shape_cfg)
        builder.end_world(); builder.color(); model = builder.finalize(device='cpu')
        model.soft_contact_ke = 1e6; model.soft_contact_kd = .001; model.soft_contact_mu = .05
        # Use the actual float32 rest-height readback for the TRUE8% stroke.
        z = float(np.ptp(arrays_of(model.particle_q)[:, 2]))
        initial_pose = arrays_of(model.body_q)
        initial_pose[1, 2] = position_at_step(0, substeps, z)[0]
        model.body_q.assign(initial_pose)
        state = model.state(); other = model.state(); control = model.control()
        report['actual_rest_height_m'] = z
        rest, tets = arrays_of(state.particle_q), arrays_of(model.tet_indices)
        actual = dict(rest_positions_m=rest, tetrahedra=tets,
            **{name: arrays_of(getattr(model, name)) for name in MODEL_KEYS})
        actual['particle_color_groups'] = np.concatenate([arrays_of(g) for g in model.particle_color_groups])
        actual['particle_color_group_sizes'] = np.asarray([g.size for g in model.particle_color_groups], dtype=np.int64)
        counts = {name: int(getattr(model, name)) for name in ('particle_count', 'tet_count', 'body_count',
            'spring_count', 'tri_count', 'edge_count', 'shape_count')}
        report['actual_model_counts'] = counts
        if (counts['particle_count'] != 216 or counts['tet_count'] != 625 or counts['body_count'] != 2
                or counts['spring_count'] or np.any(actual['tri_materials'])
                or np.any(actual['edge_bending_properties']) or np.any(actual['body_flags'] != 2)
                or np.any(actual['particle_inv_mass'] <= 0) or np.any(actual['particle_flags'] != 1)
                or np.any(actual['gravity'])):
            np.savez_compressed(output / 'actual-model.npz', **actual)
            raise ValueError('Actual model violates the bounded unpinned zero-gravity solid contract')
        pipeline = newton.CollisionPipeline(model, soft_contact_margin=.001, soft_contact_max=CAPACITY)
        contacts = pipeline.contacts(); active_step = -1; last_iteration = None
        detailed_steps = sampled_step_indices(substeps)

        def contact_arrays(solver, contact):
            count = int(contact.soft_contact_count.numpy()[0])
            # Full buffers/count retained on overflow; no silent clipping is eligible.
            take = count if 0 <= count <= CAPACITY else CAPACITY
            return dict(contact_count=np.asarray(count, dtype=np.int64),
                **{name: arrays_of(getattr(contact, 'soft_' + name))[:take] for name in CONTACT_KEYS},
                **{name: arrays_of(getattr(solver, name))[:take] for name in COEFFICIENT_KEYS},
                friction_epsilon=np.asarray(float(solver.friction_epsilon)))

        class ObservedSolver(SolverVBD):
            def _solve_particle_iteration(self, state_in, state_out, contact, h, iter_num):
                nonlocal last_iteration
                selected = iter_num == iterations - 1 or (active_step in detailed_steps
                    and iter_num in SELECTED_ITERATIONS)
                detailed = active_step in detailed_steps and iter_num in SELECTED_ITERATIONS
                q_before = arrays_of(state_in.particle_q) if selected else None
                oldD = wp.clone(self.particle_displacements)
                super()._solve_particle_iteration(state_in, state_out, contact, h, iter_num)
                report['original_particle_iteration_calls'] += 1
                guard = dict(body_q=state_in.body_q, body_qd=state_in.body_qd,
                    body_history=self.body_q_prev, particle_anchor=self.particle_q_prev,
                    inertia=self.inertia, forces=self.particle_forces,
                    hessians=self.particle_hessians, penalty=self.body_particle_contact_penalty_k)
                original = None
                prefix = f'iterations/step-{active_step:06d}-iteration-{iter_num:03d}'
                if selected:
                    original = dict(original_q_before_m=q_before,
                        original_q_after_m=arrays_of(state_in.particle_q),
                        displacement_before_m=arrays_of(oldD),
                        original_displacement_after_m=arrays_of(self.particle_displacements),
                        collision_reference_m=arrays_of(self.pos_prev_collision_detection),
                        **{'guard_before_' + n: arrays_of(v) for n, v in guard.items()})
                    np.savez_compressed(output / (prefix + '-original.npz'), **original)
                wp.launch(underrelax_cumulative_displacement, dim=216,
                    inputs=[FACTOR, oldD, self.particle_displacements, self.pos_prev_collision_detection],
                    outputs=[self.particle_displacements, state_in.particle_q], device='cpu')
                wp.copy(state_out.particle_q, state_in.particle_q)
                report['numerical_underrelaxation_stage_calls'] += 1
                if not selected:
                    return
                raw = dict(**original, dt_s=np.asarray(h), relaxed_q_m=arrays_of(state_in.particle_q),
                    relaxed_displacement_m=arrays_of(self.particle_displacements),
                    state_out_q_m=arrays_of(state_out.particle_q), numerical_factor=np.asarray(FACTOR),
                    q_before_m=q_before, q_after_m=arrays_of(state_in.particle_q),
                    previous_m=arrays_of(self.particle_q_prev), particle_anchor_m=arrays_of(self.particle_q_prev),
                    inertia_m=arrays_of(self.inertia), consumed_body_q=arrays_of(state_in.body_q),
                    consumed_body_qd=arrays_of(state_in.body_qd), consumed_body_history=arrays_of(self.body_q_prev),
                    **{'guard_after_' + n: arrays_of(v) for n, v in guard.items()}, **contact_arrays(self, contact))
                # Preserve actual contact/method evidence before overflow or observer checks.
                np.savez_compressed(output / (prefix + '.npz'), **raw)
                bounded_contacts(int(raw['contact_count']), raw['contact_indices'], raw['contact_shape'], CAPACITY)
                if detailed:
                    protected = dict(q=state_in.particle_q, qd=state_in.particle_qd,
                        displacements=self.particle_displacements, **guard)
                    before = {n: arrays_of(v) for n, v in protected.items()}
                    f = wp.zeros(216, dtype=wp.vec3, device='cpu'); H = wp.zeros(216, dtype=wp.mat33, device='cpu')
                    for color in range(len(model.particle_color_groups)):
                        wp.launch(pk.accumulate_particle_body_contact_force_and_hessian, dim=contact.soft_contact_max,
                            inputs=[h, color, self.particle_q_prev, state_in.particle_q, model.particle_colors,
                                self.friction_epsilon, model.particle_radius, contact.soft_contact_indices,
                                contact.soft_contact_count, contact.soft_contact_max,
                                self.body_particle_contact_penalty_k, self.body_particle_contact_material_ke,
                                self.body_particle_contact_material_kd, self.body_particle_contact_material_mu,
                                model.shape_body, state_in.body_q, self.body_q_prev, state_in.body_qd, model.body_com,
                                contact.soft_contact_shape, contact.soft_contact_body_pos, contact.soft_contact_body_vel,
                                contact.soft_contact_normal, model.shape_margin, contact.soft_contact_barycentric],
                            outputs=[f, H], device='cpu')
                    elastic = wp.zeros(216, dtype=wp.vec3, device='cpu'); damped = wp.zeros_like(elastic)
                    matH = wp.zeros(216, dtype=wp.mat33, device='cpu')
                    wp.launch(observe_tetrahedral_force, dim=216,
                        inputs=[self.particle_q_prev, state_in.particle_q, model.tet_indices,
                            model.tet_poses, model.tet_materials, h], outputs=[elastic, damped, matH], device='cpu')
                    raw.update(elastic_N=arrays_of(elastic), damped_elastic_N=arrays_of(damped),
                        damped_hessian_N_m=arrays_of(matH), contact_N=arrays_of(f), contact_hessian_N_m=arrays_of(H),
                        mass_kg=arrays_of(model.particle_mass), inverse_mass_kg_inv=arrays_of(model.particle_inv_mass),
                        flags=arrays_of(model.particle_flags),
                        **{'observer_guard_before_' + n: a for n, a in before.items()},
                        **{'observer_guard_after_' + n: arrays_of(v) for n, v in protected.items()})
                np.savez_compressed(output / (prefix + '.npz'), **raw)
                row = dict(step=active_step, iteration=iter_num, path=prefix + '.npz',
                    sha256=sha(output / (prefix + '.npz')), original_path=prefix + '-original.npz',
                    original_sha256=sha(output / (prefix + '-original.npz')), detailed_observer=detailed,
                    status='raw_retained_validation_pending')
                journal(output / 'iterations.jsonl', row)
                report['iteration_records'] += 1
                last_iteration = raw
                # Validation follows raw persistence, including unexpected states.
                bounded_contacts(int(raw['contact_count']), raw['contact_indices'], raw['contact_shape'], CAPACITY)
                if any(not np.array_equal(raw['guard_before_' + n], raw['guard_after_' + n]) for n in guard):
                    raise ValueError('Numerical stage altered an undeclared input/buffer')
                method_raw = dict(raw, **{'guard_' + n: raw['guard_before_' + n] for n in guard})
                verify_relaxation_state(method_raw, FACTOR)
                if detailed and any(not np.array_equal(before[n], raw['observer_guard_after_' + n]) for n in protected):
                    raise ValueError('Private observer altered a solver input/buffer')

        solver = ObservedSolver(model, iterations=iterations, particle_enable_self_contact=False,
            particle_enable_tile_solve=False, rigid_contact_hard=False,
            rigid_body_particle_contact_buffer_size=CAPACITY)
        if solver.integrate_with_external_rigid_solver:
            raise ValueError('Only internal kinematic rigid coupling is declared')
        actual.update(initial_particle_q_m=arrays_of(state.particle_q),
            initial_particle_qd_m_s=arrays_of(state.particle_qd), initial_body_q=arrays_of(state.body_q),
            initial_body_qd=arrays_of(state.body_qd), initial_solver_body_history=arrays_of(solver.body_q_prev))
        # Actual planar initial contact-reference proof, including float32 placements.
        lower_top = float(actual['initial_body_q'][0, 2] + actual['shape_scale'][0, 2])
        upper_bottom = float(actual['initial_body_q'][1, 2] - actual['shape_scale'][1, 2])
        gaps = np.stack([rest[:, 2].astype(float) - lower_top - actual['particle_radius'].astype(float),
            upper_bottom - rest[:, 2].astype(float) - actual['particle_radius'].astype(float)], axis=1)
        actual['initial_planar_gaps_m'] = gaps
        actual['initial_penalty_reference_J'] = np.asarray(.5e6 * np.sum(np.maximum(-gaps, 0.) ** 2))
        np.savez_compressed(output / 'actual-model.npz', **actual)
        if float(actual['initial_penalty_reference_J']) > 1e-12 or float(np.maximum(-gaps, 0.).max()) > 1e-8:
            raise ValueError('Actual initial reference has nonzero contact preload')
        if (not np.array_equal(actual['initial_particle_q_m'], rest)
                or np.any(actual['initial_particle_qd_m_s']) or np.any(actual['initial_body_qd'])):
            raise ValueError('Declared fresh rest and zero velocity initial state absent')
        mapping = wp.array([0, 1], dtype=int, device='cpu'); public = wp.zeros(2, dtype=wp.spatial_vector, device='cpu')
        legacy = wp.zeros_like(public); corrected = wp.zeros_like(public)
        previous_body = arrays_of(state.body_q); previous_wrench = np.zeros((2, 6))
        work_left = work_right = work_trapezoid = 0.; rows = []
        initial_energy = elastic_evidence(rest, tets, actual['tet_poses'], actual['tet_materials'])
        report['initial_energy_evidence'] = initial_energy
        report['initial_kinetic_J'] = float(.5 * np.sum(actual['particle_mass'][:, None] * actual['initial_particle_qd_m_s'] ** 2))
        for active_step in range(cfg['steps']):
            if time.monotonic() - admission['matrix_started_monotonic_s'] > MATRIX_BUDGET_S:
                report['status'] = 'incomplete_cooperative_matrix_wall_budget'; break
            if time.monotonic() - started > WORKER_BUDGET_S:
                report['status'] = 'incomplete_cooperative_wall_budget'; break
            upper, phase = position_at_step(active_step, substeps, z)
            pose = arrays_of(state.body_q); pose[0, :3] = [0., 0., -.003]; pose[1, :3] = [0., 0., upper]
            state.body_q.assign(pose); state.body_qd.zero_()
            before = dict(input_q_m=arrays_of(state.particle_q), input_qd_m_s=arrays_of(state.particle_qd),
                input_body_q=arrays_of(state.body_q), input_body_qd=arrays_of(state.body_qd),
                history_before_notify=arrays_of(solver.body_q_prev))
            solver.coupling_notify_input_state_update(state, newton.StateFlags.BODY_Q, dt=dt)
            before.update(history_after_notify=arrays_of(solver.body_q_prev),
                input_body_qd_after_notify=arrays_of(state.body_qd))
            velocity = wp.clone(state.body_qd)
            state.clear_forces(); pipeline.collide(state, contacts)
            before['input_particle_force_N'] = arrays_of(state.particle_f)
            report['solver_step_invocations_issued'] += 1; report['pending_solver_step_index'] = active_step
            save(output / 'qualification.json', report)
            solver.step(state, other, control, contacts, dt)
            state, other = other, state
            report['actual_solver_step_calls'] += 1; report['pending_solver_step_index'] = None
            if last_iteration is None:
                raise ValueError('Actual final iteration evidence absent')
            consumed = wp.array(last_iteration['consumed_body_history'], dtype=wp.transform, device='cpu')
            tail = [state.body_qd, model.body_com, float(solver.friction_epsilon),
                solver.body_particle_contact_penalty_k, solver.body_particle_contact_material_kd,
                solver.body_particle_contact_material_mu, contacts.soft_contact_count, contacts.soft_contact_indices,
                contacts.soft_contact_barycentric, contacts.soft_contact_shape, contacts.soft_contact_body_pos,
                contacts.soft_contact_body_vel, contacts.soft_contact_normal, model.shape_margin, model.shape_body]
            for history, destination in ((consumed, corrected), (solver.body_q_prev, legacy)):
                destination.zero_()
                wp.launch(harvest, dim=contacts.soft_contact_max,
                    inputs=[dt, mapping, state.particle_q, solver.particle_q_prev, model.particle_radius,
                        state.body_q, history] + tail, outputs=[destination], device='cpu')
            solver.coupling_harvest_proxy_wrenches(mapping, public, body_qd_before=velocity,
                state=other, state_out=state, contacts=contacts, dt=dt)
            raw = dict(**before, output_q_m=arrays_of(state.particle_q), output_qd_m_s=arrays_of(state.particle_qd),
                output_body_q=arrays_of(state.body_q), output_body_qd=arrays_of(state.body_qd),
                finalized_body_history=arrays_of(solver.body_q_prev),
                public_wrench=arrays_of(public), corrected_consumed_history_wrench=arrays_of(corrected),
                legacy_postfinalize_wrench=arrays_of(legacy), **last_iteration)
            raw_path = f'steps/step-{active_step:06d}.npz'
            np.savez_compressed(output / raw_path, **raw)
            row = dict(step=active_step, drive_time_s=active_step * dt, acquisition_time_s=(active_step + 1) * dt,
                phase=phase, path=raw_path, sha256=sha(output / raw_path),
                issued_calls=report['solver_step_invocations_issued'], returned_calls=report['actual_solver_step_calls'],
                original_iteration_calls=report['original_particle_iteration_calls'],
                relaxation_stage_calls=report['numerical_underrelaxation_stage_calls'], elapsed_wall_s=time.monotonic() - started)
            # Persist raw/clock before any derived nonfinite/quality assertions.
            journal(output / 'steps.jsonl', dict(row, status='raw_retained_metrics_pending'))
            e = elastic_evidence(raw['output_q_m'], tets, actual['tet_poses'], actual['tet_materials'])
            wrench = raw['public_wrench'].astype(float); body = raw['output_body_q'].astype(float)
            displacement = body[:, :3] - previous_body[:, :3]
            work_left -= float(np.sum(previous_wrench[:, :3] * displacement))
            work_right -= float(np.sum(wrench[:, :3] * displacement))
            work_trapezoid -= float(np.sum(.5 * (previous_wrench[:, :3] + wrench[:, :3]) * displacement))
            row.update(**e, public_wrench=wrench.tolist(), work_left_J=work_left, work_right_J=work_right,
                work_trapezoid_J=work_trapezoid,
                kinetic_J=float(.5 * np.sum(actual['particle_mass'][:, None] * raw['output_qd_m_s'].astype(float) ** 2)),
                public_corrected_max_difference=float(np.abs(wrench - raw['corrected_consumed_history_wrench']).max()))
            rows.append(row); previous_body = body; previous_wrench = wrench
            report['steps'] = rows
            save(output / 'qualification.json', report)
        unchanged = (verify_copies(output / 'sources', sources)
            and verify_copies(shared / 'frozen', admission['input_sha256'])
            and before_owned == {str(p.relative_to(ROOT)) for p in owned_modules()}
            and all(sha(p) == h for p, h in runtime['runtime_file_sha256'].items()))
        report.update(source_and_input_bytes_unchanged=unchanged, wall_seconds=time.monotonic() - started,
            actual_model_artifact=dict(path='actual-model.npz', sha256=sha(output / 'actual-model.npz')),
            step_journal_artifact=dict(path='steps.jsonl', sha256=sha(output / 'steps.jsonl')),
            iteration_journal_artifact=dict(path='iterations.jsonl', sha256=sha(output / 'iterations.jsonl')))
        if report['status'] not in ('incomplete_cooperative_wall_budget', 'incomplete_cooperative_matrix_wall_budget'):
            if (not unchanged or len(rows) != cfg['steps']
                    or report['solver_step_invocations_issued'] != cfg['steps']
                    or report['original_particle_iteration_calls'] != cfg['steps'] * iterations
                    or report['numerical_underrelaxation_stage_calls'] != cfg['steps'] * iterations):
                raise ValueError('Whole short-cycle execution/source/count closure failed')
            report['attributed_summary'] = attributed_summary(rows, substeps, job['mass_kg'], float(actual['particle_mass'].sum()))
            report['status'] = 'completed_diagnostic_unqualified'
    except BaseException as exc:
        report.update(status='failed_runtime', error=repr(exc), wall_seconds=time.monotonic() - started)
        raise
    finally:
        save(output / 'qualification.json', report)
    return 0 if report['status'] == 'completed_diagnostic_unqualified' else 1


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--substeps', type=int)
    parser.add_argument('--iterations', type=int)
    parser.add_argument('--captured-input', type=Path)
    args = parser.parse_args()
    if os.environ.get('CUDA_VISIBLE_DEVICES') != '' or os.environ.get('PYTHONNOUSERSITE') != '1':
        raise ValueError('Explicit hidden CUDA and disabled user site required')
    if args.substeps is not None:
        if args.iterations is None or args.captured_input is None:
            parser.error('Worker requires fixed iterations and frozen input folder')
        return case(args.output.resolve(), args.substeps, args.iterations, args.captured_input.resolve())
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    inputs, job = freeze_inputs(output)
    bootstrap_binding, bootstrap_pins = freeze_native_bootstrap(output, inputs)
    inputs.update(bootstrap_pins); inputs.update(freeze_failure141(output))
    sources = source_snapshot(output / 'sources')
    inputs.update(freeze_software_gate(output, sources, bootstrap_binding))
    admission = dict(schema_version='native-contact-short-cycle-cpu-admission-2', scope=__doc__,
        declaration=declaration(), construction_job=job, input_sha256=inputs, source_sha256=sources,
        native_bootstrap_source_binding=bootstrap_binding,
        matrix_started_monotonic_s=time.monotonic(),
        total_physical_step_budget=MAX_SDK_CALLS, maximum_original_particle_iterations=MAX_ORIGINAL_ITERATIONS,
        created_utc=datetime.now(timezone.utc).isoformat(),
        wall_budget_check='cooperative between SDK calls/cases only; never a timeout signal/kill/restart',
        explicit_cleanup_policy='Shared owner may forward explicit user/parent interruption and exception cleanup; any such event fails the diagnostic, stops the matrix and never triggers retry',
        runtime_executable=str(INTERPRETER.resolve()))
    save(output / 'admission.json', admission)
    started = admission['matrix_started_monotonic_s']; records = []; outcomes = {}
    for s, i in PROFILES:
        if time.monotonic() - started > MATRIX_BUDGET_S:
            break
        cfg = profile(s, i); label = cfg['label']
        command = [str(INTERPRETER), '-X', 'faulthandler', '-u', str(Path(__file__).resolve()),
            '--output', str(output / label), '--substeps', str(s), '--iterations', str(i),
            '--captured-input', str(output)]
        record = run_owned(command, output / ('owner-' + label), cwd=ROOT)
        records.append(dict(label=label, record=record))
        path = output / label / 'qualification.json'
        if path.is_file(): outcomes[label] = json.loads(path.read_text())
        save(output / 'progress.json', dict(status='running', completed_cases=list(outcomes),
            actual_solver_step_calls=sum(v.get('actual_solver_step_calls', 0) for v in outcomes.values()),
            numerical_assessment='producer attributed values only; independent assessment pending'))
        if not may_run_next_predeclared_factor(record):
            break
    calls = sum(v.get('actual_solver_step_calls', 0) for v in outcomes.values())
    issued = sum(v.get('solver_step_invocations_issued', 0) for v in outcomes.values())
    count_iterations = sum(v.get('original_particle_iteration_calls', 0) for v in outcomes.values())
    complete = (len(records) == len(outcomes) == 4 and calls == issued == MAX_SDK_CALLS
        and count_iterations == MAX_ORIGINAL_ITERATIONS
        and all(clean_owned_exit(v['record']) for v in records)
        and all(v['status'] == 'completed_diagnostic_unqualified' for v in outcomes.values())
        and verify_copies(output / 'frozen', inputs) and verify_copies(output / 'sources', sources))
    result = dict(schema_version='native-contact-short-cycle-cpu-probe-2',
        status='completed_diagnostic_unqualified' if complete else 'incomplete_or_failed',
        diagnostic_capture_complete=bool(complete), declaration=declaration(),
        actual_solver_step_calls=calls, solver_step_invocations_issued=issued,
        original_particle_iteration_calls=count_iterations,
        case_status={k: v['status'] for k, v in outcomes.items()},
        case_qualification_sha256={k: sha(output / k / 'qualification.json') for k in outcomes},
        owned_worker_receipts=['owner-' + v['label'] + '/owner.json' for v in records],
        input_sha256=inputs, source_sha256=sources, wall_seconds=time.monotonic() - started,
        force_acquisition_qualified=False, numerical_profile_qualified=False,
        full_native_lab_qualified=False, causal_explanation_qualified=False,
        GPU_qualification=False, eligible_protocol_ids=[], scope=__doc__)
    save(output / 'qualification.json', result)
    save(output / 'progress.json', dict(status=result['status'], numerical_assessment='independent assessment required'))
    return 0 if complete else 1


if __name__ == '__main__':
    raise SystemExit(main())
