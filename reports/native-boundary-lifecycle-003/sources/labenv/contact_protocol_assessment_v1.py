"""Independent CPU assessment of retained native contact-protocol acquisitions.

The producer's accounting function is never called. Nodal energy, kinetic
energy, work, initial-state reference and numerical gates are reconstructed from
the NPZ arrays. Contact counts/potential remain attributed GPU aggregates: this
module does not independently reconstruct individual contact records or certify
an empirical material, a mobile workflow, fracture, plasticity or general safety.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

import numpy as np

SCHEMA = 'contact-protocol-independent-assessment-1'
PROTOCOL_IDS = ('original-linear', 'slower-linear', 'slowest-linear', 'seated-smooth')
PROFILES = ((32, 96), (64, 96))
RUNTIME = {'newton': '1.5.2', 'warp-lang': '1.16.0'}
PARAMETERS = ('dimensions_m', 'mass_kg', 'young_pa', 'poisson', 'max_strain', 'cells')
ACCEPTANCE = dict(provider_work_energy_ratio=[.8, 1.2], max_hold_force_imbalance=.05,
    min_deformation_determinant=.1, finest_two_energy_relative_change_lt=.02,
    finest_two_reaction_relative_change_lt=.02, finest_two_work_relative_change_lt=.02)
SOURCES = {
    'scripts/probe_native_contact_protocols_v1.py', 'labenv/spatial_process_protocol_v1.py',
    'labenv/spatial_protocol_kernels_v1.py', 'labenv/contact_protocol_v1.py',
    'labenv/contact_microstate_evidence_v1.py', 'labenv/spatial_process_kernels.py',
    'labenv/spatial_fem.py', 'labenv/owned_lease_command_v1.py',
    'labenv/graph_replay_equivalence_v1.py', 'labenv/gpu_lease.py',
    'labenv/owned_command.py', 'labenv/owned_job_dependency.py',
    'labenv/contact_baseline_closure_v1.py', 'labenv/native_spatial_profile_v1.py',
    'labenv/spatial_process_refined_v2.py'}
ARRAY_FIELDS = {
    'node_q_m', 'node_qd_m_s', 'body_q', 'body_qd', 'body_f', 'work_J',
    'contact_potential_J', 'maximum_penetration_m', 'contact_count',
    'unsupported_contact_count', 'penalty_min_N_m', 'penalty_max_N_m',
    'rest_positions_m', 'tetrahedra', 'particle_mass_kg', 'initial_body_q',
    'initial_body_qd', 'initial_node_q_m', 'initial_node_qd_m_s',
    'particle_radius_m', 'shape_body', 'shape_margin_m', 'particle_world',
    'body_world', 'upper_ids', 'lower_ids'}


def require(value, message):
    if not value:
        raise ValueError(message)


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def confined(path, root):
    path, root = Path(path).resolve(), Path(root).resolve()
    require(path.is_relative_to(root), 'Evidence escaped its exact retained root')
    return path


def close_array(actual, expected, label, *, rtol=2e-5, atol=2e-8):
    a, b = np.asarray(actual), np.asarray(expected)
    require(a.shape == b.shape and np.isfinite(a).all() and np.isfinite(b).all()
            and np.allclose(a, b, rtol=rtol, atol=atol), label)


def protocol_spec(protocol):
    """Independent declaration of the admitted four machine trajectories."""
    values = {
        'original-linear': (.2, 0., 0., .5, .4, .5, .4, False),
        'slower-linear': (.2, 0., 0., 1., .4, 1., .4, False),
        'slowest-linear': (.2, 0., 0., 2., .4, 2., .4, False),
        'seated-smooth': (.2, .2, .1, .5, .4, .4, .2, True)}
    require(protocol in values, 'Unknown contact protocol')
    keys = ('warmup_s', 'approach_s', 'dwell_s', 'load_s', 'hold_s', 'return_s', 'settle_s', 'smooth')
    result = dict(schema_version='native-contact-protocol-1', protocol_id=protocol,
                  **dict(zip(keys, values[protocol])))
    start = sum(result[k] for k in keys[:4])
    result.update(total_s=round(sum(values[protocol][:7]), 12), hold_start_s=round(start, 12),
        hold_end_s=round(start + result['hold_s'], 12),
        hold_sample_window_s=[round(start + .15, 12), round(start + .35, 12)],
        work_reference='initial state; all approach, seating and contact work retained',
        control_mode='position trajectory; no force-controlled preload', material_or_acceptance_changed=False)
    return result


def platen_position(times, initial, seat, final, spec):
    """Position at the actual drive's start-of-substep clock, in metres."""
    t = np.asarray(times, dtype=float) - spec['warmup_s']
    result = np.full(t.shape, initial)
    def blend(x):
        x = np.clip(x, 0., 1.)
        return x ** 3 * (10. - 15. * x + 6. * x * x) if spec['smooth'] else x
    start = initial
    if spec['approach_s']:
        mask = (t > 0) & (t < spec['approach_s'])
        result[mask] = initial + (seat - initial) * blend(t[mask] / spec['approach_s'])
        result[t >= spec['approach_s']] = seat
        t = t - spec['approach_s'] - spec['dwell_s']
        start = seat
    mask = (t > 0) & (t < spec['load_s'])
    result[mask] = start + (final - start) * blend(t[mask] / spec['load_s'])
    result[t >= spec['load_s']] = final
    t = t - spec['load_s'] - spec['hold_s']
    mask = (t >= 0) & (t < spec['return_s'])
    result[mask] = final + (initial - final) * blend(t[mask] / spec['return_s'])
    result[t >= spec['return_s']] = initial
    return result


def grid_tetrahedra(cells=5):
    """Independent coordinate/index construction of Newton's five-tet parity grid."""
    result = []
    def index(x, y, z): return (cells + 1) ** 2 * z + (cells + 1) * y + x
    patterns = (
        ((1, 2, 5, 0), (3, 0, 7, 2), (4, 7, 0, 5), (6, 5, 2, 7), (5, 2, 7, 0)),
        ((0, 1, 4, 3), (2, 3, 6, 1), (5, 4, 1, 6), (7, 6, 3, 4), (4, 1, 6, 3)))
    for z in range(cells):
        for y in range(cells):
            for x in range(cells):
                vertices = [index(x + a, y + b, z + c) for a, b, c in
                    ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1),
                     (0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1))]
                result.extend([[vertices[k] for k in tet] for tet in patterns[(x ^ y ^ z) & 1]])
    return np.asarray(result, dtype=np.int64)


