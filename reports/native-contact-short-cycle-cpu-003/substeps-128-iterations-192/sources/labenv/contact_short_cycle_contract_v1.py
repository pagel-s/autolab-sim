"""Declared CPU short-cycle trajectory, clocks and attributed summary arithmetic.

This new physical trajectory and changed iteration method are not the original
107protocol. Numerical qualification requires a separate independent assessor.
No Newton/Warp import occurs in this module.
"""
import math
import numpy as np

PROFILES = ((64, 96), (64, 192), (128, 96), (128, 192))
PHASE_TICKS = (2, 8, 16, 24, 16, 24)
PHASE_NAMES = ('warmup', 'approach', 'load', 'hold', 'return', 'settle')
CLOCK_HZ = 960
TOTAL_TICKS = 90
HOLD_TICKS = (38, 50)
FACTOR = .25
CAPACITY = 512
MAX_SDK_CALLS = 2160
MAX_ORIGINAL_ITERATIONS = 311040
WORKER_BUDGET_S = 600.
MATRIX_BUDGET_S = 1800.


def require(value, message):
    if not value:
        raise ValueError(message)


def profile(substeps, iterations):
    require(type(substeps) is int and type(iterations) is int
            and (substeps, iterations) in PROFILES, 'Only the fixed four numerical conditions are allowed')
    n = TOTAL_TICKS * substeps // 16
    require(n * 16 == TOTAL_TICKS * substeps, 'Profile clock must terminate exactly')
    return dict(label=f'substeps-{substeps}-iterations-{iterations}', substeps=substeps,
        solver_iterations=iterations, dt_s=1. / (60 * substeps), steps=n,
        numerical_factor=FACTOR, total_s=TOTAL_TICKS / CLOCK_HZ,
        body_input_notification='public_BODY_Q', graph_capture=False,
        physical_scope='accelerated synthetic elastic numerical diagnostic; no empirical rate validation')


def declaration():
    return dict(schema_version='native-contact-short-cycle-declaration-1',
        profiles=[profile(*p) for p in PROFILES], phase_ticks=list(PHASE_TICKS),
        phase_names=list(PHASE_NAMES), base_clock_Hz=CLOCK_HZ,
        total_ticks=TOTAL_TICKS, total_s=TOTAL_TICKS / CLOCK_HZ,
        initial_gap_m=.00005, radius_m=.0003, platen_thickness_m=.006,
        target_true_height_strain=.08, endpoint_convention='seat-minus0.08*actual_rest_height',
        factor=FACTOR, particle_count=216, tetrahedron_count=625, cells=5,
        young_pa=50000., poisson=.3, metric_damping=.2,
        contact_penalty_N_m=1e6, contact_damping=.001, friction=.05,
        contact_capacity=CAPACITY, gravity_m_s2=[0., 0., 0.],
        hold_sample_ticks=list(HOLD_TICKS), common_hold_ticks=list(range(38, 51)),
        acceptance=dict(work_energy_ratio_strict=[.8, 1.2], max_hold_imbalance=.05,
            minimum_J_strict=.1, maximum_paired_relative_difference_strict=.02,
            mass_relative_tolerance_strict=1e-5),
        max_SDK_invocations=MAX_SDK_CALLS, max_original_particle_iterations=MAX_ORIGINAL_ITERATIONS,
        cooperative_worker_budget_s=WORKER_BUDGET_S, cooperative_matrix_budget_s=MATRIX_BUDGET_S,
        empirical_validation=False, GPU_qualification=False, room_qualification=False)


def position_at_step(step, substeps, height):
    """Authored upper-centre position consumed at k*dt, not acquisition time."""
    require(type(step) is int and step >= 0 and type(substeps) is int and substeps in (64, 128)
            and type(height) in (int, float) and math.isfinite(height) and .02 <= height <= .08,
            'Bounded actual step, profile and rest height required')
    tick = step * 16. / substeps
    require(tick < TOTAL_TICKS, 'No extra physical step beyond the declared cycle')
    seat = height + .0006 + .003
    initial, final = seat + .00005, seat - .08 * height
    boundaries = np.cumsum(PHASE_TICKS)
    phase = int(np.searchsorted(boundaries, tick, side='right'))
    if phase in (0, 5):
        return initial, PHASE_NAMES[phase]
    if phase == 3:
        return final, PHASE_NAMES[phase]
    start = 0 if phase == 0 else int(boundaries[phase - 1])
    u = (tick - start) / PHASE_TICKS[phase]
    require(0 <= u <= 1, 'Trajectory interpolation escaped its declared phase')
    blend = u ** 3 * (10. - 15. * u + 6. * u * u)
    lo, hi = (initial, seat) if phase == 1 else (seat, final) if phase == 2 else (final, initial)
    return lo + (hi - lo) * blend, PHASE_NAMES[phase]


