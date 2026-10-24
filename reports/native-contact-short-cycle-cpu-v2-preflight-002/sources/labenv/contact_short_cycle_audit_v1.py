"""Independent retained-array audit of the approved bounded CPU elastic cycle.

No producer accounting, clock, acceptance function, Newton or Warp is imported.
Float32 contact geometry is reconstructed before float64 reductions. Endpoint
law work is diagnostic accounting, never measured heat or a closed energy law.
"""
import hashlib
import json
import math
from datetime import datetime
from pathlib import Path

import numpy as np

PROFILES = ((64, 96), (64, 192), (128, 96), (128, 192))
DESIGN = 'reports/native-contact-short-cycle-design-001/design.md'
DESIGN_SHA256 = 'f19bb3c8335c060b8b32968eb5a10abb2ca96c515f3d0f57858bddd2246c7666'
METHOD_FIELDS = ('original_q_before_m', 'original_q_after_m', 'displacement_before_m',
    'original_displacement_after_m', 'collision_reference_m', 'relaxed_q_m',
    'relaxed_displacement_m', 'state_out_q_m')
GUARDS = ('body_q', 'body_qd', 'body_history', 'particle_anchor', 'inertia',
          'forces', 'hessians', 'penalty')
GUARD_SHAPES = dict(body_q=(2,7), body_qd=(2,6), body_history=(2,7),
    particle_anchor=(216,3), inertia=(216,3), forces=(216,3), hessians=(216,3,3), penalty=(512,))


def require(value, message):
    if not value:
        raise ValueError(message)


def finite(value, shape=None, *, integer=False):
    result = np.asarray(value)
    require(result.dtype.kind in ('iu' if integer else 'iuf') and np.isfinite(result).all()
        and (shape is None or result.shape == shape), 'Malformed or nonfinite retained array')
    return result


def close(left, right, *, rtol=2e-5, atol=2e-8):
    return bool(np.asarray(left).shape == np.asarray(right).shape
        and np.allclose(left, right, rtol=rtol, atol=atol))


def schedule(substeps, iterations):
    require(type(substeps) is int and type(iterations) is int
        and (substeps, iterations) in PROFILES, 'One of the exact four approved profiles required')
    per_tick = substeps // 16
    n = 90 * per_tick
    return dict(substeps=substeps, iterations=iterations, dt_s=1. / (60 * substeps), steps=n,
        common_hold_indices=np.arange(38, 51, dtype=int) * per_tick - 1,
        all_hold_indices=np.arange(38 * per_tick - 1, 50 * per_tick, dtype=int),
        sampled_steps=np.asarray([2, 10, 11, 18, 26, 38, 50, 58, 66, 90]) * per_tick - 1)