def independent_series(rest, positions, velocities, tetrahedra, masses, young_pa, poisson,
                       upper_positions, upper_forces, initial_upper_z, contact_potential):
    """Reconstruct arithmetic without importing any production evidence function."""
    rest, q, v = [np.asarray(a, dtype=float) for a in (rest, positions, velocities)]
    tets = np.asarray(tetrahedra)
    mass, upper, forces, potential = [np.asarray(a, dtype=float) for a in
        (masses, upper_positions, upper_forces, contact_potential)]
    require(tets.dtype.kind in 'iu' and tets.ndim == 2 and tets.shape[1] == 4
        and np.all(tets >= 0) and np.all(tets < len(rest)), 'Valid integer tetrahedra required')
    n = len(q)
    require(n > 0 and rest.ndim == 2 and rest.shape[1] == 3 and q.shape == v.shape
        and q.shape[1:] == rest.shape and mass.shape == (len(rest),)
        and upper.shape == forces.shape == (n, 3) and potential.shape == (n,)
        and all(np.isfinite(a).all() for a in (rest, q, v, mass, upper, forces, potential))
        and np.all(mass > 0) and np.all(potential >= 0), 'Finite shape-consistent actual arrays required')
    require(type(young_pa) in (int, float) and math.isfinite(young_pa) and young_pa > 0
        and type(poisson) in (int, float) and math.isfinite(poisson) and 0 < poisson < .5,
        'Explicit finite elastic parameters required')
    r = rest[tets]
    reference = np.moveaxis(r[:, 1:] - r[:, :1], 1, 2)
    determinants = np.linalg.det(reference)
    require(np.all(np.abs(determinants) > 1e-15), 'Nondegenerate rest tetrahedra required')
    inverse = np.linalg.inv(reference)
    volumes = np.abs(determinants) / 6.
    mu = young_pa / (2. * (1. + poisson))
    bulk_lame = young_pa * poisson / ((1. + poisson) * (1. - 2. * poisson)) + mu
    energy, min_j, max_j = [], [], []
    for start in range(0, n, 96):
        p = q[start:start + 96, tets]
        deformation = np.swapaxes(p[:, :, 1:] - p[:, :, :1], 2, 3) @ inverse[None]
        jacobian = np.linalg.det(deformation)
        # Expanded stable Neo-Hookean form, with undeformed energy zero.
        delta = jacobian - 1.
        density = .5 * mu * (np.sum(deformation * deformation, axis=(2, 3)) - 3.) \
            - mu * delta + .5 * bulk_lame * delta * delta
        energy.extend(np.sum(density * volumes[None], axis=1))
        min_j.extend(jacobian.min(axis=1)); max_j.extend(jacobian.max(axis=1))
    kinetic = .5 * np.einsum('n,snc,snc->s', mass, v, v)
    previous_z = np.r_[initial_upper_z, upper[:-1, 2]]
    previous_force = np.r_[0., forces[:-1, 2]]
    work = np.cumsum(.5 * (previous_force + forces[:, 2]) * (previous_z - upper[:, 2]))
    energy = np.asarray(energy)
    result = dict(elastic_energy_J=energy, kinetic_energy_J=kinetic,
        independent_external_work_J=work, min_volume_ratio=np.asarray(min_j),
        max_volume_ratio=np.asarray(max_j),
        unexplained_energy_residual_J=work - energy - kinetic - potential,
        rest_volumes_m3=volumes)
    require(all(np.isfinite(a).all() for a in result.values()), 'Independent arithmetic produced nonfinite evidence')
    return result