def common_hold_indices(substeps):
    require(type(substeps) is int and substeps in (64, 128), 'Fixed sampling profile required')
    return np.asarray([tick * substeps // 16 - 1 for tick in range(38, 51)], dtype=np.int64)


def all_hold_indices(substeps):
    require(type(substeps) is int and substeps in (64, 128), 'Fixed sampling profile required')
    return np.arange(38 * substeps // 16 - 1, 50 * substeps // 16, dtype=np.int64)


def sampled_step_indices(substeps):
    """Predeclared detailed iteration snapshots; no outcome-dependent selection."""
    return frozenset(tick * substeps // 16 - 1 for tick in (2, 10, 11, 18, 26, 38, 50, 58, 66, 90))


def elastic_evidence(positions, tetrahedra, rest_inverse, materials):
    q = np.asarray(positions, dtype=float); tet = np.asarray(tetrahedra)
    inv, material = np.asarray(rest_inverse, dtype=float), np.asarray(materials, dtype=float)
    require(q.shape == (216, 3) and tet.shape == (625, 4) and tet.dtype.kind in 'iu'
            and inv.shape == (625, 3, 3) and material.shape == (625, 3)
            and np.isfinite(q).all() and np.isfinite(inv).all() and np.isfinite(material).all(),
            'Actual finite model inputs required for attributed energy')
    p = q[tet]
    F = np.stack([p[:, i] - p[:, 0] for i in (1, 2, 3)], axis=2) @ inv
    J = np.linalg.det(F); volume = 1. / (6. * np.linalg.det(inv))
    require(np.all(volume > 0), 'Positive oriented actual rest volume required')
    mu, lam = material[:, :2].T
    density = .5 * mu * (np.sum(F * F, axis=(1, 2)) - 3.) - mu * (J - 1.) + .5 * (lam + mu) * (J - 1.) ** 2
    return dict(elastic_J=float(np.dot(volume, density)), minimum_J=float(J.min()),
                maximum_J=float(J.max()), height_m=float(np.ptp(q[:, 2])))


def attributed_summary(rows, substeps, nominal_mass, actual_mass):
    require(isinstance(rows, list) and len(rows) == TOTAL_TICKS * substeps // 16,
            'Whole-cycle attributed summary cannot use a partial path')
    common, dense = common_hold_indices(substeps), all_hold_indices(substeps)
    require(len(common) == 13 and len(dense) > 13, 'Nonempty dense hold window required')
    body = np.asarray([row['public_wrench'] for row in rows], dtype=float)
    energy = float(np.mean([rows[i]['elastic_J'] for i in common]))
    reaction = float(body[common, 1, 2].mean())
    work = float(rows[int(common[-1])]['work_trapezoid_J'])
    mean_imbalance = float(np.linalg.norm(np.mean(body[common, 1, :3] + body[common, 0, :3], axis=0)) / max(abs(reaction), 1e-12))
    maximum_imbalance = float(np.max(np.abs(body[dense, 1, 2] + body[dense, 0, 2]) / np.maximum(np.abs(body[dense, 1, 2]), 1e-12)))
    minimum = min(row['minimum_J'] for row in rows)
    ratio = work / energy if energy > 0 else None
    accepted = (np.isfinite(body).all() and math.isfinite(energy) and math.isfinite(work)
        and energy > 0 and reaction > 1e-8 and ratio is not None and .8 < ratio < 1.2 and minimum > .1
        and mean_imbalance <= .05 and maximum_imbalance <= .05
        and abs(actual_mass / nominal_mass - 1) < 1e-5)
    return dict(energy_J=energy, reaction_N=reaction, loading_work_J=work,
        loading_work_energy_ratio=ratio, minimum_J=minimum,
        mean_hold_imbalance=mean_imbalance, maximum_hold_imbalance=maximum_imbalance,
        attributed_numerical_limits_passed=bool(accepted), numerical_profile_qualified=False,
        independent_assessment_required=True)
