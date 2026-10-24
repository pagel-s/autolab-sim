"""Construct the two declared finite specimens in actual pinned Newton on CPU.

No solver, collision pipeline, Kit/CUDA context, GPU lease or timestep is used.
Construction correspondence is distinct from force acquisition, numerical
convergence, empirical material validation and full-room execution. Continuum
tetra-volume inertia and the actual lumped nodal inertia are retained separately;
exact cross-engine dynamic-inertia correspondence is never inferred.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
from labenv.finite_specimen_contract_v1 import load_fixed_candidates
from labenv.owned_command import watch_parent

TOLERANCES = dict(continuum_relative=2e-5, continuum_mass_absolute_kg=1e-9,
                  centroid_absolute_m=3e-8, inertia_absolute_kg_m2=1e-12,
                  nodal_mass_relative=2e-5, nodal_mass_absolute_kg=1e-10,
                  inverse_rest_relative=2e-5, inverse_rest_absolute_per_m=.001,
                  placement_quantization_absolute_m=2e-8)
ORIGINS_M = [[0., 0., .0003], [.25, 0., .0003]]
RADIUS_M = .0003
DAMPING_PA_S = .2
ARRAY_NAMES = ('particle_q_m', 'particle_qd_m_s', 'particle_mass_kg',
    'particle_inv_mass_per_kg', 'particle_radius_m', 'particle_flags',
    'particle_world', 'tetrahedra', 'inverse_rest_matrices_per_m',
    'tet_materials', 'tet_activations', 'surface_triangles', 'tri_materials',
    'tri_areas_m2', 'edge_bending_properties', 'particle_colors', 'gravity_m_s2')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')


def imported_owned_python():
    """Actual imported project closure, including the labenv initializer."""
    paths = set()
    for module in tuple(sys.modules.values()):
        name = getattr(module, '__file__', None)
        if not name:
            continue
        path = Path(name).resolve()
        if not path.is_relative_to(ROOT) or path.suffix != '.py':
            continue
        relative = path.relative_to(ROOT)
        if relative.parts[0] in ('labenv', 'scripts', 'integrations'):
            paths.add(path)
    return paths


def continuum(q, tets, density):
    """Independent exact degree-two tetra-volume integrals, not the input helper."""
    q = np.asarray(q, dtype=float)
    tets = np.asarray(tets)
    if (q.ndim != 2 or q.shape[1] != 3 or not np.isfinite(q).all()
            or tets.ndim != 2 or tets.shape[1] != 4 or tets.dtype.kind not in 'iu'
            or np.any(tets < 0) or np.any(tets >= len(q))
            or type(density) not in (int, float) or not np.isfinite(density) or density <= 0):
        raise ValueError('Finite positions and exact integer tetrahedra/density required')
    p = q[tets]
    matrices = np.transpose(p[:, 1:]-p[:, :1], (0, 2, 1))
    volumes = np.linalg.det(matrices)/6.
    if not len(volumes) or np.any(volumes <= 0):
        raise ValueError('Actual positive oriented rest tetrahedra required')
    total = float(volumes.sum()); mass = total*density
    center = np.einsum('t,tki->i', volumes, p)/(4*total)
    relative = p-center
    sums = relative.sum(axis=1)
    second = (np.einsum('t,tki,tkj->ij', volumes, relative, relative)
              + np.einsum('t,ti,tj->ij', volumes, sums, sums))/(20*total)
    inertia = mass*(np.trace(second)*np.eye(3)-second)
    lumped = np.zeros(len(q), dtype=float)
    for i in range(4):
        np.add.at(lumped, tets[:, i], density*volumes/4)
    return dict(volume_m3=total, mass_kg=mass, centroid_m=center,
                inertia_kg_m2=inertia, volumes_m3=volumes,
                inverse_rest_matrices_per_m=np.linalg.inv(matrices), lumped_mass_kg=lumped)


def nodal_moments(q, mass):
    q, mass = np.asarray(q, dtype=float), np.asarray(mass, dtype=float)
    if mass.shape != (len(q),) or not np.isfinite(mass).all() or np.any(mass <= 0):
        raise ValueError('Positive finite actual nodal mass required')
    total = float(mass.sum()); center = np.einsum('n,ni->i', mass, q)/total
    local = q-center
    second = np.einsum('n,ni,nj->ij', mass, local, local)
    return dict(mass_kg=total, centroid_m=center,
                inertia_kg_m2=np.trace(second)*np.eye(3)-second)


def oriented_faces(faces):
    faces = np.asarray(faces)
    if faces.ndim != 2 or faces.shape[1] != 3 or faces.dtype.kind not in 'iu':
        raise ValueError('Exact integer triangle connectivity required')
    values = [min(tuple(row), tuple(np.roll(row, 1)), tuple(np.roll(row, 2))) for row in faces.tolist()]
    if len(values) != len(set(values)):
        raise ValueError('Duplicate boundary triangle')
    return set(values)


def assess_arrays(arrays, samples, declaration):
    """Reconstruct retained arrays. This pure function does not prove execution."""
    if set(arrays) != set(ARRAY_NAMES) or len(samples) != 2:
        raise ValueError('Exact two-world construction array inventory required')
    for name, value in arrays.items():
        if not isinstance(value, np.ndarray) or value.dtype.kind not in 'iuf' or not np.isfinite(value).all():
            raise ValueError('Finite numeric retained arrays required: '+name)
    for name in ('tetrahedra', 'surface_triangles', 'particle_world', 'particle_flags', 'particle_colors'):
        if arrays[name].dtype.kind not in 'iu':
            raise ValueError('No fractional/coerced integer arrays: '+name)
    counts = [len(s['mesh']['vertices_m']) for s in samples]
    tcounts = [len(s['mesh']['tetrahedra']) for s in samples]
    fcounts = [len(s['mesh']['surface_triangles']) for s in samples]
    n, nt, nf = sum(counts), sum(tcounts), sum(fcounts)
    shapes = dict(particle_q_m=(n, 3), particle_qd_m_s=(n, 3), particle_mass_kg=(n,),
        particle_inv_mass_per_kg=(n,), particle_radius_m=(n,), particle_flags=(n,), particle_world=(n,),
        tetrahedra=(nt, 4), inverse_rest_matrices_per_m=(nt, 3, 3), tet_materials=(nt, 3),
        tet_activations=(nt,), surface_triangles=(nf, 3), tri_materials=(nf, 5), tri_areas_m2=(nf,),
        particle_colors=(n,), gravity_m_s2=(3, 3))
    if any(arrays[k].shape != shape for k, shape in shapes.items()):
        raise ValueError('Actual model array shape/count differs from the two fixed meshes')
    edges = arrays['edge_bending_properties']
    if edges.ndim != 2 or edges.shape != (3*nf//2, 2):
        raise ValueError('Actual edge material rows require stiffness/damping columns')
    checks = []
    def check(name, fact): checks.append(dict(name=name, passed=bool(fact)))
    check('no_initial_motion_or_gravity', np.all(arrays['particle_qd_m_s'] == 0) and np.all(arrays['gravity_m_s2'] == 0))
    check('all_particles_free_active_and_positive_mass', np.all(arrays['particle_flags'] == 1) and np.all(arrays['particle_mass_kg'] > 0))
    check('positive_inverse_mass_consistent', np.all(arrays['particle_inv_mass_per_kg'] > 0) and np.allclose(arrays['particle_mass_kg']*arrays['particle_inv_mass_per_kg'], 1., rtol=2e-6, atol=0.))
    check('declared_actual_particle_radii', np.all(arrays['particle_radius_m'] == np.float32(RADIUS_M)))
    check('zero_surface_and_edge_constitutive_terms', np.all(arrays['tri_materials'] == 0) and np.all(edges == 0))
    check('zero_tet_activation_and_valid_colors', np.all(arrays['tet_activations'] == 0) and np.all(arrays['particle_colors'] >= 0))
    young, poisson = declaration['young_pa'], declaration['poisson']
    expected_material = np.asarray([young/(2*(1+poisson)), young*poisson/((1+poisson)*(1-2*poisson)), DAMPING_PA_S], dtype=np.float32)
    check('exact_declared_material_rows', np.array_equal(arrays['tet_materials'], np.broadcast_to(expected_material, (nt, 3))))
    rows = []; lo = ta = fa = 0
    for world, sample in enumerate(samples):
        hi, tb, fb = lo+counts[world], ta+tcounts[world], fa+fcounts[world]
        mesh = sample['mesh']; q = arrays['particle_q_m'][lo:hi].astype(float)
        canonical = np.asarray(mesh['vertices_m'], dtype=float)
        origin = np.asarray(ORIGINS_M[world], dtype=float)
        quantized = canonical.astype(np.float32)+origin.astype(np.float32)
        local_tets = arrays['tetrahedra'][ta:tb]-lo
        check(f'world{world}_exact_rest_placement', np.array_equal(q, quantized))
        check(f'world{world}_bounded_float32_placement', np.max(np.abs(q-(canonical+origin))) <= TOLERANCES['placement_quantization_absolute_m'])
        check(f'world{world}_exact_topology_and_world_partition', np.array_equal(local_tets, mesh['tetrahedra']) and np.all(arrays['particle_world'][lo:hi] == world))
        if not np.array_equal(local_tets, mesh['tetrahedra']):
            raise ValueError('Do not integrate retargeted or substituted actual tetrahedra')
        actual = continuum(q, local_tets, declaration['solid_density_kg_m3'])
        canonical_integral = continuum(canonical, np.asarray(mesh['tetrahedra'], dtype=np.int64), declaration['solid_density_kg_m3'])
        actual_nodal = nodal_moments(q, arrays['particle_mass_kg'][lo:hi])
        expected_nodal = nodal_moments(canonical, canonical_integral['lumped_mass_kg'])
        expected_faces = np.asarray(mesh['surface_triangles'], dtype=np.int64)
        check(f'world{world}_exact_oriented_boundary', oriented_faces(arrays['surface_triangles'][fa:fb]-lo) == oriented_faces(expected_faces))
        check(f'world{world}_actual_lumped_mass_distribution', np.allclose(arrays['particle_mass_kg'][lo:hi], actual['lumped_mass_kg'], rtol=TOLERANCES['nodal_mass_relative'], atol=TOLERANCES['nodal_mass_absolute_kg']))
        check(f'world{world}_native_rest_inverse_matrices', np.allclose(arrays['inverse_rest_matrices_per_m'][ta:tb], actual['inverse_rest_matrices_per_m'], rtol=TOLERANCES['inverse_rest_relative'], atol=TOLERANCES['inverse_rest_absolute_per_m']))
        triangles = q[arrays['surface_triangles'][fa:fb]-lo]
        areas = .5*np.linalg.norm(np.cross(triangles[:, 1]-triangles[:, 0], triangles[:, 2]-triangles[:, 0]), axis=1)
        check(f'world{world}_native_surface_areas', np.allclose(arrays['tri_areas_m2'][fa:fb], areas, rtol=2e-5, atol=1e-12))
        colors = arrays['particle_colors'][arrays['tetrahedra'][ta:tb]]
        check(f'world{world}_tet_color_independence', all(len(set(row)) == 4 for row in colors.tolist()))
        check(f'world{world}_rest_volume_corresponds_to_fixed_contract', np.isclose(actual['volume_m3'], sample['volume_m3'], rtol=TOLERANCES['continuum_relative'], atol=1e-13))
        check(f'world{world}_actual_native_mass_corresponds_to_fixed_contract', np.isclose(actual_nodal['mass_kg'], sample['mass_kg'], rtol=TOLERANCES['continuum_relative'], atol=TOLERANCES['continuum_mass_absolute_kg']))
        check(f'world{world}_actual_continuum_com_and_inertia', np.allclose(actual['centroid_m']-origin, sample['centroid_m'], rtol=0., atol=TOLERANCES['centroid_absolute_m']) and np.allclose(actual['inertia_kg_m2'], sample['inertia_kg_m2'], rtol=TOLERANCES['continuum_relative'], atol=TOLERANCES['inertia_absolute_kg_m2']))
        check(f'world{world}_actual_lumped_com_and_inertia_match_declared_discretization', np.allclose(actual_nodal['centroid_m']-origin, expected_nodal['centroid_m'], rtol=0., atol=TOLERANCES['centroid_absolute_m']) and np.allclose(actual_nodal['inertia_kg_m2'], expected_nodal['inertia_kg_m2'], rtol=TOLERANCES['continuum_relative'], atol=TOLERANCES['inertia_absolute_kg_m2']))
        gap = float(np.linalg.norm(actual_nodal['inertia_kg_m2']-actual['inertia_kg_m2'])/np.linalg.norm(actual['inertia_kg_m2']))
        continuum_eigenvalues = np.linalg.eigvalsh(actual['inertia_kg_m2'])
        nodal_eigenvalues = np.linalg.eigvalsh(actual_nodal['inertia_kg_m2'])
        check(f'world{world}_both_reconstructed_inertias_positive_definite', np.all(continuum_eigenvalues > 0) and np.all(nodal_eigenvalues > 0))
        rows.append(dict(world=world, specimen_id=sample['id'], vertices=counts[world], tetrahedra=tcounts[world],
            surface_triangles=fcounts[world], actual_rest_volume_m3=actual['volume_m3'],
            actual_particle_mass_sum_kg=actual_nodal['mass_kg'], declared_mass_kg=sample['mass_kg'],
            actual_nodal_centroid_world_m=actual_nodal['centroid_m'].tolist(),
            actual_continuum_centroid_world_m=actual['centroid_m'].tolist(),
            actual_continuum_inertia_kg_m2=actual['inertia_kg_m2'].tolist(),
            actual_nodal_mass_inertia_kg_m2=actual_nodal['inertia_kg_m2'].tolist(),
            actual_continuum_inertia_eigenvalues_kg_m2=continuum_eigenvalues.tolist(),
            actual_nodal_inertia_eigenvalues_kg_m2=nodal_eigenvalues.tolist(),
            relative_frobenius_nodal_vs_continuum_inertia_gap=gap,
            dynamic_inertia_correspondence_qualified=False,
            maximum_rest_placement_quantization_m=float(np.max(np.abs(q-(canonical+origin))))))
        lo, ta, fa = hi, tb, fb
    passed = bool(checks) and all(c['passed'] for c in checks)
    return dict(status='passed' if passed else 'failed_checks', array_contract_verified=passed,
                checks=checks, worlds=rows, dynamic_inertia_correspondence_qualified=False,
                force_acquisition_qualified=False, numerical_profile_qualified=False,
                full_native_lab_qualified=False, material_empirically_validated=False)


def main():
    watch_parent(); parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidates', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); out = args.output.resolve(); out.mkdir(parents=True, exist_ok=False)
    report = dict(status='initializing', scope=__doc__, actual_solver_step_calls=0,
        cpu_construction_qualified=False, dynamic_inertia_correspondence_qualified=False,
        force_acquisition_qualified=False, numerical_profile_qualified=False,
        full_native_lab_qualified=False, material_empirically_validated=False)
    try:
        if os.environ.get('CUDA_VISIBLE_DEVICES') != '':
            raise ValueError('Explicit empty CUDA_VISIBLE_DEVICES required')
        runtime = {name: importlib.metadata.version(name) for name in ('newton', 'warp-lang', 'numpy')}
        if runtime['newton'] != '1.5.2' or runtime['warp-lang'] != '1.16.0':
            raise ValueError('Pinned native Newton1.5.2/Warp1.16.0 required')
        import warp as wp
        import newton
        from newton._src.sim import builder as sdk_builder, model as sdk_model, state as sdk_state
        from newton._src.geometry import types as sdk_types
        candidates = args.candidates.resolve(); candidates.relative_to(ROOT)
        prepared = load_fixed_candidates(candidates); samples = prepared['samples']
        declaration = json.loads((candidates/'declaration.json').read_bytes())
        inputs = [candidates/'declaration.json', candidates/'preparation.json']
        source_preparation = json.loads((candidates/'preparation.json').read_bytes())
        inputs += [candidates/row['mesh_file'] for row in source_preparation['candidates']]
        imported_before = imported_owned_python()
        sources = sorted(set([Path(__file__), ROOT/'labenv/finite_specimen_contract_v1.py',
            ROOT/'labenv/architected_geometry.py', ROOT/'labenv/spatial_fem.py',
            ROOT/'labenv/owned_command.py', ROOT/'scripts/run_owned_command.py',
            *[Path(module.__file__).resolve() for module in (sdk_builder, sdk_model, sdk_state, sdk_types)]]) | imported_before)
        source_hashes = {str(p.relative_to(ROOT)): sha(p) for p in sources}
        input_hashes = {str(p.relative_to(ROOT)): sha(p) for p in inputs}
        for category, paths in (('sources', sources), ('inputs', inputs)):
            for path in paths:
                target = out/category/path.relative_to(ROOT); target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
        save(out/'admission.json', dict(schema_version='native-finite-construction-1',
            runtime=runtime, source_sha256=source_hashes, input_sha256=input_hashes,
            tolerances=TOLERANCES, origins_m=ORIGINS_M, particle_radius_m=RADIUS_M,
            material_damping_Pa_s=DAMPING_PA_S, mass_assignment='Unmodified SDK add_soft_mesh tetra-volume/4 allocation; no mass reassignment',
            dynamic_inertia_policy='Retain both actual nodal and continuum integrals; exact dynamic correspondence is NOT qualified',
            scope=__doc__, created_utc=datetime.now(timezone.utc).isoformat()))
        wp.config.kernel_cache_dir = str(out/'warp-cpu-cache'); wp.init(); wp.set_device('cpu')
        if wp.get_cuda_devices(): raise RuntimeError('CPU-only construction unexpectedly sees CUDA devices')
        b = newton.ModelBuilder(); b.gravity = wp.vec3(0., 0., 0.)
        young, poisson = declaration['young_pa'], declaration['poisson']
        mu, lam = young/(2*(1+poisson)), young*poisson/((1+poisson)*(1-2*poisson))
        for world, sample in enumerate(samples):
            b.begin_world()
            b.add_soft_mesh(pos=wp.vec3(*ORIGINS_M[world]), rot=wp.quat_identity(), scale=1.,
                vel=wp.vec3(0., 0., 0.), vertices=sample['mesh']['vertices_m'],
                indices=np.asarray(sample['mesh']['tetrahedra'], dtype=np.int64).ravel().tolist(),
                density=declaration['solid_density_kg_m3'], k_mu=mu, k_lambda=lam,
                k_damp=DAMPING_PA_S, particle_radius=RADIUS_M, validate_mesh=True, label=sample['id'])
            b.end_world()
        b.color(); model = b.finalize(device='cpu'); state = model.state()
        colors = np.full(model.particle_count, -1, dtype=np.int32)
        for color, group in enumerate(model.particle_color_groups):
            ids = group.numpy()
            if np.any(colors[ids] != -1): raise RuntimeError('Duplicate actual SDK color membership')
            colors[ids] = color
        arrays = dict(particle_q_m=state.particle_q.numpy(), particle_qd_m_s=state.particle_qd.numpy(),
            particle_mass_kg=model.particle_mass.numpy(), particle_inv_mass_per_kg=model.particle_inv_mass.numpy(),
            particle_radius_m=model.particle_radius.numpy(), particle_flags=model.particle_flags.numpy(),
            particle_world=model.particle_world.numpy(), tetrahedra=model.tet_indices.numpy().reshape(-1, 4),
            inverse_rest_matrices_per_m=model.tet_poses.numpy(), tet_materials=model.tet_materials.numpy(),
            tet_activations=model.tet_activations.numpy(), surface_triangles=model.tri_indices.numpy().reshape(-1, 3),
            tri_materials=model.tri_materials.numpy(), tri_areas_m2=model.tri_areas.numpy(),
            edge_bending_properties=model.edge_bending_properties.numpy(), particle_colors=colors,
            gravity_m_s2=model.gravity.numpy())
        np.savez_compressed(out/'model-arrays.npz', **arrays)
        metadata = dict(device=str(model.device), world_count=model.world_count, body_count=model.body_count,
            shape_count=model.shape_count, particle_count=model.particle_count, tet_count=model.tet_count,
            triangle_count=model.tri_count, edge_count=model.edge_count, color_group_count=len(model.particle_color_groups),
            actual_solver_step_calls=0, CUDA_VISIBLE_DEVICES=os.environ['CUDA_VISIBLE_DEVICES'],
            actual_cuda_device_count=len(wp.get_cuda_devices()))
        save(out/'model-metadata.json', metadata)
        assessment = assess_arrays(arrays, samples, declaration)
        additional = [dict(name='actual_pinned_cpu_model_two_worlds_without_rigid_bodies',
            passed=metadata['device'] == 'cpu' and metadata['world_count'] == 2 and metadata['body_count'] == 0 and metadata['shape_count'] == 0 and metadata['actual_cuda_device_count'] == 0),
            dict(name='all_current_and_retained_source_bytes_unchanged', passed=all(sha(ROOT/name) == value == sha(out/'sources'/name) for name, value in source_hashes.items())),
            dict(name='actual_owned_import_closure_unchanged_after_construction', passed=imported_owned_python() == imported_before),
            dict(name='all_current_and_retained_fixed_input_bytes_unchanged', passed=all(sha(ROOT/name) == value == sha(out/'inputs'/name) for name, value in input_hashes.items()))]
        checks = assessment['checks']+additional; passed = all(c['passed'] for c in checks)
        report.update(assessment, status='passed' if passed else 'failed_checks',
            runtime=runtime, source_sha256=source_hashes, input_sha256=input_hashes, checks=checks,
            cpu_construction_qualified=passed, actual_model=metadata,
            raw_artifacts={name: sha(out/name) for name in ('admission.json', 'model-arrays.npz', 'model-metadata.json')})
    except BaseException as exc:
        report.update(status='failed_runtime', error=repr(exc)); raise
    finally:
        save(out/'qualification.json', report)
    return 0 if report['status'] == 'passed' else 1


if __name__ == '__main__':
    raise SystemExit(main())