def assess_arrays(arrays, jobs, protocol_id, substeps):
    """Strict two-world acquisition reconstruction; numerical rejection is data."""
    require(set(arrays) == ARRAY_FIELDS, 'All-and-only declared NPZ fields required')
    require(type(substeps) is int and substeps in (32, 64), 'Declared refinement profile required')
    require(isinstance(jobs, list) and len(jobs) == 2 and len({j['specimen_id'] for j in jobs}) == 2,
            'Two distinct actual loaded specimens required')
    spec = protocol_spec(protocol_id); n = round(spec['total_s'] * 60) * substeps
    shapes = dict(node_q_m=(n, 432, 3), node_qd_m_s=(n, 432, 3), body_q=(n, 4, 7),
        body_qd=(n, 4, 6), body_f=(n, 4, 6), rest_positions_m=(432, 3),
        tetrahedra=(1250, 4), particle_mass_kg=(432,), initial_body_q=(4, 7),
        initial_body_qd=(4, 6), initial_node_q_m=(432, 3), initial_node_qd_m_s=(432, 3),
        particle_radius_m=(432,), shape_body=(4,), shape_margin_m=(4,), particle_world=(432,),
        body_world=(4,), upper_ids=(2,), lower_ids=(2,))
    shapes.update({k: (n, 2) for k in ('work_J', 'contact_potential_J', 'maximum_penetration_m',
        'contact_count', 'unsupported_contact_count', 'penalty_min_N_m', 'penalty_max_N_m')})
    for key, shape in shapes.items():
        a = np.asarray(arrays[key])
        require(a.shape == shape and a.dtype.kind in 'iuf' and np.isfinite(a).all(),
                'Malformed/nonfinite actual array:' + key)
    for key in ('tetrahedra', 'contact_count', 'unsupported_contact_count', 'particle_world',
                'body_world', 'shape_body', 'upper_ids', 'lower_ids'):
        require(arrays[key].dtype.kind in 'iu', 'Integer native identity/count array required:' + key)
    for key, expected in [('upper_ids', [1, 3]), ('lower_ids', [0, 2]), ('body_world', [0, 0, 1, 1]),
                          ('shape_body', [0, 1, 2, 3]), ('particle_world', [0] * 216 + [1] * 216)]:
        require(np.array_equal(arrays[key], expected), 'Exact native world/body assignment required:' + key)
    for key in ('contact_potential_J', 'maximum_penetration_m', 'contact_count', 'unsupported_contact_count'):
        require(np.all(arrays[key] >= 0), 'Negative contact diagnostic:' + key)
    require(np.all(arrays['unsupported_contact_count'] <= arrays['contact_count']), 'Contact count subset is invalid')
    require(np.all(arrays['penalty_min_N_m'] >= 0)
        and np.all(arrays['penalty_max_N_m'] >= arrays['penalty_min_N_m']), 'Contact penalty bounds invalid')
    zero_count = arrays['contact_count'] == 0
    for key in ('contact_potential_J', 'maximum_penetration_m', 'penalty_min_N_m', 'penalty_max_N_m'):
        require(np.all(arrays[key][zero_count] == 0), 'Zero-contact aggregate is nonzero:' + key)
    close_array(arrays['particle_radius_m'], np.full(432, .0003), 'Declared particle radius changed', rtol=1e-6, atol=1e-11)
    close_array(arrays['initial_node_q_m'], arrays['rest_positions_m'], 'Initial nodes are not actual rest', rtol=0, atol=0)
    close_array(arrays['initial_node_qd_m_s'], np.zeros((432, 3)), 'Nonzero initial specimen velocity', rtol=0, atol=1e-12)
    close_array(arrays['initial_body_qd'], np.zeros((4, 6)), 'Nonzero initial platen velocity', rtol=0, atol=1e-12)
    require(np.all(arrays['shape_margin_m'] >= 0), 'Negative initial shape margins are outside the declared geometry')
    close_array(arrays['body_q'][:, :, 3:], np.broadcast_to([0., 0., 0., 1.], (n, 4, 4)),
                'Platen quaternion changed', rtol=0, atol=1e-7)
    close_array(arrays['initial_body_q'][:, 3:], np.broadcast_to([0., 0., 0., 1.], (4, 4)),
                'Initial platen quaternion changed', rtol=0, atol=0)
    dt = 1. / (60 * substeps); worlds = []
    for start in range(0, n, 96):
        q = arrays['node_q_m'][start:start + 96].astype(float)
        previous = np.concatenate((arrays['initial_node_q_m'][None] if start == 0
            else arrays['node_q_m'][start - 1:start], arrays['node_q_m'][start:start + len(q) - 1]), axis=0)
        close_array(arrays['node_qd_m_s'][start:start + 96], (q - previous) / dt,
                    'Actual nodal velocity is inconsistent with SDK BDF1 state history', rtol=2e-5, atol=2e-8)
    expected_tets = {tuple(sorted(t)) for t in grid_tetrahedra().tolist()}
    for world, job in enumerate(jobs):
        require(set(job) == {'specimen_id', *PARAMETERS} and job['cells'] == 5
            and job['young_pa'] == 50000. and job['poisson'] == .3 and job['max_strain'] == .08,
            'Exact admitted solid material, geometry resolution and strain required')
        dims = np.asarray(job['dimensions_m'], dtype=float)
        require(dims.shape == (3,) and np.isfinite(dims).all() and np.all((dims >= .02) & (dims <= .08))
            and type(job['mass_kg']) in (int, float) and math.isfinite(job['mass_kg']) and .001 <= job['mass_kg'] <= .1,
            'Finite declared dimensions/mass required')
        lo, hi = world * 216, (world + 1) * 216
        origin = np.array([world * .25, 0., 0.]); lower, upper = 2 * world, 2 * world + 1
        rest = arrays['rest_positions_m'][lo:hi].astype(float)
        expected_rest = np.asarray([[origin[0] - dims[0] / 2 + x * dims[0] / 5,
            -dims[1] / 2 + y * dims[1] / 5, .0003 + z * dims[2] / 5]
            for z in range(6) for y in range(6) for x in range(6)])
        close_array(rest, expected_rest, 'Actual ordered solid grid differs from loaded dimensions', rtol=1e-6, atol=3e-8)
        tets = arrays['tetrahedra'][world * 625:(world + 1) * 625] - lo
        require(np.all(tets >= 0) and np.all(tets < 216)
            and {tuple(sorted(t)) for t in tets.tolist()} == expected_tets,
            'Actual mesh is not the complete independent five-tet parity topology')
        initial = float(dims[2] + .0006 + .003 + .003)
        seat = float(dims[2] + .0006 + .003)
        final = float(.003 + (dims[2] + .0006) * (1. - .08))
        close_array(arrays['initial_body_q'][lower, :3], origin + [0., 0., -.003], 'Initial lower platen changed', rtol=0, atol=3e-8)
        close_array(arrays['initial_body_q'][upper, :3], origin + [0., 0., initial], 'Initial upper platen changed', rtol=0, atol=3e-8)
        close_array(arrays['body_q'][:, lower, :3], np.broadcast_to(origin + [0., 0., -.003], (n, 3)),
                    'Lower platen moved', rtol=0, atol=3e-8)
        close_array(arrays['body_q'][:, upper, :2], np.broadcast_to(origin[:2], (n, 2)),
                    'Upper platen moved sideways', rtol=0, atol=3e-8)
        expected_z = platen_position(np.arange(n) * dt, initial, seat, final, spec)
        close_array(arrays['body_q'][:, upper, 2], expected_z, 'Actual platen did not execute the declared trajectory', rtol=0, atol=8e-8)
        lower_top = float(arrays['initial_body_q'][lower, 2] + .003)
        upper_bottom = float(arrays['initial_body_q'][upper, 2] - .003)
        lower_depth = np.maximum(arrays['particle_radius_m'][lo:hi].astype(float) + arrays['shape_margin_m'][lower]
            - (rest[:, 2] - lower_top), 0.)
        upper_depth = np.maximum(arrays['particle_radius_m'][lo:hi].astype(float) + arrays['shape_margin_m'][upper]
            - (upper_bottom - rest[:, 2]), 0.)
        initial_contact = float(.5e6 * (np.sum(lower_depth ** 2) + np.sum(upper_depth ** 2)))
        require(max(lower_depth.max(), upper_depth.max()) <= 1e-8 and initial_contact <= 1e-10,
                'Initial contact energy/penetration reference not established')
        series = independent_series(rest, arrays['node_q_m'][:, lo:hi], arrays['node_qd_m_s'][:, lo:hi],
            tets, arrays['particle_mass_kg'][lo:hi], job['young_pa'], job['poisson'],
            arrays['body_q'][:, upper, :3], arrays['body_f'][:, upper, :3], initial,
            arrays['contact_potential_J'][:, world])
        density = job['mass_kg'] / float(np.prod(dims))
        require(math.isclose(float(series['rest_volumes_m3'].sum()), float(np.prod(dims)), rel_tol=2e-5),
                'Rest elements do not occupy the declared solid volume')
        expected_mass = np.zeros(216)
        for corner in range(4): np.add.at(expected_mass, tets[:, corner], series['rest_volumes_m3'] * density / 4.)
        close_array(arrays['particle_mass_kg'][lo:hi], expected_mass, 'Actual nodal masses disagree with loaded mass/density', rtol=2e-5, atol=1e-12)
        saved = arrays['work_J'][:, world].astype(float)
        work_matches = bool(np.allclose(saved, series['independent_external_work_J'], rtol=2e-5, atol=2e-8))
        # A work-reconstruction failure is preserved numerical acquisition evidence,
        # rather than promoted to a numerically valid compression result.
        worlds.append(dict(world=world, specimen_id=job['specimen_id'], series=series,
            initial_contact_penalty_potential_J=initial_contact, all_substep_work_matches=work_matches,
            maximum_initial_penetration_m=float(max(lower_depth.max(), upper_depth.max())),
            lower_top_m=lower_top, upper_bottom_m=upper_bottom,
            maximum_work_reconstruction_error_J=float(np.max(np.abs(saved - series['independent_external_work_J']))),
            unsupported_nonvertex_contact_records=int(arrays['unsupported_contact_count'][:, world].sum()),
            actual_substeps=n, dt_s=dt))
    return worlds


