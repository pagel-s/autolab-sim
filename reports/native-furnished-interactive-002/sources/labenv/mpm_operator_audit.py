"""Independent structural ownership checks; never numerical/material qualification.

FEM interpolation stores basis coefficients. Noninterpolating bases need the
coefficient of the constant unit function to recover the geometry-world label.
Both raw fields are retained. Only float32 roundoff is allowed when recovering
integer labels; no physical-response acceptance threshold is changed.
"""
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ANNOTATION = 'unit_normalized_geometry_coefficients_v1'
LABEL_ATOL = 8 * float(np.finfo(np.float32).eps)
SOURCE_NAMES = {
    'scripts/probe_mpm_operator_isolation.py', 'labenv/mpm_operator_kernels.py',
    'labenv/mpm_operator_audit.py', 'labenv/mpm_compression.py',
    'labenv/gpu_lease.py', 'labenv/owned_job_dependency.py', 'labenv/owned_command.py',
}
RUNTIME_NAMES = {
    'newton/_src/solvers/implicit_mpm/' + name for name in (
        'solver_implicit_mpm.py', 'implicit_mpm_model.py',
        'implicit_mpm_solver_kernels.py', 'rasterized_collisions.py',
    )
} | {
    'warp/_src/fem/geometry/nanogrid.py', 'warp/_src/fem/space/partition.py',
    'warp/_src/fem/operator.py', 'warp/_src/fem/integrate.py', 'warp/_src/sparse.py',
}


def partition_owner(offsets, count):
    offsets = np.asarray(offsets)
    if (offsets.ndim != 1 or len(offsets) < 2
            or not np.issubdtype(offsets.dtype, np.integer) or offsets[0] != 0
            or offsets[-1] != count or np.any(np.diff(offsets) <= 0)):
        raise ValueError('Complete strictly increasing integer environment offsets required')
    return np.searchsorted(offsets, np.arange(count), side='right') - 1


def geometry_labels(coefficients, units, worlds):
    coefficients = np.asarray(coefficients, dtype=np.float64)
    units = np.asarray(units, dtype=np.float64)
    if (type(worlds) is not int or worlds < 1 or coefficients.ndim != 1
            or not len(coefficients) or units.shape != coefficients.shape
            or not np.isfinite(coefficients).all() or not np.isfinite(units).all()
            or np.any(units == 0)):
        raise ValueError('Finite geometry and nonzero unit basis coefficients required')
    ratios = coefficients / units
    nearest = np.rint(ratios)
    errors = np.abs(ratios - nearest)
    if (not np.isfinite(ratios).all() or np.any(errors > LABEL_ATOL)
            or np.any(nearest < 0) or np.any(nearest >= worlds)):
        raise ValueError('Geometry annotation is not a world label within float32 roundoff')
    return nearest.astype(np.int64), dict(
        maximum_label_roundoff=float(errors.max()), label_absolute_tolerance=LABEL_ATOL,
        minimum_unit_coefficient=float(units.min()), maximum_unit_coefficient=float(units.max()),
    )


def matrix_ownership(offsets, columns, values, row_environment, column_environment,
                     *, row_counts=None, world_count=None):
    offsets = np.asarray(offsets); columns = np.asarray(columns); values = np.asarray(values)
    rows = np.asarray(row_environment); cols = np.asarray(column_environment)
    if (rows.ndim != 1 or cols.ndim != 1 or not len(rows) or not len(cols)
            or not np.issubdtype(rows.dtype, np.integer) or not np.issubdtype(cols.dtype, np.integer)
            or np.any(rows < 0) or np.any(cols < 0)
            or offsets.shape != (len(rows) + 1,) or not np.issubdtype(offsets.dtype, np.integer)
            or offsets[0] != 0 or np.any(np.diff(offsets) < 0)
            or columns.ndim != 1 or not np.issubdtype(columns.dtype, np.integer)
            or offsets[-1] != len(columns) or values.ndim < 1 or len(values) != len(columns)):
        raise ValueError('Complete block-CSR storage and integer geometry environments required')
    capacity = np.diff(offsets)
    counts = capacity if row_counts is None else np.asarray(row_counts)
    if (counts.shape != capacity.shape or not np.issubdtype(counts.dtype, np.integer)
            or np.any(counts < 0) or np.any(counts > capacity)):
        raise ValueError('Active row counts must fit each CSR row capacity')
    worlds = int(max(rows.max(), cols.max())) + 1 if world_count is None else world_count
    if type(worlds) is not int or worlds < 1 or np.any(rows >= worlds) or np.any(cols >= worlds):
        raise ValueError('Matrix world identities outside declared environments')
    row_index = np.repeat(np.arange(len(rows)), capacity)
    position = np.arange(len(columns)) - np.repeat(offsets[:-1], capacity)
    active = position < counts[row_index]
    active_columns = columns[active]; active_values = values[active]; active_rows = row_index[active]
    if (np.any(active_columns < 0) or np.any(active_columns >= len(cols))
            or not np.isfinite(active_values).all()):
        raise ValueError('Active matrix blocks must have finite values and valid columns')
    nonzero = (np.any(active_values.reshape(len(active_values), -1) != 0, axis=1)
               if len(active_values) else np.zeros(0, dtype=bool))
    crossing = (rows[active_rows] != cols[active_columns]) & nonzero
    exercised = [int(np.unique(active_rows[nonzero & (rows[active_rows] == i)]).size)
                 for i in range(worlds)]
    return dict(
        stored_capacity_blocks=len(columns), active_blocks=int(active.sum()),
        nonzero_blocks=int(nonzero.sum()), nonzero_rows_per_world=exercised,
        cross_world_nonzero_blocks=int(crossing.sum()),
        maximum_cross_world_absolute_entry=(float(np.max(np.abs(active_values[crossing])))
                                            if crossing.any() else 0.),
        passed=bool(not crossing.any() and all(exercised)),
        criterion='Exactly zero nonzero off-world blocks and exercised nonzero rows in every world.',
    )