def imposed_motion(step, substeps, height):
    """Independent displacement from initial clearance at the actual drive clock."""
    require(type(step) is int and 0 <= step < 90 * (substeps // 16), 'Invalid physical step')
    t = step * 16. / substeps
    durations = (2, 8, 16, 24, 16, 24)
    names = ('warmup', 'approach', 'load', 'hold', 'return', 'settle')
    stops = np.cumsum(durations)
    phase = int(np.searchsorted(stops, t, side='right'))
    start = 0 if phase == 0 else stops[phase - 1]
    u = (t - start) / durations[phase]
    blend = u * u * u * (10. + u * (-15. + 6. * u))
    clear, stroke = .00005, .08 * float(height)
    endpoints = ((0., 0.), (0., clear), (clear, clear + stroke),
                 (clear + stroke, clear + stroke), (clear + stroke, 0.), (0., 0.))
    lo, hi = endpoints[phase]
    return lo + (hi - lo) * blend, names[phase]


def verify_method(raw):
    arrays = {name: finite(raw[name], (216, 3)) for name in METHOD_FIELDS}
    require(all(a.dtype == np.dtype('float32') for a in arrays.values()), 'Actual float32 method buffers required')
    require(float(np.asarray(raw['numerical_factor'])) == .25, 'Only the approved .25 method is supported')
    old_d, original_d, ref = [arrays[k] for k in
        ('displacement_before_m', 'original_displacement_after_m', 'collision_reference_m')]
    expected = np.add(old_d, np.multiply(np.float32(.25),
        np.subtract(original_d, old_d, dtype=np.float32), dtype=np.float32), dtype=np.float32)
    require(np.array_equal(arrays['original_q_before_m'], np.add(ref, old_d, dtype=np.float32))
        and np.array_equal(arrays['original_q_after_m'], np.add(ref, original_d, dtype=np.float32))
        and np.array_equal(arrays['relaxed_displacement_m'], expected)
        and np.array_equal(arrays['relaxed_q_m'], np.add(ref, expected, dtype=np.float32))
        and np.array_equal(arrays['state_out_q_m'], arrays['relaxed_q_m']),
        'Retained Q/D state differs from the declared coherent underrelaxation')
    for name in GUARDS:
        before = finite(raw['guard_before_' + name], GUARD_SHAPES[name])
        after = finite(raw['guard_after_' + name], GUARD_SHAPES[name])
        require(np.array_equal(before, after), 'The numerical stage changed an undeclared buffer: ' + name)
    return True


def iteration_state_digest(raw):
    """Bind duplicated final-iteration arrays in step and iteration artifacts."""
    names=set(METHOD_FIELDS)|{'numerical_factor','dt_s','q_before_m','q_after_m','previous_m',
        'particle_anchor_m','inertia_m','consumed_body_q','consumed_body_qd','consumed_body_history',
        'contact_count','contact_indices','contact_barycentric','contact_shape','contact_body_pos',
        'contact_body_vel','contact_normal','body_particle_contact_penalty_k','body_particle_contact_material_ke',
        'body_particle_contact_material_kd','body_particle_contact_material_mu','friction_epsilon'}
    names|={'guard_'+side+'_'+name for side in ('before','after') for name in GUARDS}
    if 'elastic_N' in raw:
        names|={'elastic_N','damped_elastic_N','damped_hessian_N_m','contact_N','contact_hessian_N_m',
            'mass_kg','inverse_mass_kg_inv','flags'}
        names|={'observer_guard_'+side+'_'+name for side in ('before','after') for name in ('q','qd','displacements',*GUARDS)}
    digest=hashlib.sha256()
    for name in sorted(names):
        a=finite(raw[name]);digest.update(name.encode()+b'\0'+a.dtype.str.encode()+b'\0')
        digest.update(json.dumps(a.shape).encode()+b'\0'+a.tobytes(order='C'))
    return digest.hexdigest()


def model_identity(model):
    """Identity checks use actual construction readbacks, never a nominal label."""
    rest = finite(model['rest_positions_m'], (216, 3)).astype(float)
    tets = finite(model['tetrahedra'], (625, 4), integer=True)
    require(np.all((tets >= 0) & (tets < 216))
        and len(np.unique(np.sort(tets, axis=1), axis=0)) == 625
        and all(len(set(row)) == 4 for row in tets), 'Actual tetrahedral identities are invalid')
    require(close(np.ptp(rest, axis=0), [.035, .030, .040], rtol=0, atol=2e-8), 'Actual dimensions changed')
    require(np.allclose(rest.min(axis=0), [-.0175, -.015, .0003], rtol=0, atol=2e-8), 'Actual rest placement changed')
    mass = finite(model['particle_mass'], (216,)).astype(float)
    inv = finite(model['particle_inv_mass'], (216,)).astype(float)
    require(np.all(mass > 0) and close(inv, 1. / mass, rtol=2e-6, atol=0)
        and abs(mass.sum() / .008 - 1.) < 1e-5, 'Actual mass/inverse mass is not the declared8g')
    require(np.all(finite(model['particle_flags'], (216,), integer=True) == 1)
        and np.all(finite(model['particle_world'], (216,), integer=True) == 0), 'Fixed/inactive/cross-world particles refused')
    require(np.allclose(finite(model['particle_radius'], (216,)), .0003, rtol=0, atol=1e-10), 'Actual particle radius changed')
    D = np.moveaxis(rest[tets[:, 1:]] - rest[tets[:, :1]], 1, 2)
    determinants = np.linalg.det(D)
    require(np.all(determinants > 1e-15), 'Positive actual rest tetrahedra required')
    inverse = finite(model['tet_poses'], (625, 3, 3)).astype(float)
    require(close(inverse, np.linalg.inv(D), rtol=3e-6, atol=1e-5), 'Actual rest inverse differs from retained rest geometry')
    volumes = determinants / 6.
    expected_mass = np.zeros(216)
    for corner in range(4):
        np.add.at(expected_mass, tets[:, corner], volumes * (.008 / (.035 * .030 * .040)) / 4.)
    require(close(mass, expected_mass, rtol=1e-5, atol=1e-11), 'Actual nodal mass allocation differs from geometry/density')
    materials = finite(model['tet_materials'], (625, 3)).astype(float)
    mu, lam = 50000. / 2.6, 50000. * .3 / (1.3 * .4)
    require(close(materials, np.broadcast_to([mu, lam, .2], (625, 3)), rtol=2e-6, atol=1e-8), 'Actual material law changed')
    require(np.all(finite(model['tri_materials'], (300,5)) == 0)
        and np.all(finite(model['edge_bending_properties'], (450,2)) == 0), 'Nonzero membrane/bending materials refused')
    require(np.all(finite(model['gravity']) == 0), 'Actual gravity must be zero')
    require(np.array_equal(finite(model['body_flags'], (2,), integer=True), [2, 2])
        and np.array_equal(finite(model['shape_body'], (2,), integer=True), [0, 1])
        and np.all(finite(model['body_com'], (2, 3)) == 0)
        and np.all(finite(model['body_world'], (2,), integer=True) == 0)
        and np.all(finite(model['shape_world'], (2,), integer=True) == 0), 'Actual kinematic flat-platen identity changed')
    require(np.all(finite(model['shape_margin'], (2,)) == 0), 'Actual platen margin changed')
    scale = finite(model['shape_scale'], (2, 3)).astype(float)
    require(close(scale, [[.035, .035, .003]] * 2, rtol=0, atol=1e-8), 'Actual platen half-extents changed')
    shape_type = finite(model['shape_type'], (2,), integer=True)
    require(np.all(shape_type == 7), 'Only the pinned SDK BOX shape type7 is supported')
    colors = finite(model['particle_colors'], (216,), integer=True)
    groups = finite(model['particle_color_groups'], (216,), integer=True)
    sizes = finite(model['particle_color_group_sizes'], integer=True)
    require(np.array_equal(np.sort(groups), np.arange(216)) and sizes.ndim == 1
        and np.all(sizes > 0) and sizes.sum() == 216, 'Actual color partition incomplete')
    require(np.all(np.diff(np.sort(colors[tets],axis=1),axis=1)>0), 'Adjacent tetrahedral vertices share an invalid solve color')
    offset = 0
    for color, size in enumerate(sizes):
        require(np.all(colors[groups[offset:offset+size]] == color), 'Actual color assignment differs from group partition')
        offset += size
    require(np.array_equal(finite(model['initial_particle_q_m'], (216, 3)), model['rest_positions_m'])
        and np.all(finite(model['initial_particle_qd_m_s'], (216, 3)) == 0)
        and np.all(finite(model['initial_body_qd'], (2, 6)) == 0), 'Actual fresh rest/zero velocities required')
    bodies = finite(model['initial_body_q'], (2, 7)).astype(float)
    require(np.array_equal(bodies[:, 3:], [[0., 0., 0., 1.]] * 2)
        and np.all(bodies[:, :2] == 0) and abs(bodies[0, 2] + .003) < 1e-8
        and abs(bodies[1, 2] - (rest[:, 2].max() + .0003 + .003 + .00005)) < 2e-8
        and np.array_equal(model['initial_solver_body_history'], model['initial_body_q']), 'Actual initial platen placement/history changed')
    return dict(rest=rest, tetrahedra=tets, inverse=inverse, volumes=volumes,
        materials=materials, mass=mass, height=float(np.ptp(rest[:, 2])), initial_bodies=bodies)


def material_state(rest_inverse, tets, materials, q, previous, dt):
    """Independent endpoint stable Neo-Hookean and objective metric damping law."""
    q, previous = finite(q).astype(float), finite(previous).astype(float)
    require(q.ndim==2 and q.shape[1]==3 and q.shape==previous.shape
        and math.isfinite(dt) and dt>0,'Finite positive material endpoint clock/state required')
    tets=finite(tets,integer=True)
    require(tets.ndim==2 and tets.shape[1]==4 and len(tets)>0
        and np.all((tets>=0)&(tets<len(q))),'Valid actual tetrahedral endpoint identities required')
    rest_inverse=finite(rest_inverse,(len(tets),3,3)).astype(float)
    materials=finite(materials,(len(tets),3)).astype(float)
    Ds = np.moveaxis(q[tets[:, 1:]] - q[tets[:, :1]], 1, 2)
    old_Ds = np.moveaxis(previous[tets[:, 1:]] - previous[tets[:, :1]], 1, 2)
    F, old_F = Ds @ rest_inverse, old_Ds @ rest_inverse
    J = np.linalg.det(F)
    volume = 1. / (6. * np.linalg.det(rest_inverse))
    mu, lam, damp = materials.T
    delta = J - 1.
    energy = np.sum(volume * (.5 * mu * (np.sum(F * F, axis=(1, 2)) - 3.)
        - mu * delta + .5 * (lam + mu) * delta * delta))
    # Cofactor columns remain valid at singular/inverted configurations.
    cof = np.stack((np.cross(F[:, :, 1], F[:, :, 2]), np.cross(F[:, :, 2], F[:, :, 0]),
                    np.cross(F[:, :, 0], F[:, :, 1])), axis=2)
    P = mu[:, None, None] * F + ((lam + mu) * delta - mu)[:, None, None] * cof
    metric_rate = (F.swapaxes(1, 2) @ F - old_F.swapaxes(1, 2) @ old_F) / dt
    Pd = 2. * damp[:, None, None] * (F @ metric_rate)
    change = F - old_F
    return dict(elastic_J=float(energy), min_J=float(J.min()), max_J=float(J.max()),
        endpoint_elastic_work_J=float(np.sum(volume[:, None, None] * P * change)),
        endpoint_material_damping_work_J=float(np.sum(volume[:, None, None] * Pd * change)))


def contact_channels(model, raw, dt, *, history_key='consumed_body_history'):
    """Independent per-contact penalty, compression damping and regularized friction."""
    require(math.isfinite(dt) and dt>0,'Finite positive contact timestep required')
    count = np.asarray(raw['contact_count'])
    require(count.shape == () and count.dtype.kind in 'iu' and 0 <= int(count) <= 512, 'Untruncated native contact count required')
    n = int(count)
    ids = finite(raw['contact_indices'], (n, 3), integer=True)
    shapes = finite(raw['contact_shape'], (n,), integer=True)
    require(np.all((ids[:, 0] >= 0) & (ids[:, 0] < 216)) and np.all(ids[:, 1:] == -1)
        and np.all((shapes >= 0) & (shapes < 2)), 'Only actual specimen vertex/platen contacts are supported')
    require(np.array_equal(finite(raw['contact_barycentric'], (n, 3)), np.tile([1., 0., 0.], (n, 1))), 'Unexpected contact barycentric form')
    require(len(np.unique(np.stack((ids[:, 0], shapes), axis=1), axis=0)) == n, 'Duplicated active vertex/shape contact')
    bodies = np.asarray(model['shape_body'])[shapes]
    normal = finite(raw['contact_normal'], (n, 3)).astype(np.float32)
    expected_normal = np.zeros((n, 3)); expected_normal[:, 2] = np.where(bodies == 0, 1., -1.)
    require(close(normal, expected_normal, rtol=0, atol=1e-6), 'Unexpected contact normal/flat face')
    local = finite(raw['contact_body_pos'], (n, 3)).astype(np.float32)
    require(close(local[:, 2], np.where(bodies == 0, .003, -.003), rtol=0, atol=1e-7)
        and np.all(np.abs(local[:, :2]) <= np.asarray(model['shape_scale'])[shapes, :2] + 1e-7), 'Contact outside declared platen face')
    local_velocity = finite(raw['contact_body_vel'], (n, 3)).astype(np.float32)
    require(np.all(local_velocity == 0), 'Unexpected moving shape-local contact surface')
    coefficient_names = ('body_particle_contact_penalty_k', 'body_particle_contact_material_ke',
                         'body_particle_contact_material_kd', 'body_particle_contact_material_mu')
    coefficients = [finite(raw[name], (n,)).astype(np.float32) for name in coefficient_names]
    require(all(np.allclose(a, expected, rtol=0, atol=tol) for a, expected, tol in
        zip(coefficients, (1e6, 1e6, .001, .05), (.1, .1, 1e-9, 1e-8))), 'Actual per-contact law changed')
    ke, _, kd, mu = coefficients
    epsilon = float(np.asarray(raw['friction_epsilon']))
    require(math.isfinite(epsilon) and abs(epsilon - .01) < 1e-8, 'Actual friction regularization changed')
    q = finite(raw['output_q_m'], (216, 3)).astype(np.float32)[ids[:, 0]]
    anchor = finite(raw['particle_anchor_m'], (216, 3)).astype(np.float32)[ids[:, 0]]
    pose = finite(raw['consumed_body_q'], (2, 7)).astype(np.float32)
    previous_pose = finite(raw[history_key], (2, 7)).astype(np.float32)
    require(np.array_equal(pose[:, 3:], [[0., 0., 0., 1.]] * 2)
        and np.array_equal(previous_pose[:, 3:], [[0., 0., 0., 1.]] * 2), 'Rotating contact outside declared domain')
    point = np.add(pose[bodies, :3], local, dtype=np.float32)
    old_point = np.add(previous_pose[bodies, :3], local, dtype=np.float32)
    distance = np.sum(normal * np.subtract(q, point, dtype=np.float32), axis=1, dtype=np.float32)
    radius = np.asarray(model['particle_radius'], dtype=np.float32)[ids[:, 0]]
    margin = np.asarray(model['shape_margin'], dtype=np.float32)[shapes]
    depth = -(distance - radius - margin)
    engaged = depth > 0
    motion = ((q - anchor) - ((point - old_point) / np.float32(dt) + local_velocity) * np.float32(dt)).astype(np.float32)
    normal_motion = np.sum(normal * motion, axis=1, dtype=np.float32)
    load = depth * ke
    normal_force = normal * load[:, None]
    damping_force = -normal * ((kd / np.float32(dt)) * np.minimum(normal_motion, np.float32(0.)))[:, None]
    tangent = motion - normal * normal_motion[:, None]
    length = np.sqrt(np.sum(tangent * tangent, axis=1, dtype=np.float32))
    e = np.float32(epsilon) * np.float32(dt)
    scale = np.zeros(n, dtype=np.float32)
    slip, stick = length > e, (length > 0) & (length <= e)
    scale[slip] = 1. / length[slip]
    scale[stick] = (2. - length[stick] / e) / e
    friction_force = -tangent * (mu * load * scale)[:, None]
    channels = [np.where(engaged[:, None], a, np.float32(0.)) for a in (normal_force, damping_force, friction_force)]
    total = channels[0] + channels[1] + channels[2]
    wrench = np.zeros((2, 6))
    torques = np.cross(local - np.asarray(model['body_com'], dtype=np.float32)[bodies], -total)
    for body in (0, 1):
        selected = bodies == body
        wrench[body, :3] = -np.sum(total[selected], axis=0, dtype=float)
        wrench[body, 3:] = np.sum(torques[selected], axis=0, dtype=float)
    potential = np.where(engaged, np.float32(.5) * ke * depth * depth, np.float32(0.))
    return dict(wrench=wrench, per_contact_particle_force_N=total, contact_potential_J=float(np.sum(potential, dtype=float)),
        endpoint_contact_damping_work_J=float(-np.sum(channels[1].astype(float) * motion.astype(float))),
        endpoint_friction_work_J=float(-np.sum(channels[2].astype(float) * motion.astype(float))),
        engaged_pairs={(int(v), int(s)) for v, s in zip(ids[engaged, 0], shapes[engaged])},
        maximum_penetration_m=float(np.max(np.where(engaged, depth, 0.), initial=0.)), contact_count=n)


def gate_metrics(series, substeps, iterations, mass_kg):
    config = schedule(substeps, iterations)
    n = config['steps']
    require(all(len(series[name]) == n for name in ('elastic_J', 'wrench', 'external_work_J', 'min_J')), 'Complete actual step series required')
    for name in ('elastic_J', 'external_work_J', 'min_J'):
        finite(series[name], (n,))
    finite(series['wrench'], (n, 2, 6))
    require(math.isfinite(mass_kg) and mass_kg>0, 'Actual positive finite mass required')
    common, all_hold = config['common_hold_indices'], config['all_hold_indices']
    require(len(common) == 13 and len(all_hold) > len(common), 'The fixed dense hold window cannot be empty or sparse')
    e = math.fsum(float(x) for x in np.asarray(series['elastic_J'])[common])/len(common)
    w = math.fsum(float(x) for x in np.asarray(series['external_work_J'])[common])/len(common)
    force = np.asarray(series['wrench'], dtype=float)
    upper, lower = force[:, 1, :3], force[:, 0, :3]
    reaction = math.fsum(float(x) for x in upper[common,2])/len(common)
    mean_imbalance = float(np.linalg.norm(np.mean(upper[common] + lower[common], axis=0)) / max(abs(reaction), 1e-12))
    maximum_imbalance = float(np.max(np.abs(upper[all_hold, 2] + lower[all_hold, 2]) / np.maximum(np.abs(upper[all_hold, 2]), 1e-12)))
    minimum = float(np.min(series['min_J']))
    ratio = w / e if e > 0 else None
    accepted = bool(e > 0 and reaction > 1e-8 and ratio is not None and .8 < ratio < 1.2
        and mean_imbalance <= .05 and maximum_imbalance <= .05 and minimum > .1
        and abs(mass_kg / .008 - 1.) < 1e-5)
    return dict(energy_J=e, reaction_N=reaction, work_J=w, work_energy_ratio=ratio,
        mean_vector_force_imbalance=mean_imbalance, maximum_all_substep_axial_imbalance=maximum_imbalance,
        minimum_all_step_J=minimum, common_hold_samples=13, all_hold_substeps=len(all_hold),
        hold_window_s=[38./960.,50./960.], accepted=accepted)


def refinement_gates(cases):
    require(set(cases) == set(PROFILES), 'All four independent profile results required')
    comparisons=[]
    for coarse, fine, parameter in [((64,96),(128,96),'timestep'), ((64,192),(128,192),'timestep'),
                                   ((64,96),(64,192),'iterations'), ((128,96),(128,192),'iterations')]:
        changes={}
        for name in ('energy_J','reaction_N','work_J'):
            a,b=cases[coarse][name],cases[fine][name]
            require(all(type(x) in (int,float) and math.isfinite(x) for x in (a,b)), 'Finite independent refinement metrics required')
            changes[name]=abs(b-a)/max(abs(b),1e-12)
        comparisons.append(dict(coarse=list(coarse),fine=list(fine),changed_parameter=parameter,
            relative_changes=changes,passed=all(value<.02 for value in changes.values())))
    return dict(comparisons=comparisons,passed=all(row['passed'] for row in comparisons))


def analyze_steps(model, raw_steps, journal, substeps, iterations):
    """Stream every actual step; raw arrays drive all mechanical arithmetic."""
    config=schedule(substeps,iterations)
    info=model_identity(model)
    n,dt=config['steps'],config['dt_s']
    require(len(journal)==n, 'A complete step journal is required; prefixes cannot qualify')
    previous_q=np.asarray(model['initial_particle_q_m'])
    previous_v=np.asarray(model['initial_particle_qd_m_s'])
    previous_body=np.asarray(model['initial_body_q'])
    previous_force=np.zeros((2,3))
    initial=material_state(info['inverse'],info['tetrahedra'],info['materials'],previous_q,previous_q,dt)
    require(abs(initial['elastic_J'])<1e-10, 'Actual initial elastic reference not established')
    require(np.all(previous_v==0), 'Actual initial kinetic reference not zero')
    initial_potential=0.;initial_gaps=[]
    for body in (0,1):
        surface=float(previous_body[body,2]+np.float32(1. if body==0 else -1.)*np.asarray(model['shape_scale'])[body,2])
        distance=(previous_q[:,2].astype(float)-surface)*(1. if body==0 else -1.)
        depth=np.maximum(np.asarray(model['particle_radius'],dtype=float)-distance,0.)
        initial_gaps.append(distance-np.asarray(model['particle_radius'],dtype=float))
        initial_potential+=float(np.sum(.5*1e6*depth*depth))
    require(initial_potential<1e-10, 'Actual fresh contact storage reference not zero')
    require(close(model['initial_planar_gaps_m'],np.stack(initial_gaps,axis=1),rtol=0,atol=2e-12)
        and abs(float(np.asarray(model['initial_penalty_reference_J']))-initial_potential)<1e-16,
        'Raw actual initial contact-reference arrays differ from reconstruction')
    names=('elastic_J','kinetic_J','contact_J','min_J','max_J','external_work_J','left_work_J','right_work_J',
        'endpoint_elastic_work_J','endpoint_material_damping_work_J','endpoint_contact_damping_work_J',
        'endpoint_friction_work_J','wrench','upper_height_m','maximum_penetration_m','contact_count','contact_flips_on','contact_flips_off')
    series={name:[] for name in names}
    checks=[]
    max_force_error=max_torque_error=max_public_corrected_error=max_legacy_force_error=0.
    cumulative=dict(trap=0.,left=0.,right=0.,elastic_endpoint=0.,material_damp=0.,contact_damp=0.,friction=0.)
    previous_pairs=set()
    last_iteration_digests={}
    count=0
    for step,(raw,row) in enumerate(zip(raw_steps,journal,strict=True)):
        require(step<n and row['step']==step and row['path']==f'steps/step-{step:06d}.npz', 'Exact contiguous unique actual step order required')
        require(type(row['step']) is int and abs(row['drive_time_s']-step*dt)<1e-12
            and abs(row['acquisition_time_s']-(step+1)*dt)<1e-12, 'Actual drive/acquisition clock shifted')
        displacement,phase=imposed_motion(step,substeps,info['height'])
        require(row['phase']==phase, 'Actual phase does not match predeclared physical clock')
        for key,expected in (('issued_calls',step+1),('returned_calls',step+1),
                ('original_iteration_calls',(step+1)*iterations),('relaxation_stage_calls',(step+1)*iterations)):
            require(type(row[key]) is int and row[key]==expected, 'Actual step/iteration/stage count differs: '+key)
        q0=finite(raw['input_q_m'],(216,3)); v0=finite(raw['input_qd_m_s'],(216,3))
        q1=finite(raw['output_q_m'],(216,3)); v1=finite(raw['output_qd_m_s'],(216,3))
        b0=finite(raw['input_body_q'],(2,7)); b1=finite(raw['output_body_q'],(2,7))
        bv0=finite(raw['input_body_qd'],(2,6)); bv1=finite(raw['output_body_qd'],(2,6))
        require(np.array_equal(q0,previous_q) and np.array_equal(v0,previous_v), 'Actual particle trajectory has a discarded/reset step')
        require(np.array_equal(raw['particle_anchor_m'],q0), 'Consumed particle anchor is not actual BDF1 previous state')
        require(np.all(finite(raw['input_particle_force_N'],(216,3))==0),'Undeclared external particle force input')
        require(close(v1,(q1.astype(float)-q0.astype(float))/dt), 'Actual final particle velocity differs from BDF1 trajectory')
        require(close(raw['inertia_m'],q0.astype(float)+dt*v0.astype(float),rtol=2e-5,atol=3e-8), 'Zero-gravity inertia prediction changed')
        expected_body=np.asarray(model['initial_body_q']).copy()
        expected_body[1,2]=np.float32(info['initial_bodies'][1,2]-displacement)
        require(close(b0,expected_body,rtol=0,atol=1e-8) and np.array_equal(b1,b0)
            and np.all(bv0==0), 'Actual controller pose/input velocity differs from declared trajectory')
        require(np.array_equal(raw['history_before_notify'],previous_body)
            and np.array_equal(raw['history_after_notify'],previous_body)
            and np.array_equal(raw['consumed_body_history'],previous_body)
            and np.array_equal(raw['consumed_body_q'],b0)
            and np.array_equal(raw['input_body_qd_after_notify'],bv0)
            and np.array_equal(raw['consumed_body_qd'],bv0)
            and np.array_equal(raw['finalized_body_history'],b1), 'Consumed/finalized rigid history or public notification changed')
        require(close(bv1[:,:3],(b1[:,:3].astype(float)-previous_body[:,:3].astype(float))/dt)
            and np.all(bv1[:,3:]==0), 'Actual final rigid velocity differs from BDF1 motion')
        verify_method(raw)
        last_iteration_digests[step]=iteration_state_digest(raw)
        require(np.array_equal(raw['state_out_q_m'],q1), 'Last retained iteration differs from actual finalized node positions')
        channels=contact_channels(model,raw,dt)
        legacy=contact_channels(model,raw,dt,history_key='finalized_body_history')
        independent=channels['wrench']
        public=finite(raw['public_wrench'],(2,6))
        corrected=finite(raw['corrected_consumed_history_wrench'],(2,6))
        old=finite(raw['legacy_postfinalize_wrench'],(2,6))
        force_error=float(np.max(np.abs(public[:,:3]-independent[:,:3])))
        torque_error=float(np.max(np.abs(public[:,3:]-independent[:,3:])))
        max_force_error=max(max_force_error,force_error);max_torque_error=max(max_torque_error,torque_error)
        max_public_corrected_error=max(max_public_corrected_error,float(np.max(np.abs(public-corrected))))
        max_legacy_force_error=max(max_legacy_force_error,float(np.max(np.abs(old[:,:3]-legacy['wrench'][:,:3]))))
        checks.append(bool(close(public[:,:3],independent[:,:3],rtol=2e-4,atol=.002)
            and close(public[:,3:],independent[:,3:],rtol=2e-4,atol=2e-6)
            and close(public,corrected,rtol=1e-5,atol=2e-5)
            and close(old[:,:3],legacy['wrench'][:,:3],rtol=2e-4,atol=.002)
            and close(old[:,3:],legacy['wrench'][:,3:],rtol=2e-4,atol=2e-6)))
        material=material_state(info['inverse'],info['tetrahedra'],info['materials'],q1,q0,dt)
        elastic=material['elastic_J']-initial['elastic_J']
        kinetic=float(.5*np.sum(info['mass'][:,None]*v1.astype(float)**2))
        body_delta=b1[:,:3].astype(float)-previous_body[:,:3].astype(float)
        right=-float(np.sum(independent[:,:3]*body_delta))
        left=-float(np.sum(previous_force*body_delta))
        cumulative['trap']+=.5*(left+right);cumulative['left']+=left;cumulative['right']+=right
        cumulative['elastic_endpoint']+=material['endpoint_elastic_work_J']
        cumulative['material_damp']+=material['endpoint_material_damping_work_J']
        cumulative['contact_damp']+=channels['endpoint_contact_damping_work_J']
        cumulative['friction']+=channels['endpoint_friction_work_J']
        pairs=channels['engaged_pairs']
        values=dict(elastic_J=elastic,kinetic_J=kinetic,contact_J=channels['contact_potential_J'],
            min_J=material['min_J'],max_J=material['max_J'],external_work_J=cumulative['trap'],
            left_work_J=cumulative['left'],right_work_J=cumulative['right'],
            endpoint_elastic_work_J=cumulative['elastic_endpoint'],
            endpoint_material_damping_work_J=cumulative['material_damp'],
            endpoint_contact_damping_work_J=cumulative['contact_damp'],endpoint_friction_work_J=cumulative['friction'],
            wrench=independent.tolist(),upper_height_m=float(np.ptp(q1[:,2].astype(float))),
            maximum_penetration_m=channels['maximum_penetration_m'],contact_count=channels['contact_count'],
            contact_flips_on=len(pairs-previous_pairs),contact_flips_off=len(previous_pairs-pairs))
        require(all(np.isfinite(value).all() for value in values.values()), 'Independent mechanical series became nonfinite')
        for name in names:series[name].append(values[name])
        previous_q,previous_v,previous_body,previous_force,previous_pairs=q1.copy(),v1.copy(),b1.copy(),independent[:,:3].copy(),pairs
        count+=1
    require(count==n,'Incomplete physical step capture cannot qualify')
    metrics=gate_metrics(series,substeps,iterations,float(info['mass'].sum()))
    metrics['all_independent_force_torque_comparisons_passed']=all(checks)
    metrics['accepted']=metrics['accepted'] and all(checks)
    metrics.update(substeps=substeps,iterations=iterations,actual_steps=count,
        actual_original_iterations=count*iterations,actual_relaxation_stages=count*iterations,
        achieved_hold_mean_nodal_height_m=float(np.mean(np.asarray(series['upper_height_m'])[config['common_hold_indices']])),
        achieved_hold_mean_nodal_strain=float(1.-np.mean(np.asarray(series['upper_height_m'])[config['common_hold_indices']])/info['height']),
        maximum_independent_force_error_N=max_force_error,maximum_independent_torque_error_Nm=max_torque_error,
        maximum_public_corrected_difference=max_public_corrected_error,maximum_independent_legacy_force_error_N=max_legacy_force_error)
    final={key:series[key][-1] for key in series if key!='wrench'}
    final['unaccounted_J']=final['external_work_J']-final['elastic_J']-final['kinetic_J']-(final['contact_J']-initial_potential) \
        -final['endpoint_material_damping_work_J']-final['endpoint_contact_damping_work_J']-final['endpoint_friction_work_J']
    final['endpoint_elastic_work_minus_strain_energy_change_J']=final['endpoint_elastic_work_J']-final['elastic_J']
    # Body poses are imposed at drive time k*dt. Include the first held pose
    # at each boundary, whose acquisition time is one step later.
    load_end=26*(substeps//16)
    return_end=66*(substeps//16)
    final['return_phase_boundary_work_J']=series['external_work_J'][return_end]-series['external_work_J'][50*(substeps//16)]
    final['through_loading_boundary_work_J']=series['external_work_J'][load_end]
    final['left_right_work_sensitivity_J']=abs(final['left_work_J']-final['right_work_J'])
    return dict(metrics=metrics,series=series,whole_cycle_ledger=final,
        last_iteration_state_sha256=last_iteration_digests,
        initial_elastic_reference_J=initial['elastic_J'],initial_contact_reference_J=initial_potential,
        endpoint_law_accounting_is_measured_heat=False,closed_energy_law_qualified=False)


def clean_owned_exit(record):
    return (record.get('status')=='exited' and type(record.get('returncode')) is int
        and record['returncode']==0 and record.get('stopped') is True
        and not any(record.get(k) for k in ('forced_kill','interruption_signal','termination_signal')))


def frozen_residual(raw):
    """Additional simultaneous-state diagnostic; never the staggered color RHS."""
    q=finite(raw['q_after_m'],(216,3)).astype(float)
    before=finite(raw['q_before_m'],(216,3)).astype(float)
    inertia=finite(raw['inertia_m'],(216,3)).astype(float)
    force=finite(raw['damped_elastic_N'],(216,3)).astype(float)+finite(raw['contact_N'],(216,3)).astype(float)
    mass=finite(raw['mass_kg'],(216,)).astype(float)
    dt=float(np.asarray(raw['dt_s']))
    require(math.isfinite(dt) and dt>0, 'Actual sample timestep required')
    residual=mass[:,None]*(inertia-q)/(dt*dt)+force
    return dict(maximum_iteration_update_m=float(np.linalg.norm(q-before,axis=1).max()),
        fixed_state_z_residual_RMS_N=float(np.sqrt(np.mean(residual[:,2]**2))),
        fixed_state_z_residual_sum_N=float(residual[:,2].sum()),residual_is_native_color_time_rhs=False)


class Archive:
    def __init__(self,root):
        self.root=Path(root).resolve()
        self.inputs={}

    def pin(self,path,expected=None):
        path=Path(path)
        path=path if path.is_absolute() else self.root/path
        require(path.resolve().is_relative_to(self.root), 'Audit artifact escaped the repository')
        raw=path.read_bytes()
        digest=hashlib.sha256(raw).hexdigest()
        self.inputs[str(path.relative_to(self.root))]=digest
        if expected is not None:
            require(type(expected) is str and len(expected)==64 and digest==expected, 'Retained bytes differ from their bound digest: '+str(path))
        return path,raw

    def json(self,path,expected=None):
        return json.loads(self.pin(path,expected)[1])

    def npz(self,path,expected=None):
        path,_=self.pin(path,expected)
        with np.load(path,allow_pickle=False) as source:
            result={name:finite(source[name]).copy() for name in source.files}
        return result

    def journal(self,path,expected):
        raw=self.pin(path,expected)[1]
        require(raw.endswith(b'\n') and b'\n\n' not in raw, 'Truncated or empty journal row')
        result=[json.loads(line) for line in raw.splitlines()]
        require(bool(result) and all(type(row) is dict for row in result), 'Nonempty actual record journal required')
        return result

    def copies(self,mapping,folder):
        require(type(mapping) is dict and bool(mapping),'Nonempty source/input admission required')
        for name,digest in mapping.items():
            require(type(name) is str and not Path(name).is_absolute() and '..' not in Path(name).parts,
                'Admitted path is not canonical')
            self.pin(name,digest);self.pin(Path(folder)/name,digest)


def validate_declaration(value):
    """Acceptance constants are local; the producer cannot relax this contract."""
    require(value['schema_version']=='native-contact-short-cycle-declaration-1'
        and value['phase_ticks']==[2,8,16,24,16,24] and value['phase_names']==['warmup','approach','load','hold','return','settle']
        and value['base_clock_Hz']==960 and value['total_ticks']==90 and value['total_s']==90./960.
        and value['factor']==.25 and value['initial_gap_m']==.00005 and value['radius_m']==.0003
        and value['platen_thickness_m']==.006 and value['target_true_height_strain']==.08
        and value['endpoint_convention']=='seat-minus0.08*actual_rest_height'
        and value['particle_count']==216 and value['tetrahedron_count']==625 and value['cells']==5
        and value['young_pa']==50000. and value['poisson']==.3 and value['metric_damping']==.2
        and value['contact_penalty_N_m']==1e6 and value['contact_damping']==.001 and value['friction']==.05
        and value['contact_capacity']==512 and value['gravity_m_s2']==[0.,0.,0.]
        and value['common_hold_ticks']==list(range(38,51)) and value['hold_sample_ticks']==[38,50]
        and value['max_SDK_invocations']==2160 and value['max_original_particle_iterations']==311040
        and value['cooperative_worker_budget_s']==600 and value['cooperative_matrix_budget_s']==1800,
        'Declared physical/method/clock/cost contract differs from approved design')
    require(value['acceptance']==dict(work_energy_ratio_strict=[.8,1.2],max_hold_imbalance=.05,
        minimum_J_strict=.1,maximum_paired_relative_difference_strict=.02,mass_relative_tolerance_strict=1e-5),
        'Acceptance limits differ from the fixed independent gates')
    profiles=value['profiles']
    require(len(profiles)==4,'All four profiles must be declared before execution')
    for row,(s,i) in zip(profiles,PROFILES,strict=True):
        config=schedule(s,i)
        require(row['substeps']==s and row['solver_iterations']==i and row['dt_s']==config['dt_s']
            and row['steps']==config['steps'] and row['numerical_factor']==.25
            and row['label']==f'substeps-{s}-iterations-{i}' and row['total_s']==90./960.
            and row['body_input_notification']=='public_BODY_Q' and row['graph_capture'] is False,
            'Exact predeclared2x2 profile required')
    return True


def audit_iterations(archive,case,metadata,model,substeps,iterations,last_iteration_digests):
    cfg=schedule(substeps,iterations)
    artifact=metadata['iteration_journal_artifact']
    require(artifact['path']=='iterations.jsonl','Exact iteration journal required')
    rows=archive.journal(case/artifact['path'],artifact['sha256'])
    selected=[i for i in (0,1,3,7,15,31,47,63,95,191) if i<iterations]
    expected={(step,iterations-1) for step in range(cfg['steps'])}
    expected|={(int(step),it) for step in cfg['sampled_steps'] for it in selected}
    require(len(rows)==len(expected) and {(r['step'],r['iteration']) for r in rows}==expected,
        'Iteration evidence must cover every last iteration and all predeclared detailed samples exactly')
    require([(r['step'],r['iteration']) for r in rows]==sorted(expected),'Iteration journal reordered/duplicated')
    residuals=[]
    for row in rows:
        step,it=row['step'],row['iteration']
        require(type(step) is int and type(it) is int,'Exact integer iteration coordinates required')
        prefix=f'iterations/step-{step:06d}-iteration-{it:03d}'
        require(row['path']==prefix+'.npz' and row['original_path']==prefix+'-original.npz','Unexpected iteration artifact path')
        raw=archive.npz(case/row['path'],row['sha256'])
        original=archive.npz(case/row['original_path'],row['original_sha256'])
        require(all(name in raw and np.array_equal(value,raw[name]) for name,value in original.items()),
            'Retained original numerical-stage input differs from post-stage evidence')
        verify_method(raw)
        if it==iterations-1:
            require(iteration_state_digest(raw)==last_iteration_digests[step],
                'Step artifact and exact same last-iteration raw snapshot differ')
        require(abs(float(np.asarray(raw['dt_s']))-cfg['dt_s'])<1e-12,'Iteration timestep differs from profile')
        detailed=step in cfg['sampled_steps'] and it in selected
        require(row['detailed_observer'] is detailed,'Scheduled detailed observer attribution differs')
        if detailed:
            for name in ('q','qd','displacements',*GUARDS):
                require(np.array_equal(finite(raw['observer_guard_before_'+name]),finite(raw['observer_guard_after_'+name])),
                    'Private observer changed a solver input/buffer: '+name)
            require(np.array_equal(raw['mass_kg'],model['particle_mass']),'Detailed residual mass changed')
            residuals.append(dict(step=step,iteration=it,**frozen_residual(raw)))
    return dict(retained_iteration_records=len(rows),detailed_residuals=residuals,
        all_intermediate_iterations_dumped=False,
        scope='Last iteration of every physical step plus predeclared detailed iteration samples; full execution counts are separate')


def _walk_frames(value,observed=None):
    if isinstance(value,dict):
        observed=value.get('observed_utc',observed)
        if type(value.get('pid')) is int and type(value.get('start_ticks')) is int and 'stat_before' in value:
            yield value,observed
        for child in value.values():yield from _walk_frames(child,observed)
    elif isinstance(value,list):
        for child in value:yield from _walk_frames(child,observed)


def verify_generation_frame(frame,pid,ticks,command,parent,root,life,observed=None,*,native_environment=False,runtime_sha=None):
    require(frame['pid']==pid and frame['start_ticks']==ticks,'Observed PID generation differs')
    before,after=[frame[name].rsplit(')',1)[1].split() for name in ('stat_before','stat_after')]
    require(all(raw.split(' ',1)[0]==str(pid) for raw in (frame['stat_before'],frame['stat_after']))
        and int(before[19])==int(after[19])==ticks and before[0] not in ('Z','X','x')
        and after[0] not in ('Z','X','x') and frame.get('argv',frame.get('command'))==command
        and frame['cwd']==str(root) and (parent is None or int(before[1])==int(after[1])==parent),
        'Observed raw PID/start/parent/argv/cwd binding failed')
    times=[frame[k] for k in ('observed_utc_start','observed_utc_end') if k in frame]
    if not times and observed is not None:times=[observed]
    require(bool(times) and all(datetime.fromisoformat(life['started_utc'])<=datetime.fromisoformat(t)<=datetime.fromisoformat(life['finished_utc']) for t in times),
        'Live process observation is not inside its exact clean owner lifetime')
    if native_environment:
        env=frame['environment']
        require(env.get('CUDA_VISIBLE_DEVICES')=='' and env.get('PYTHONNOUSERSITE')=='1'
            and env.get('PYTHONPATH')==str(root/'integrations/contact_cpu_bootstrap_v1'),
            'Observed native CPU process environment changed')
        executable=frame.get('executable',frame.get('exe'))
        require(executable==command[0] or command[0] in frame.get('maps',''), 'Actual isolated interpreter executable/mapping not observed')
        if 'executable_sha256' in frame and runtime_sha is not None:
            require(frame['executable_sha256']==runtime_sha,'Observed interpreter bytes differ')
    return True


def audit_ownership(archive,campaign,owner_record,host_observations,case_metadata):
    root=archive.root
    launch=archive.json(owner_record)
    life=archive.json(owner_record.parent/'command/owner.json')
    require(len(launch.get('jobs',[]))==1 and clean_owned_exit(life),'Clean exact outer ownership required')
    job=launch['jobs'][0]
    outer_admission=archive.json(owner_record.parent/'admission.json')
    require(outer_admission['software_gate']=='reports/software-qualification-168/qualification.json',
        'Fresh complete software168 admission required before actual execution')
    gate=archive.json(outer_admission['software_gate'],outer_admission['software_gate_sha256'])
    require(gate['status']=='passed' and gate['sources_unchanged_during_run'] is True
        and all(gate[name]==0 for name in ('failures','errors','skipped'))
        and datetime.fromisoformat(gate['supervision']['finished_utc'])<=datetime.fromisoformat(launch['created_utc']),
        'Actual141 cannot precede or bypass the fresh full source gate')
    for path,digest in gate['source_sha256'].items():archive.pin(path,digest)
    interpreter=str(root/'.cache/python-stability-001/install/bin/python3.12')
    producer=str(root/'scripts/probe_native_contact_short_cycle_cpu_v1.py')
    coordinator=[interpreter,'-X','faulthandler','-u',producer,'--output',str(campaign)]
    require(life['command']==coordinator and life['coordinator_pid']==job['pid'] and launch['output']==str(campaign),
        'Exact approved coordinator command/owner required')
    expected_outer=[interpreter,'-X','faulthandler','-u',str(root/'scripts/run_owned_command.py'),
        '--output',str(owner_record.parent/'command'),'--cwd',str(root),'--',*coordinator]
    # The outer standard-library launcher may explicitly disable site processing;
    # the actual scientific coordinator must keep the declared native bootstrap.
    allowed_outer=[expected_outer,[interpreter,'-S','-u',*expected_outer[4:]]]
    require(job['command'] in allowed_outer,'Unexpected outer command')
    outer_life=dict(life,started_utc=launch['created_utc'])
    expected=[dict(role='outer',pid=job['pid'],ticks=job['start_ticks'],command=job['command'],parent=None,life=outer_life,native=False),
              dict(role='coordinator',pid=life['owned_pid'],ticks=life['owned_start_ticks'],command=coordinator,parent=job['pid'],life=life,native=True)]
    for s,i in PROFILES:
        label=f'substeps-{s}-iterations-{i}'
        record=archive.json(campaign/('owner-'+label)/'owner.json')
        command=[interpreter,'-X','faulthandler','-u',producer,'--output',str(campaign/label),
            '--substeps',str(s),'--iterations',str(i),'--captured-input',str(campaign)]
        require(clean_owned_exit(record) and record['command']==command and record['coordinator_pid']==life['owned_pid']
            and datetime.fromisoformat(life['started_utc'])<=datetime.fromisoformat(record['started_utc'])
            <=datetime.fromisoformat(record['finished_utc'])<=datetime.fromisoformat(life['finished_utc']),
            'Incomplete/interrupted/forced-cleanup/foreign worker is ineligible')
        expected.append(dict(role=label,pid=record['owned_pid'],ticks=record['owned_start_ticks'],command=command,
            parent=life['owned_pid'],life=record,native=True,runtime_sha=case_metadata[(s,i)]['runtime']['runtime_file_sha256'][interpreter]))
    manifest=archive.json(host_observations)
    require(type(manifest.get('preterminal_paths')) is list and bool(manifest['preterminal_paths'])
        and type(manifest.get('postterminal_path')) is str,'Explicit existing host-proof paths required')
    frames=[]
    for path in manifest['preterminal_paths']:frames.extend(_walk_frames(archive.json(path)))
    for role in expected:
        candidates=[(f,t) for f,t in frames if f['pid']==role['pid'] and f['start_ticks']==role['ticks']]
        require(bool(candidates),'No genuine live-host observation for '+role['role'])
        errors=[]
        for frame,time in candidates:
            try:
                verify_generation_frame(frame,role['pid'],role['ticks'],role['command'],role['parent'],root,
                    role['life'],time,native_environment=role['native'],runtime_sha=role.get('runtime_sha'))
                break
            except (ValueError,KeyError,TypeError) as exc:errors.append(str(exc))
        else:raise ValueError('No exact complete live-host frame for '+role['role']+': '+repr(errors))
    terminal=archive.json(manifest['postterminal_path'])
    require(type(terminal.get('reviewer_host_pid')) is int and terminal['reviewer_host_pid']>1,
        'Genuine host observer identity required for terminal closure')
    rows=terminal['processes']
    require(datetime.fromisoformat(terminal['observed_utc'])>=max(datetime.fromisoformat(role['life']['finished_utc']) for role in expected),
        'Terminal-host absence must be observed after all original generations finish')
    for role in expected:
        matches=[r for r in rows if r['pid']==role['pid'] and r['recorded_start_ticks']==role['ticks']]
        require(len(matches)==1 and matches[0].get('same_generation_running') is False,
            'Every original outer/coordinator/worker generation must be inactive')
        row=matches[0]
        require(row.get('proc_exists') is False or (type(row.get('stat')) is str
            and (int(row['stat'].rsplit(')',1)[1].split()[19])!=role['ticks']
                or row['stat'].rsplit(')',1)[1].split()[0] in ('Z','X','x'))),
            'A present terminal process needs raw generation/state evidence')
    return dict(exact_clean_generations=len(expected),all_live_frames_bound=True,all_original_generations_inactive=True)


def assess_campaign(campaign,owner_record,host_observations,*,root):
    """Fail closed, preserving computed diagnostics even when a later gate fails."""
    archive=Archive(root)
    campaign,owner_record,host_observations=[Path(p).resolve() for p in (campaign,owner_record,host_observations)]
    checks,cases,metadata=[],{},{}
    error=None;ownership={};refinement={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    try:
        require(campaign.is_relative_to(archive.root/'reports') and owner_record.is_relative_to(archive.root/'reports')
            and owner_record.name=='launch.json' and host_observations.is_relative_to(archive.root/'reports'), 'Exact reports-owned campaign/owner/proofs required')
        archive.pin(DESIGN,DESIGN_SHA256)
        approval=archive.json('reports/native-contact-short-cycle-design-001/root-approval.json')
        require(approval['design_sha256']==DESIGN_SHA256,'Actual predeclared root approval differs')
        admission=archive.json(campaign/'admission.json')
        require(admission['schema_version']=='native-contact-short-cycle-cpu-admission-1','Exact short-cycle admission required')
        validate_declaration(admission['declaration'])
        archive.copies(admission['input_sha256'],campaign/'frozen')
        archive.copies(admission['source_sha256'],campaign/'sources')
        required={'labenv/contact_short_cycle_audit_v1.py','scripts/assess_native_contact_short_cycle_cpu_v1.py',
            'labenv/contact_short_cycle_contract_v1.py','scripts/probe_native_contact_short_cycle_cpu_v1.py',
            'labenv/contact_relaxation_cpu_kernels_v1.py','integrations/contact_cpu_bootstrap_v1/sitecustomize.py'}
        require(required.issubset(admission['source_sha256']),'Independent audit/method/bootstrap were not admitted before execution')
        aggregate=archive.json(campaign/'qualification.json')
        require(aggregate['schema_version']=='native-contact-short-cycle-cpu-probe-1','Exact capture manifest required')
        validate_declaration(aggregate['declaration'])
        check('producer_never_self_qualifies',all(aggregate[k] is False for k in
            ('force_acquisition_qualified','numerical_profile_qualified','full_native_lab_qualified','causal_explanation_qualified','GPU_qualification')))
        check('exact2160_issued_returned_and311040_original_iterations',aggregate['actual_solver_step_calls']==aggregate['solver_step_invocations_issued']==2160
            and aggregate['original_particle_iteration_calls']==311040)
        for s,i in PROFILES:
            label=f'substeps-{s}-iterations-{i}';folder=campaign/label
            case=archive.json(folder/'qualification.json',aggregate['case_qualification_sha256'][label])
            metadata[(s,i)]=case;cfg=schedule(s,i)
            require(case['schema_version']=='native-contact-short-cycle-cpu-case-1'
                and case['profile']==admission['declaration']['profiles'][PROFILES.index((s,i))], 'Exact declared case/profile required')
            require(case['actual_solver_step_calls']==case['solver_step_invocations_issued']==cfg['steps']
                and case['original_particle_iteration_calls']==case['numerical_underrelaxation_stage_calls']==cfg['steps']*i
                and case['pending_solver_step_index'] is None,'Incomplete call/iteration/stage accounting')
            require(case['actual_Warp_device']=='cpu' and case['visible_CUDA_devices']==[]
                and case['gpu_used'] is False,'Actual CPU device/CUDA visibility changed')
            require(case['input_sha256']==admission['input_sha256'],'Case inputs differ from predeclared matrix')
            archive.copies(case['source_sha256'],folder/'sources')
            require(all(case['source_sha256'].get(name)==value for name,value in admission['source_sha256'].items()),'Case source differs from original admission')
            runtime=case['runtime']
            interpreter=str(archive.root/'.cache/python-stability-001/install/bin/python3.12')
            require(runtime['executable']==interpreter and runtime['CUDA_VISIBLE_DEVICES']==''
                and runtime['PYTHONNOUSERSITE']=='1' and runtime['PYTHONPATH']==str(archive.root/'integrations/contact_cpu_bootstrap_v1')
                and runtime['versions']=={'newton':'1.5.2','warp-lang':'1.16.0','numpy':'2.3.1'}
                and runtime['runtime_file_sha256'][interpreter]=='87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82',
                'Exact isolated CPU/native runtime required')
            native=archive.root/'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages'
            require(set(runtime['package_paths'])=={'numpy','warp','newton'}
                and all(Path(path).resolve().is_relative_to(native) for path in runtime['package_paths'].values()),
                'Actual imported native package paths changed')
            required_sdk={str((native/relative).relative_to(archive.root)) for relative in (
                'newton/_src/solvers/vbd/particle_vbd_kernels.py',
                'newton/_src/solvers/vbd/vbd_coupling_kernels.py','newton/_src/geometry/types.py')}
            require(required_sdk.issubset(case['source_sha256']),'Actual material/contact/shape SDK law sources not bound')
            for path,digest in runtime['runtime_file_sha256'].items():archive.pin(path,digest)
            require(case['actual_model_counts']==dict(particle_count=216,tet_count=625,body_count=2,
                spring_count=0,tri_count=300,edge_count=450,shape_count=2),'Actual model topology/extra-force counts changed')
            model_artifact=case['actual_model_artifact']
            require(model_artifact['path']=='actual-model.npz','Exact actual model artifact required')
            model=archive.npz(folder/'actual-model.npz',model_artifact['sha256'])
            rows=archive.journal(folder/'steps.jsonl',case['step_journal_artifact']['sha256'])
            raw_steps=(archive.npz(folder/row['path'],row['sha256']) for row in rows)
            computed=analyze_steps(model,raw_steps,rows,s,i)
            computed['iteration_evidence']=audit_iterations(archive,folder,case,model,s,i,computed['last_iteration_state_sha256'])
            cases[(s,i)]=computed
            check(label+'_independent_raw_method_sensor_and_numerical_gates',computed['metrics']['accepted'])
        refinement=refinement_gates({key:value['metrics'] for key,value in cases.items()})
        check('all_four_single_parameter_refinement_pairs_below2percent',refinement['passed'])
        ownership=audit_ownership(archive,campaign,owner_record,host_observations,metadata)
        check('exact_current_frozen_source_raw_runtime_and_owned_host_closure',ownership['all_live_frames_bound'] and ownership['all_original_generations_inactive'])
        # Re-read every admitted input after computation. Current and frozen
        # source/raw digests must remain the same throughout this assessment.
        for name,digest in list(archive.inputs.items()):archive.pin(name,digest)
        check('all_assessment_inputs_unchanged_during_review',True)
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError) as exc:
        error=repr(exc)
    complete=error is None and len(cases)==4 and bool(checks) and all(row['passed'] for row in checks)
    return dict(schema_version='native-contact-short-cycle-independent-audit-1',status='qualified_bounded_cpu_short_cycle' if complete else 'not_qualified',
        bounded_cpu_short_cycle_numerical_qualified=complete,force_acquisition_qualified=complete,
        full_native_lab_qualified=False,GPU_qualification=False,empirical_material_qualified=False,
        original107_protocol_qualified=False,causal_whole_protocol_improvement_qualified=False,closed_energy_law_qualified=False,
        cases={f'substeps-{s}-iterations-{i}':value for (s,i),value in cases.items()},
        refinement=refinement,ownership=ownership,checks=checks,check_count=len(checks),error=error,input_sha256=archive.inputs,
        sdk_steps_performed_by_assessor=0,model_calls=False,process_signals_sent=False,
        scope='Independent exact retained-array/source/runtime/ownership assessment of one fixed accelerated synthetic CPU cycle; no empirical/rate/GPU/original107/full-room qualification')