def assess_batch(folder, jobs, protocol_id, substeps, *, root=None):
    """Read every raw acquisition, compare saved arithmetic and return summaries."""
    folder = Path(folder).resolve(); root = Path(root).resolve() if root else folder
    artifacts = {}
    def capture(path):
        path = confined(path, folder)
        artifacts[str(path.relative_to(root))] = digest(path)
        return path
    def read_json(path):
        return json.loads(capture(path).read_bytes(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON:' + value)))
    batch = read_json(folder / 'batch.json'); spec = protocol_spec(protocol_id)
    require(batch.get('inputs') == jobs and batch.get('runtime') == RUNTIME
        and batch.get('loading_protocol') == spec and batch.get('world_count') == batch.get('newton_world_count') == 2,
        'Actual batch inputs, runtime, protocol or world count changed')
    require(batch.get('numerical_profile') == dict(substeps_per_frame=substeps, solver_iterations=96,
        contact_penalty=1e6, material_contact_unchanged=True, graph_capture_substeps=2), 'Actual numerical controls changed')
    require(set(batch.get('source_sha256', {})) == {'spatial_process_protocol_v1.py', 'spatial_process_kernels.py',
        'spatial_fem.py', 'spatial_protocol_kernels_v1.py', 'contact_protocol_v1.py', 'contact_microstate_evidence_v1.py'},
        'Exact copied producer source inventory required')
    for name, sha in batch['source_sha256'].items():
        require(digest(capture(folder / name)) == sha, 'Fresh batch copied source changed:' + name)
    for key, filename in [('substep_state_artifact', 'substep-states.npz'), ('initial_state_artifact', 'initial-states.npz')]:
        item = batch[key]; path = capture(folder / filename)
        require(confined(item['path'], folder) == path and item['sha256'] == digest(path)
            and item['bytes'] == path.stat().st_size, 'Actual raw NPZ binding changed:' + key)
    with np.load(folder / 'substep-states.npz', allow_pickle=False) as stored:
        arrays = {key: stored[key] for key in stored.files}
    with np.load(folder / 'initial-states.npz', allow_pickle=False) as stored:
        initial = {key: stored[key] for key in stored.files}
    initial_aliases = {'node_q_m': 'initial_node_q_m', 'node_qd_m_s': 'initial_node_qd_m_s',
        'body_q': 'initial_body_q', 'body_qd': 'initial_body_qd'}
    expected_initial = set(initial_aliases) | {'rest_positions_m', 'particle_mass_kg', 'particle_radius_m',
        'shape_body', 'shape_margin_m', 'upper_ids', 'lower_ids', 'particle_world', 'body_world'}
    require(set(initial) == expected_initial, 'Exact retained initial-state array inventory required')
    for key, value in initial.items():
        require(np.array_equal(value, arrays[initial_aliases.get(key, key)]), 'Initial-state NPZ copies disagree:' + key)
    worlds = assess_arrays(arrays, jobs, protocol_id, substeps)
    require(batch.get('world_ids') == [0] * 216 + [1] * 216 and len(batch['results']) == 2,
        'Actual particle grouping/results changed')
    require(batch['substep_state_artifact'].get('steps') == worlds[0]['actual_substeps']
        and batch['substep_state_artifact'].get('extra_physics_steps') == 0
        and batch['substep_state_artifact'].get('initial_state_included') is True,
        'Acquisition step count/reference changed')
    require(len(batch.get('initial_state_reference', [])) == 2,
            'Both actual initial-state reference records required')
    summaries = []
    for world, (computed, job, result) in enumerate(zip(worlds, jobs, batch['results'])):
        lo, hi = 216 * world, 216 * (world + 1); upper, lower = 2 * world + 1, 2 * world
        trace_path = capture(folder / f'job-{world}/spatial-trace.json')
        account_path = capture(folder / f'job-{world}/substep-accounting.json')
        require(confined(result['trace_artifact'], folder) == trace_path and digest(trace_path) == result['trace_sha256']
            and digest(account_path) == result['substep_accounting_sha256'], 'Saved result-to-raw binding changed')
        trace, accounting = read_json(trace_path), read_json(account_path)
        require(trace.get('schema_version') == 'spatial-compression-1' and trace.get('specimen_id') == job['specimen_id']
            and trace.get('loading_protocol') == accounting.get('loading_protocol') == spec
            and accounting.get('schema_version') == 'native-contact-substeps-1'
            and accounting.get('specimen_id') == job['specimen_id'], 'Actual trace/accounting identity changed')
        require(trace['numerics'] == dict(dt_s=computed['dt_s'], iterations=96, substeps_per_frame=substeps,
            self_contact=False, per_vertex_contact_stiffness_N_per_m=1e6, graph_capture_substeps=2),
            'Trace numerical controls changed')
        require(trace['material'] == dict(young_pa=job['young_pa'], poisson=job['poisson'],
            density_kg_m3=job['mass_kg'] / float(np.prod(job['dimensions_m']))), 'Trace material/density changed')
        origin = np.array([world * .25, 0., 0.]); rest = arrays['rest_positions_m'][lo:hi].astype(float) - origin
        close_array(trace['rest_positions_m'], rest, 'Trace rest nodes are not the NPZ nodes', rtol=0, atol=1e-12)
        tets = arrays['tetrahedra'][world * 625:(world + 1) * 625] - lo
        require(np.array_equal(trace['tetrahedra'], tets), 'Trace connectivity differs from actual NPZ')
        faces = Counter(tuple(sorted(face)) for tet in tets for face in
            ((tet[0], tet[1], tet[2]), (tet[0], tet[1], tet[3]), (tet[0], tet[2], tet[3]), (tet[1], tet[2], tet[3])))
        require({tuple(sorted(face)) for face in trace['surface_triangles']} == {f for f, count in faces.items() if count == 1},
            'Trace surface is not the actual tetrahedral boundary')
        require(trace['substep_state_artifact'] == batch['substep_state_artifact']
            and trace['substep_accounting_artifact']['sha256'] == digest(account_path)
            and confined(trace['substep_accounting_artifact']['path'], folder) == account_path
            and accounting['substep_state_sha256'] == batch['substep_state_artifact']['sha256']
            and accounting['actual_substeps'] == computed['actual_substeps'] and accounting['extra_physics_steps'] == 0,
            'Raw trace/accounting transitive binding changed')
        proof = batch['initial_state_reference'][world]
        require(accounting.get('initial_state_reference') == proof and proof.get('specimen_id') == job['specimen_id']
            and proof.get('nodes_exactly_rest') is True
            and proof.get('initial_penetration_tolerance_m') == 1e-8
            and proof.get('initial_contact_energy_tolerance_J') == 1e-10
            and proof.get('maximum_initial_node_speed_m_s') == 0
            and proof.get('maximum_initial_body_speed') == 0
            and proof.get('lower_shape') == lower and proof.get('upper_shape') == upper,
            'Producer initial-state reference differs from actual initial arrays')
        close_array(proof['initial_contact_penalty_potential_J'], computed['initial_contact_penalty_potential_J'],
                    'Initial contact-potential record differs from independent geometry', rtol=0, atol=1e-10)
        for key in ('lower_top_m', 'upper_bottom_m', 'maximum_initial_penetration_m'):
            close_array(proof[key], computed[key], 'Initial geometry reference differs from actual arrays:' + key,
                        rtol=0, atol=3e-9)
        require(type(proof.get('maximum_initial_penetration_m')) in (int, float)
            and 0 <= proof['maximum_initial_penetration_m'] <= 1e-8,
            'Initial penetration reference is outside its declared bound')
        close_array(trace['platen_size_m'], [2 * max(.035, job['dimensions_m'][0]),
            2 * max(.035, job['dimensions_m'][1]), .006], 'Declared actual platen dimensions changed', rtol=0, atol=0)
        series = computed['series']; n = computed['actual_substeps']; dt = computed['dt_s']
        for key in ('elastic_energy_J', 'kinetic_energy_J', 'independent_external_work_J',
                    'min_volume_ratio', 'max_volume_ratio', 'unexplained_energy_residual_J'):
            close_array(accounting[key], series[key], 'Saved accounting differs from independent arithmetic:' + key, atol=1e-10)
        for key, actual in dict(time_s=(np.arange(n) + 1) * dt,
            upper_reaction_N=arrays['body_f'][:, upper, :3], upper_platen_center_m=arrays['body_q'][:, upper, :3],
            contact_penalty_potential_J=arrays['contact_potential_J'][:, world],
            maximum_penetration_m=arrays['maximum_penetration_m'][:, world],
            penalty_min_N_per_m=arrays['penalty_min_N_m'][:, world],
            penalty_max_N_per_m=arrays['penalty_max_N_m'][:, world]).items():
            close_array(accounting[key], actual, 'Saved accounting is not actual substep data:' + key, rtol=0, atol=1e-12)
        for key, array_key in [('contact_count', 'contact_count'), ('unsupported_contact_count', 'unsupported_contact_count')]:
            require(np.array_equal(accounting[key], arrays[array_key][:, world]), 'Saved integer contacts changed')
        frames = trace['frames']; frame_count = round(spec['total_s'] * 60)
        expected_frames = list(range(0, frame_count, 2))
        if expected_frames[-1] != frame_count - 1: expected_frames.append(frame_count - 1)
        require([f['frame'] for f in frames] == expected_frames, 'Actual sparse frames are missing, duplicated or reordered')
        for f in frames:
            index = (f['frame'] + 1) * substeps - 1
            require(f['time_s'] == (f['frame'] + 1) / 60, 'Sparse frame clock changed')
            close_array(f['positions_m'], arrays['node_q_m'][index, lo:hi].astype(float) - origin,
                        'Sparse nodes do not map to retained actual substep', rtol=0, atol=1e-12)
            close_array(f['upper_platen_center_m'], arrays['body_q'][index, upper, :3].astype(float) - origin,
                        'Sparse platen does not map to actual substep', rtol=0, atol=1e-12)
            for key, value in [('upper_reaction_N', arrays['body_f'][index, upper, :3]),
                               ('lower_reaction_N', arrays['body_f'][index, lower, :3]),
                               ('external_platen_work_J', arrays['work_J'][index, world]),
                               ('energy_J', series['elastic_energy_J'][index]),
                               ('min_volume_ratio', series['min_volume_ratio'][index]),
                               ('max_volume_ratio', series['max_volume_ratio'][index])]:
                close_array(f[key], value, 'Sparse physical scalar does not match actual substep:' + key, atol=1e-10)
            for key, axis in [('height_m', 2), ('width_x_m', 0), ('width_y_m', 1)]:
                close_array(f[key], float(np.ptp(arrays['node_q_m'][index, lo:hi, axis].astype(float))),
                            'Sparse specimen extent does not match actual substep:' + key, rtol=0, atol=1e-12)
        hold = [f for f in frames if spec['hold_sample_window_s'][0] <= f['time_s'] <= spec['hold_sample_window_s'][1]]
        require(bool(hold), 'Actual declared hold window is empty')
        indices = [(f['frame'] + 1) * substeps - 1 for f in hold]
        energy = float(series['elastic_energy_J'][indices].mean())
        reaction = float(arrays['body_f'][indices, upper, 2].astype(float).mean())
        work = float(arrays['work_J'][indices[-1], world])
        mass = float(arrays['particle_mass_kg'][lo:hi].sum())
        mean_imbalance = float(np.linalg.norm(np.mean(arrays['body_f'][indices, upper, :3].astype(float)
            + arrays['body_f'][indices, lower, :3].astype(float), axis=0)) / max(abs(reaction), 1e-12))
        maximum_imbalance = float(np.max(np.abs(arrays['body_f'][indices, upper, 2].astype(float)
            + arrays['body_f'][indices, lower, 2].astype(float)) / np.maximum(np.abs(arrays['body_f'][indices, upper, 2]), 1e-12)))
        sparse_min = float(min(series['min_volume_ratio'][(f['frame'] + 1) * substeps - 1] for f in frames))
        minimum = float(series['min_volume_ratio'].min()); ratio = work / energy if energy > 0 else None
        acquisition = computed['all_substep_work_matches'] and computed['unsupported_nonvertex_contact_records'] == 0
        provider_valid = bool(sparse_min > .1 and energy > 0 and .8 < ratio < 1.2
            and abs(mass / job['mass_kg'] - 1) < 1e-5 and mean_imbalance <= .05 and acquisition)
        accepted = bool(provider_valid and maximum_imbalance <= .05 and minimum > .1 and acquisition)
        for key, value in [('elastic_strain_energy_J', energy), ('hold_reaction_N', reaction),
            ('external_platen_work_J', work), ('min_volume_ratio', sparse_min), ('hold_force_imbalance', mean_imbalance)]:
            close_array(result[key], value, 'Batch scalar differs from independent actual acquisition:' + key, atol=1e-10)
        require(result.get('specimen_id') == job['specimen_id'] and result.get('provider') == 'newton_spatial_neo_hookean_v1'
            and result.get('dimensions_m') == job['dimensions_m'] and result.get('max_strain') == job['max_strain']
            and result.get('device') == 'cuda:0' and result.get('particle_count') == 216 and result.get('tetrahedron_count') == 625
            and result.get('within_declared_domain') is provider_valid, 'Provider identity or numerical result flag differs')
        summary = accounting['summary']
        require(summary.get('all_states_finite') is True
            and summary.get('all_substep_work_matches') is computed['all_substep_work_matches']
            and summary.get('unsupported_nonvertex_contact_records') == computed['unsupported_nonvertex_contact_records']
            and result['substep_accounting_summary'] == summary, 'Producer acquisition summary differs from raw data')
        for key, value in [('maximum_work_reconstruction_error_J', computed['maximum_work_reconstruction_error_J']),
            ('work_reconstruction_relative_max', computed['maximum_work_reconstruction_error_J'] /
                max(1e-9, float(np.max(np.abs(series['independent_external_work_J']))))),
            ('maximum_kinetic_energy_J', float(series['kinetic_energy_J'].max())),
            ('maximum_contact_penalty_potential_J', float(arrays['contact_potential_J'][:, world].max())),
            ('maximum_penetration_m', float(arrays['maximum_penetration_m'][:, world].max())),
            ('final_external_work_J', float(series['independent_external_work_J'][-1])),
            ('final_elastic_energy_J', float(series['elastic_energy_J'][-1])),
            ('final_kinetic_energy_J', float(series['kinetic_energy_J'][-1])),
            ('final_contact_penalty_potential_J', float(arrays['contact_potential_J'][-1, world])),
            ('final_unexplained_energy_residual_J', float(series['unexplained_energy_residual_J'][-1]))]:
            close_array(summary[key], value, 'Producer diagnostic summary differs from independent evidence:' + key, atol=1e-10)
        hold_end = int(np.flatnonzero((np.arange(n) + 1) * dt <= spec['hold_sample_window_s'][1] + 1e-9)[-1])
        detected = np.flatnonzero(np.abs(arrays['body_f'][:, upper, 2]) > .01)
        summaries.append(dict(world=world, specimen_id=job['specimen_id'], energy_J=energy,
            reaction_N=reaction, work_J=work, work_energy_ratio=ratio, minimum_J=minimum,
            force_imbalance=maximum_imbalance, accepted=accepted, substep_acquisition_verified=bool(acquisition),
            trace_sha256=digest(trace_path), accounting_sha256=digest(account_path),
            substep_state_sha256=batch['substep_state_artifact']['sha256'], actual_substeps=n,
            initial_contact_penalty_potential_J=computed['initial_contact_penalty_potential_J'],
            hold_end_kinetic_J=float(series['kinetic_energy_J'][hold_end]),
            hold_end_contact_potential_J=float(arrays['contact_potential_J'][hold_end, world]),
            hold_end_unexplained_energy_residual_J=float(series['unexplained_energy_residual_J'][hold_end]),
            first_detected_contact_time_s=float((int(detected[0]) + 1) * dt) if len(detected) else None,
            substep_summary=summary,
            maximum_kinetic_J=float(series['kinetic_energy_J'].max()),
            final_unexplained_energy_residual_J=float(series['unexplained_energy_residual_J'][-1])))
    require(batch.get('status') == ('passed' if all(r['within_declared_domain'] for r in batch['results'])
        else 'invalid_numerical_domain'), 'Batch status contradicts actual numerical acceptance')
    return dict(raw_integrity_verified=True, numerical_domain_accepted=all(w['accepted'] for w in summaries),
        worlds=summaries, raw_artifact_sha256=artifacts)


def assess_contact_probe(root, probe, *, owner_record=None):
    """Deterministic terminal raw assessment; optional exact outer ownership gate.

    ``status=passed`` means the complete raw/lineage assessment passed. A matrix
    whose numerical tests all fail may still have that status and an empty list
    of eligible protocols. Without an explicitly supplied terminal owner record
    the list is always empty. No OS process liveness is inferred from receipts.
    """
    root = Path(root).resolve(); probe = confined(probe, root / 'reports')
    artifacts, checks, profiles = {}, [], []
    result = dict(schema_version=SCHEMA, status='failed_raw_integrity', raw_integrity_verified=False,
        outer_ownership_verified=False, qualified_protocol_ids=[], per_protocol={},
        checks=checks, raw_artifact_sha256=artifacts, owner_record=None,
        full_native_lab_qualified=False, material_empirically_validated=False,
        force_history_acquisition_qualified=False,
        force_history_limitation='Frozen107 harvest passes solver.body_q_prev after step; Newton1.5.2 advances that history during rigid finalization. Damping/friction force and derived work are not qualified. Geometric penalty is distinct. A fresh versioned acquisition is required; this is not established as the energy-gap cause.',
        process_cwd_independently_observed=False,
        independent_per_contact_law_reconstruction=False,
        scope=__doc__)
    def capture(path):
        path = confined(path, root)
        artifacts[str(path.relative_to(root))] = digest(path)
        return path
    def read(path):
        return json.loads(capture(path).read_bytes(), parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON:' + value)))
    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
        require(value, name)
    try:
        admission = read(probe / 'admission.json'); saved = read(probe / 'qualification.json')
        loaded = read(probe / 'loaded-inputs.json'); jobs = loaded['inputs']
        check('exact_predeclared_protocol_matrix', admission.get('schema_version') == 'native-contact-probe-1'
            and admission.get('profiles') == [dict(substeps=s, iterations=i) for s, i in PROFILES]
            and admission.get('protocols') == [protocol_spec(p) for p in PROTOCOL_IDS]
            and admission.get('acceptance') == ACCEPTANCE and admission.get('runtime') == RUNTIME
            and admission.get('graph_capture_substeps') == 2 and admission.get('fixed_contact_stiffness_N_per_m') == 1e6
            and admission.get('physical_motion_changed_explicitly') is True
            and admission.get('material_contact_unchanged') is True
            and admission.get('all_initial_contact_work_retained') is True)
        check('actual_unchanged_loaded_inputs', digest(probe / 'loaded-inputs.json') == admission['input_batch_sha256']
            and loaded.get('runtime') == RUNTIME and len(jobs) == 2
            and len({j['specimen_id'] for j in jobs}) == 2
            and all({key: j[key] for key in PARAMETERS} == {key: jobs[0][key] for key in PARAMETERS} for j in jobs))
        check('complete_owned_source_inventory', set(admission.get('source_sha256', {})) == SOURCES)
        for name, sha in sorted(admission['source_sha256'].items()):
            check('owned_source:' + name, digest(capture(root / name)) == sha
                and digest(capture(confined(probe / 'sources' / name, probe / 'sources'))) == sha)
        runtime_sources = admission['runtime_source_sha256']
        check('five_pinned_actual_Newton_sources', len(runtime_sources) == 5
            and {Path(p).name for p in runtime_sources} == {'solver_vbd.py', 'rigid_vbd_kernels.py',
                'vbd_coupling_kernels.py', 'particle_vbd_kernels.py', 'builder.py'}
            and all(name.startswith('vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/')
                    for name in runtime_sources))
        for name, sha in sorted(runtime_sources.items()):
            check('Newton_source:' + name, digest(capture(root / name)) == sha
                and digest(capture(confined(probe / 'runtime-sources' / name, probe / 'runtime-sources'))) == sha)
        # This separately reviewed lineage guard is not used for any new nodal,
        # work, kinetic, contact, hold-window or refinement arithmetic below.
        from .contact_baseline_closure_v1 import verify_frozen_baseline, load_completed_baseline
        receipt = verify_frozen_baseline(root, probe, admission['baseline_prerequisite_sha256'])
        capture(probe / 'baseline-prerequisite.json')
        original_baseline = confined(root / admission['baseline_probe'], root / 'reports')
        baseline = load_completed_baseline(root, original_baseline, runtime=RUNTIME)
        check('complete_runtime_only_baseline_reopened', receipt['baseline'] == admission['baseline_probe']
            and baseline['input_batch_sha256'] == admission['input_batch_sha256']
            and receipt['numerical_profile_qualified'] is False and receipt['full_native_lab_qualified'] is False)
        for item in receipt['artifacts']:
            capture(root / item['original_path']); capture(probe / item['copied_path'])
        lease = read(probe / 'gpu-lease.json')
        check('actual_coordinator_lease', lease.get('path') == str(root / 'reports/.lab-gpu-owner.lock')
            and type(lease.get('holder_pid')) is int and lease['holder_pid'] > 0
            and type(lease.get('descriptor')) is int and lease['descriptor'] >= 0)
        expected_rows = [(p, s, i) for p in PROTOCOL_IDS for s, i in PROFILES]
        check('all_and_only_eight_saved_worker_rows', [(r['protocol_id'], r['substeps'], r['iterations'])
            for r in saved.get('protocol_profiles', [])] == expected_rows)
        native_python = str(root / 'vendor/IsaacLab-Arena/.venv/bin/python')
        for row, (protocol, substeps, iterations) in zip(saved['protocol_profiles'], expected_rows):
            name = f'{protocol}-substeps-{substeps:02d}-iterations-{iterations:02d}'
            relative_owner = f'owned-workers/{name}/owner.json'
            check('exact_worker_receipt:' + name, row.get('worker_receipt') == relative_owner
                and row.get('worker_sha256') == digest(capture(probe / relative_owner)))
            owner = read(probe / relative_owner)
            expected_command = [native_python, '-X', 'faulthandler', '-u',
                str(root / 'scripts/probe_native_contact_protocols_v1.py'), '--worker', '--output', str(probe),
                '--protocol', protocol, '--substeps', str(substeps), '--iterations', str(iterations)]
            check('clean_exact_owned_native_worker:' + name, owner.get('command') == expected_command
                and owner.get('coordinator_pid') == lease['holder_pid']
                and owner.get('gpu_lease') == lease and owner.get('status') == 'exited'
                and owner.get('returncode') == 0 and owner.get('stopped') is True
                and not owner.get('termination_signal') and not owner.get('interruption_signal')
                and type(owner.get('owned_pid')) is int and owner['owned_pid'] > 0
                and type(owner.get('owned_start_ticks')) is int and owner['owned_start_ticks'] > 0
                and row.get('worker_clean_exit') is True)
            assessed = assess_batch(probe / name, jobs, protocol, substeps, root=root)
            artifacts.update(assessed['raw_artifact_sha256'])
            batch = json.loads((probe / name / 'batch.json').read_bytes())
            check('fresh_batch_source_equals_admission:' + name, all(
                sha == admission['source_sha256']['labenv/' + filename]
                for filename, sha in batch['source_sha256'].items()))
            check('both_actual_worlds_recorded:' + name, len(row.get('worlds', [])) == 2)
            for actual, independent in zip(row['worlds'], assessed['worlds']):
                for key in ('specimen_id', 'accepted', 'substep_acquisition_verified', 'trace_sha256',
                            'accounting_sha256', 'substep_state_sha256', 'actual_substeps'):
                    check(f'world_projection:{name}:{independent["world"]}:{key}', actual.get(key) == independent[key])
                for key in ('energy_J', 'reaction_N', 'work_J', 'minimum_J', 'force_imbalance'):
                    close_array(actual[key], independent[key], 'Saved probe projection differs from independent arithmetic:' + key, atol=1e-10)
                for key in ('hold_end_kinetic_J', 'hold_end_contact_potential_J', 'hold_end_unexplained_energy_residual_J'):
                    close_array(actual[key], independent[key], 'Saved hold diagnostic differs from actual substeps:' + key, atol=1e-10)
                check('actual_first_contact_and_full_diagnostic_summary:' + name,
                    actual['first_detected_contact_time_s'] == independent['first_detected_contact_time_s']
                    and actual['substep_summary'] == independent['substep_summary'])
                if independent['work_energy_ratio'] is not None:
                    close_array(actual['work_energy_ratio'], independent['work_energy_ratio'], 'Saved work/energy ratio differs')
            profiles.append(dict(protocol_id=protocol, substeps=substeps, iterations=iterations,
                                 worlds=assessed['worlds']))
        from .graph_replay_equivalence_v1 import compare_trace_replay, TOLERANCES
        check('unchanged_baseline_equivalence_tolerances', admission['baseline_replay_tolerances'] == TOLERANCES)
        expected_baselines = [(s, i, world) for s, i in PROFILES for world in range(2)]
        check('all_and_only_four_original_motion_baselines', [(b['substeps'], b['iterations'], b['world'])
            for b in admission['baseline_traces']] == expected_baselines)
        replays = []
        for item, (substeps, iterations, world) in zip(admission['baseline_traces'], expected_baselines):
            original = original_baseline / f'substeps-{substeps:02d}-iterations-{iterations:02d}' / f'job-{world}/spatial-trace.json'
            copied = probe / f'baseline-traces/substeps-{substeps:02d}-iterations-{iterations:02d}-job-{world}.json'
            check('exact_original_motion_baseline_identity', item['original_path'] == str(original.relative_to(root))
                and item['copied_path'] == str(copied.relative_to(probe))
                and digest(capture(original)) == digest(capture(copied)) == item['sha256'])
            current = probe / f'original-linear-substeps-{substeps:02d}-iterations-{iterations:02d}/job-{world}/spatial-trace.json'
            comparison = compare_trace_replay(read(copied), read(current))
            replays.append(dict(substeps=substeps, iterations=iterations, world=world, comparison=comparison))
        check('original_motion_reproduces_both_actual_baseline_profiles', replays == saved.get('baseline_replay')
            and all(r['comparison']['status'] == 'passed' for r in replays))
        protocol_checks, eligible = {}, []
        for protocol in PROTOCOL_IDS:
            coarse, fine = [r for r in profiles if r['protocol_id'] == protocol]
            gates = {}
            for world in range(2):
                c, f = coarse['worlds'][world], fine['worlds'][world]
                gates[f'both_profiles_pass_unchanged_gates:world-{world}'] = c['accepted'] and f['accepted']
                for key in ('energy_J', 'reaction_N', 'work_J'):
                    gates[f'finest_pair_converges:world-{world}:{key}'] = bool(f[key] != 0 and abs(c[key] / f[key] - 1.) < .02)
            protocol_checks[protocol] = gates
            if all(gates.values()): eligible.append(protocol)
            result['per_protocol'][protocol] = dict(profiles=[coarse, fine], checks=gates,
                numerical_domain_accepted=all(gates.values()))
        check('saved_refinement_and_acceptance_exactly_reproduced', protocol_checks == saved.get('protocol_checks'))
        check('saved_top_level_flags_are_scope_correct', saved.get('full_native_lab_qualified') is False
            and saved.get('material_empirically_validated') is False
            and saved.get('status') == ('passed' if eligible else 'failed_checks')
            and saved.get('qualified_protocol_ids') == eligible
            and saved.get('sources_unchanged') is True and saved.get('original_inputs_unchanged') is True
            and saved.get('checks') == dict(all_eight_isolated_workers_completed_cleanly=True,
                original_motion_reproduces_graph2_baselines=True, sources_unchanged=True, original_inputs_unchanged=True))
        if owner_record is not None:
            owner_record = confined(owner_record, root / 'reports'); launch = read(owner_record)
            require(len(launch.get('jobs', [])) == 1, 'One actual outer owner generation required')
            job = launch['jobs'][0]; command = job['command']; divider = command.index('--')
            expected_prefix = [str(root / 'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u',
                str(root / 'scripts/run_owned_command.py'), '--output', str(owner_record.parent / 'command'), '--']
            check('exact_outer_supervisor_command', command[:divider + 1] == expected_prefix
                and type(job.get('pid')) is int and job['pid'] > 0
                and type(job.get('start_ticks')) is int and job['start_ticks'] > 0)
            terminal = read(owner_record.parent / 'command/owner.json'); child = command[divider + 1:]
            require(child[:5] == [native_python, '-X', 'faulthandler', '-u',
                str(root / 'scripts/probe_native_contact_protocols_v1.py')], 'Exact actual coordinator entrypoint required')
            def argument(name):
                require(child.count(name) == 1, 'One exact coordinator argument required:' + name)
                return child[child.index(name) + 1]
            check('terminal_outer_child_bound_to_actual_probe', terminal.get('command') == child
                and terminal.get('coordinator_pid') == job['pid']
                and terminal.get('owned_pid') == lease['holder_pid']
                and type(terminal.get('owned_start_ticks')) is int and terminal['owned_start_ticks'] > 0
                and terminal.get('status') == 'exited' and terminal.get('stopped') is True
                and terminal.get('returncode') == (0 if eligible else 1)
                and not terminal.get('termination_signal') and not terminal.get('interruption_signal')
                and Path(argument('--output')).resolve() == probe
                and Path(argument('--baseline-probe')).resolve() == original_baseline
                and Path(argument('--after-owner-record')).resolve() == root / receipt['owner_record']
                and digest(capture(Path(argument('--input-batch')))) == admission['input_batch_sha256'])
            result['outer_ownership_verified'] = True
            result['owner_record'] = str(owner_record.relative_to(root))
        capture(Path(__file__))
        result.update(status='passed', raw_integrity_verified=True,
            numerically_accepted_protocol_ids_from_attributed_forces=eligible,
            qualified_protocol_ids=eligible if result['outer_ownership_verified']
                and result['force_history_acquisition_qualified'] else [])
    except (OSError, ValueError, KeyError, TypeError, IndexError, ZeroDivisionError) as exc:
        result['error'] = repr(exc)
        result['qualified_protocol_ids'] = []
    return result