def assess_arrays(meta, arrays, jobs):
    checks = []; matrices = {}; annotations = {}; geometries = {}
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    worlds = meta['world_count']
    if (type(worlds) is not int or worlds < 2 or len(jobs) != worlds
            or meta['annotation'] != ANNOTATION or meta['label_absolute_tolerance'] != LABEL_ATOL):
        raise ValueError('Explicit multiworld unit-normalized annotation contract required')
    for space in ('velocity', 'strain', 'collider'):
        env, info = geometry_labels(arrays[space + '_geometry_environment'],
                                    arrays[space + '_geometry_unit'], worlds)
        offsets = arrays[space + '_environment_offsets']; owners = partition_owner(offsets, len(env))
        check(space + '_all_worlds_have_geometry_nodes', set(env.tolist()) == set(range(worlds)))
        check(space + '_packed_offsets_match_independent_geometry_annotation',
              len(offsets) == worlds + 1 and np.array_equal(env, owners)
              and meta['spaces'][space]['node_count'] == len(env))
        geometries[space] = env; annotations[space] = info
    counts = [math.prod(round(v / j['particle_pitch_m']) for v in j['dimensions_m']) for j in jobs]
    particle_world = np.asarray(arrays['native_particle_world'])
    body_world = np.asarray(arrays['native_body_world']); shape_world = np.asarray(arrays['native_shape_world'])
    check('native_particle_worlds_match_input_packing', np.array_equal(particle_world, np.repeat(np.arange(worlds), counts))
          and meta['particle_count'] == sum(counts))
    expected_bodies = np.repeat(np.arange(worlds), 2)
    check('two_native_bodies_and_shapes_per_input_world', np.array_equal(body_world, expected_bodies)
          and np.array_equal(shape_world, expected_bodies))
    ids = np.asarray(arrays['collider_ids']); collider_world = np.asarray(arrays['native_collider_world'])
    bodies = np.asarray(arrays['native_collider_body'])
    if (ids.shape != geometries['collider'].shape or not np.issubdtype(ids.dtype, np.integer)
            or np.any(ids < -1) or collider_world.ndim != 1 or not len(collider_world)
            or not np.issubdtype(collider_world.dtype, np.integer)
            or np.any(collider_world < 0) or np.any(collider_world >= worlds)
            or bodies.shape != collider_world.shape or not np.issubdtype(bodies.dtype, np.integer)
            or np.any(bodies < 0) or np.any(bodies >= len(body_world))):
        raise ValueError('Complete native collider IDs, bodies and world identities required')
    known = ids >= 0
    if np.any(ids[known] >= len(collider_world)):
        raise ValueError('Collider identity outside native table')
    assigned = collider_world[ids[known]]; expected = geometries['collider'][known]
    check('active_nodes_query_only_their_actual_geometry_world', len(expected) > 0 and np.array_equal(assigned, expected))
    check('collider_bodies_belong_to_their_declared_world', np.array_equal(body_world[bodies], collider_world)
          and np.array_equal(np.sort(bodies), np.arange(len(body_world))))
    friction = np.asarray(arrays['collider_friction']); sentinel = np.asarray(meta['friction_markers'])
    check('distinct_declared_friction_markers', sentinel.shape == (worlds,)
          and np.array_equal(sentinel, [.11 + .11 * i for i in range(worlds)]))
    check('friction_marker_from_same_geometry_world', friction.shape == ids.shape
          and np.isfinite(friction).all() and sentinel.shape == (worlds,)
          and np.allclose(friction[known], sentinel[expected], rtol=0., atol=1e-6))
    active_counts = [int(np.sum(expected == i)) for i in range(worlds)]
    check('contact_lookup_exercised_in_every_world', all(n > 0 for n in active_counts))
    for name, row, col, block_shape in [('strain', 'strain', 'velocity', [1, 3]),
                                        ('compliance', 'strain', 'strain', [6, 6]),
                                        ('collider', 'collider', 'velocity', [1, 1])]:
        spec = meta['matrices'][name]; values = arrays[name + '_values']
        expected_shape = (len(values), *block_shape) if block_shape != [1, 1] else (len(values),)
        if (spec['nrow'] != len(geometries[row]) or spec['ncol'] != len(geometries[col])
                or spec['block_shape'] != block_shape or values.shape != expected_shape
                or spec['storage_blocks'] != len(values) or type(spec['compact']) is not bool):
            raise ValueError('Actual native matrix dimensions or storage representation differ')
        row_counts = None if spec['compact'] else arrays[name + '_row_counts']
        result = matrix_ownership(*(arrays[name + '_' + k] for k in ('offsets', 'columns', 'values')),
                                  geometries[row], geometries[col], row_counts=row_counts, world_count=worlds)
        matrices[name] = result
        check(name + '_no_off_world_nonzero_matrix_blocks', result['cross_world_nonzero_blocks'] == 0)
        check(name + '_nonzero_rows_exercised_in_every_world', all(result['nonzero_rows_per_world']))
    return dict(checks=checks, matrices=matrices, annotations=annotations,
                active_collider_nodes_per_world=active_counts,
                structural_checks_passed=all(c['passed'] for c in checks))


def audit_run(folder):
    folder = Path(folder).resolve(); checks = []; inputs = {}; error = None; result = None
    def bind(name, digest=None):
        path = (folder / name).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            raise ValueError('Missing or escaping operator evidence')
        raw = path.read_bytes(); sha = hashlib.sha256(raw).hexdigest(); inputs[name] = sha
        if digest is not None and sha != digest:
            raise ValueError('Operator evidence changed')
        return raw
    try:
        meta = json.loads(bind('operator.json'))
        if set(meta['source_sha256']) != SOURCE_NAMES or set(meta['runtime_source_sha256']) != RUNTIME_NAMES:
            raise ValueError('Complete exact application and executed SDK source sets required')
        jobs = json.loads(bind('inputs.json', meta['input_sha256']))
        bind('operator-arrays.npz', meta['arrays_sha256'])
        for name, digest in meta['source_sha256'].items(): bind('sources/' + name, digest)
        for name, digest in meta['runtime_source_sha256'].items(): bind('runtime-sources/' + name, digest)
        checks.append(dict(name='operator_only_scope_without_physics_or_root_cause_upgrade', passed=
            meta['status'] == 'assembled_operator_snapshot' and meta['schema'] == 'mpm_operator_isolation_v2'
            and meta['runtime_sources_unchanged_during_assembly'] is True
            and meta['solver_iterations_executed'] == 0 and meta['particle_advection_executed'] is False
            and meta['numerically_qualified'] is False and meta['integrated_native_instrument'] is False
            and meta['empirically_validated'] is False and meta['root_cause_established'] is False
            and meta['requested_device'] == meta['device'] and meta['device'] in ('cpu', 'cuda:0')))
        with np.load(folder / 'operator-arrays.npz', allow_pickle=False) as archive:
            result = assess_arrays(meta, {k: archive[k] for k in archive.files}, jobs)
        checks.extend(result['checks'])
    except (OSError, ValueError, KeyError, IndexError, TypeError, ZeroDivisionError) as exc:
        error = repr(exc); checks.append(dict(name='complete_readable_operator_evidence', passed=False))
    return dict(status='operator_checks_passed' if checks and all(c['passed'] for c in checks) else 'operator_checks_failed',
        checks=checks, error=error, measurements=result, input_sha256=inputs,
        audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        numerical_qualification=False, native_instrument_qualification=False, empirical_validation=False,
        root_cause_established=False,
        scope='Structural CPU/GPU operator snapshot only. No iterative convergence, cycle response, native coupling or material fidelity is qualified.')
