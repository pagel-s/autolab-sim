import ast
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.native_spatial_profile_v1 import PROFILES, REQUIRED_SOURCES, load_qualified_profile, require_qualified_jobs, validate_probe_summary, validate_solid_discretization
from labenv.spatial_fem import elastic_evidence,boundary_triangles
from labenv.graph_replay_equivalence_v1 import TOLERANCES,compare_trace_replay


def fixtures():
    jobs = [dict(specimen_id=f'world-{i}-epoch-1-specimen', dimensions_m=[.035, .03, .04],
        mass_kg=.008, young_pa=50000., poisson=.3, max_strain=.08, cells=5) for i in range(2)]
    admission = dict(profiles=[dict(substeps=s, iterations=i) for s, i in PROFILES],
        execution_mode='isolated_owned_worker_per_profile',graph_capture_substeps=2,baseline_replay_tolerances=dict(TOLERANCES),
        fixed_contact_stiffness_N_per_m=1e6, runtime={'newton': '1.5.2', 'warp-lang': '1.16.0'},
        acceptance=dict(provider_work_energy_ratio=[.8, 1.2], max_hold_force_imbalance=.05,
        min_deformation_determinant=.1, finest_two_energy_relative_change_lt=.02,
        finest_two_reaction_relative_change_lt=.02, finest_two_work_relative_change_lt=.02))
    profiles = []
    for index, (substeps, iterations) in enumerate(PROFILES):
        ratio = 1.6 if index == 0 else 1.05
        worlds = [dict(specimen_id=job['specimen_id'], energy_J=.0072,
            reaction_N=4.54, work_J=.0072 * ratio, work_energy_ratio=ratio,
            minimum_J=.96, force_imbalance=.003, accepted=index != 0) for job in jobs]
        profiles.append(dict(substeps=substeps, iterations=iterations, worlds=worlds, worker_clean_exit=True))
    qualification = dict(status='passed', sources_unchanged=True, original_inputs_unchanged=True,
        physical_model_changed=False, profiles=profiles, execution_mode='isolated_owned_worker_per_profile',baseline_replay=[dict(status='passed'),dict(status='passed')])
    return admission, qualification, jobs


def raw_fixture(root):
    admission, qualification, jobs = fixtures()
    probe = root / 'reports' / 'probe'
    probe.mkdir(parents=True)
    sources = {}
    for name in REQUIRED_SOURCES:
        source = root / name
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_text('source = 1\n')
        sources[name] = hashlib.sha256(source.read_bytes()).hexdigest()
        target = probe / 'sources' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    raw = json.dumps(dict(inputs=jobs, runtime=admission['runtime'])).encode()
    (probe / 'loaded-inputs.json').write_bytes(raw)
    admission.update(source_sha256=sources, input_batch_sha256=hashlib.sha256(raw).hexdigest())
    qualification['source_sha256'] = sources
    lease = dict(path=str(root / 'reports/.lab-gpu-owner.lock'), holder_pid=101, descriptor=5,
        inherited=False, release='Close descriptor; inherited children retain protection until exit')
    (probe / 'gpu-lease.json').write_text(json.dumps(lease))
    for index, (substeps, iterations) in enumerate(PROFILES):
        directory = probe / f'substeps-{substeps:02d}-iterations-{iterations:02d}'
        directory.mkdir()
        owner_path = probe / 'owned-workers' / directory.name / 'owner.json'
        owner_path.parent.mkdir(parents=True)
        owner = dict(status='exited', returncode=0, stopped=True, termination_signal=None,
            owned_pid=1000 + index, owned_start_ticks=2000 + index, coordinator_pid=101, gpu_lease=lease,
            command=[str(root / 'vendor/IsaacLab-Arena/.venv/bin/python'), '-X', 'faulthandler', '-u',
                str(root / 'scripts/probe_native_solid_numerics_v3.py'), '--worker', '--output', str(probe),
                '--substeps', str(substeps), '--iterations', str(iterations)])
        owner_path.write_text(json.dumps(owner))
        qualification['profiles'][index].update(worker_receipt=str(owner_path.relative_to(probe)),
            worker_sha256=hashlib.sha256(owner_path.read_bytes()).hexdigest())
        raw_sources = {Path(name).name: sources[name] for name in (
            'labenv/spatial_process_refined_v2.py', 'labenv/spatial_process_kernels.py', 'labenv/spatial_fem.py')}
        for name in raw_sources:
            (directory / name).write_bytes((root / 'labenv' / name).read_bytes())
        results = []
        for world, row in enumerate(qualification['profiles'][index]['worlds']):
            rest = [[x * .035 / 5, y * .03 / 5, z * .04 / 5] for z in range(6) for y in range(6) for x in range(6)]
            positions = [[x, y, z * .96] for x, y, z in rest]
            tets = []
            grid = lambda x, y, z: 36 * z + 6 * y + x
            for z in range(5):
                for y in range(5):
                    for x in range(5):
                        corners = [grid(x, y, z), grid(x + 1, y, z), grid(x + 1, y, z + 1), grid(x, y, z + 1),
                            grid(x, y + 1, z), grid(x + 1, y + 1, z), grid(x + 1, y + 1, z + 1), grid(x, y + 1, z + 1)]
                        pattern = ((0, 1, 4, 3), (2, 3, 6, 1), (5, 4, 1, 6), (7, 6, 3, 4), (4, 1, 6, 3)) if (x & 1) ^ (y & 1) ^ (z & 1) else (
                            (1, 2, 5, 0), (3, 0, 7, 2), (4, 7, 0, 5), (6, 5, 2, 7), (5, 2, 7, 0))
                        tets.extend([[corners[i] for i in indices] for indices in pattern])
            evidence = elastic_evidence(rest, positions, tets, 50000., .3)
            row.update(energy_J=evidence['energy_J'], work_J=evidence['energy_J'] * row['work_energy_ratio'],
                minimum_J=evidence['min_volume_ratio'])
            trace = dict(specimen_id=jobs[world]['specimen_id'], rest_positions_m=rest, tetrahedra=tets,surface_triangles=boundary_triangles(tets).tolist(),
                numerics=dict(dt_s=1 / (60 * substeps), iterations=iterations, substeps_per_frame=substeps,
                    self_contact=False, per_vertex_contact_stiffness_N_per_m=1e6,graph_capture_substeps=2),
                material=dict(young_pa=50000., poisson=.3, density_kg_m3=.008 / (.035 * .03 * .04)),
                frames=[dict(time_s=.9, positions_m=positions, **evidence,
                upper_reaction_N=[0., 0., row['reaction_N']],
                lower_reaction_N=[0., 0., -row['reaction_N'] * (1 - row['force_imbalance'])],
                external_platen_work_J=row['work_J'])])
            frame=trace['frames'][0];trace['frames']=[dict(deepcopy(frame),frame=i,time_s=(i+1)/60,upper_platen_center_m=[0.,0.,.04])for i in list(range(0,120,2))+[119]]
            trace_raw = json.dumps(trace).encode()
            row['trace_sha256'] = hashlib.sha256(trace_raw).hexdigest()
            trace_path = directory / f'job-{world}' / 'spatial-trace.json'
            trace_path.parent.mkdir(parents=True)
            trace_path.write_bytes(trace_raw)
            results.append(dict(trace_sha256=row['trace_sha256'], trace_artifact=str(trace_path),
                particle_count=216, tetrahedron_count=625, specimen_id=jobs[world]['specimen_id'],
                dimensions_m=jobs[world]['dimensions_m'], max_strain=.08, provider='newton_spatial_neo_hookean_v1',
                device='cuda:0', elastic_strain_energy_J=row['energy_J'], hold_reaction_N=row['reaction_N'],
                external_platen_work_J=row['work_J'], min_volume_ratio=row['minimum_J'], within_declared_domain=row['accepted']))
        batch = dict(status='passed' if all(r['within_declared_domain'] for r in results) else 'invalid_numerical_domain',
            inputs=jobs, runtime=admission['runtime'], results=results,
            source_sha256=raw_sources, world_count=2, newton_world_count=2, world_ids=[0] * 216 + [1] * 216,
            numerical_profile=dict(substeps_per_frame=substeps, solver_iterations=iterations,
                contact_penalty=1e6, physical_model_unchanged=True,graph_capture_substeps=2))
        (directory / 'batch.json').write_text(json.dumps(batch))
    admission['baseline_traces']=[];qualification['baseline_replay']=[]
    for world in range(2):
        current=json.loads((probe/'substeps-08-iterations-12'/f'job-{world}'/'spatial-trace.json').read_bytes())
        original=deepcopy(current);original['numerics'].pop('graph_capture_substeps')
        original_path=root/'reports/source-baseline'/f'job-{world}.json';original_path.parent.mkdir(parents=True,exist_ok=True);original_path.write_text(json.dumps(original))
        copied=probe/'baseline-traces'/f'job-{world}.json';copied.parent.mkdir(exist_ok=True);copied.write_bytes(original_path.read_bytes())
        admission['baseline_traces'].append(dict(original_path=str(original_path.relative_to(root)),copied_path=str(copied.relative_to(probe)),sha256=hashlib.sha256(copied.read_bytes()).hexdigest()))
        qualification['baseline_replay'].append(compare_trace_replay(original,current))
    (probe / 'admission.json').write_text(json.dumps(admission))
    (probe / 'qualification.json').write_text(json.dumps(qualification))
    return probe, admission['runtime']


class NumericalProfileContractTests(unittest.TestCase):
    def test_finest_converged_pair_required_and_coarse_failure_retained(self):
        admission, qualification, jobs = fixtures()
        profile = validate_probe_summary(admission, qualification, jobs)
        self.assertEqual((profile['substeps'], profile['solver_iterations']), (64, 96))
        self.assertFalse(qualification['profiles'][0]['worlds'][0]['accepted'])
        changed = deepcopy(qualification)
        changed['profiles'].pop(0)
        with self.assertRaises(ValueError):
            validate_probe_summary(admission, changed, jobs)

    def test_pass_label_cannot_mask_fine_failure_or_nonconvergence(self):
        admission, qualification, jobs = fixtures()
        for key, value in [('work_J', .012), ('reaction_N', 8.), ('energy_J', .02), ('force_imbalance', .2)]:
            with self.subTest(key=key):
                changed = deepcopy(qualification)
                changed['profiles'][-1]['worlds'][0][key] = value
                with self.assertRaises(ValueError):
                    validate_probe_summary(admission, changed, jobs)

    def test_identity_runtime_gates_and_source_closure_cannot_be_relaxed(self):
        admission, qualification, jobs = fixtures()
        for mutation in ('world', 'source', 'contact', 'gate', 'physics'):
            a, q = deepcopy(admission), deepcopy(qualification)
            if mutation == 'world': q['profiles'][-1]['worlds'][1]['specimen_id'] = jobs[0]['specimen_id']
            if mutation == 'source': q['sources_unchanged'] = False
            if mutation == 'contact': a['fixed_contact_stiffness_N_per_m'] = 1e3
            if mutation == 'gate': a['acceptance']['provider_work_energy_ratio'] = [.1, 10.]
            if mutation == 'physics': q['physical_model_changed'] = True
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                validate_probe_summary(a, q, jobs)

    def test_later_fresh_jobs_must_match_the_qualified_physics(self):
        a, q, jobs = fixtures()
        profile = validate_probe_summary(a, q, jobs)
        new = deepcopy(jobs)
        new[0]['specimen_id'] = 'world-0-epoch-2-specimen'
        require_qualified_jobs(new, profile)
        for key, value in [('mass_kg', .009), ('max_strain', .25), ('cells', 6), ('young_pa', 60000.)]:
            changed = deepcopy(new)
            changed[0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                require_qualified_jobs(changed, profile)

    def test_loader_reopens_every_profile_world_trace_and_source(self):
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            probe, runtime = raw_fixture(root)
            profile = load_qualified_profile(root, probe, runtime=runtime)
            self.assertEqual(len(profile['raw_artifact_sha256']), 54)
            trace = probe / 'substeps-08-iterations-12' / 'job-1' / 'spatial-trace.json'
            trace.write_bytes(trace.read_bytes() + b' ')
            with self.assertRaises(ValueError):
                load_qualified_profile(root, probe, runtime=runtime)

    def test_loader_refuses_changed_source_runtime_or_qualification_pin(self):
        for mutation in ('source', 'runtime', 'pin'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                probe, runtime = raw_fixture(root)
                if mutation == 'source': (root / 'labenv' / 'spatial_process_refined_v2.py').write_text('source = 2\n')
                if mutation == 'runtime': runtime = {'newton': '1.6.1', 'warp-lang': '1.17.0'}
                pin = '0' * 64 if mutation == 'pin' else None
                with self.assertRaises(ValueError):
                    load_qualified_profile(root, probe, runtime=runtime, expected_qualification_sha256=pin)

    def test_rehashed_trace_cannot_mask_wrong_numerics_or_nodal_energy(self):
        for mutation in ('numerics', 'nodes', 'raw_source'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as name:
                root = Path(name)
                probe, runtime = raw_fixture(root)
                directory = probe / 'substeps-64-iterations-96'
                if mutation == 'raw_source':
                    (directory / 'spatial_fem.py').write_text('source = 2\n')
                else:
                    trace_path = directory / 'job-1' / 'spatial-trace.json'
                    trace = json.loads(trace_path.read_bytes())
                    if mutation == 'numerics': trace['numerics']['iterations'] = 12
                    if mutation == 'nodes': trace['frames'][0]['positions_m'][-1][2] -= .003
                    trace_path.write_text(json.dumps(trace))
                    digest = hashlib.sha256(trace_path.read_bytes()).hexdigest()
                    batch = json.loads((directory / 'batch.json').read_bytes())
                    batch['results'][1]['trace_sha256'] = digest
                    (directory / 'batch.json').write_text(json.dumps(batch))
                    qualification = json.loads((probe / 'qualification.json').read_bytes())
                    qualification['profiles'][-1]['worlds'][1]['trace_sha256'] = digest
                    (probe / 'qualification.json').write_text(json.dumps(qualification))
                with self.assertRaises(ValueError):
                    load_qualified_profile(root, probe, runtime=runtime)

    def test_duplicate_specimens_or_unbounded_inputs_refused(self):
        for mutation in ('duplicate', 'nan_mass', 'dimension', 'runtime'):
            a, q, jobs = fixtures()
            if mutation == 'duplicate': jobs[1]['specimen_id'] = jobs[0]['specimen_id']
            if mutation == 'nan_mass': jobs[0]['mass_kg'] = float('nan')
            if mutation == 'dimension': jobs[0]['dimensions_m'] = [10., .03, .04]
            if mutation == 'runtime': a['runtime'] = {'newton': '1.6.1', 'warp-lang': '1.17.0'}
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                validate_probe_summary(a, q, jobs)

    def test_claimed_grid_resolution_requires_actual_nodes_and_uniform_levels(self):
        with tempfile.TemporaryDirectory() as name:
            probe, _ = raw_fixture(Path(name))
            trace = json.loads((probe / 'substeps-64-iterations-96' / 'job-0' / 'spatial-trace.json').read_bytes())
            _, _, jobs = fixtures()
            validate_solid_discretization(trace, jobs[0])
            for mutation in ('coarse', 'duplicate_tet', 'uneven_grid'):
                changed = deepcopy(trace)
                if mutation == 'coarse': changed['rest_positions_m'] = changed['rest_positions_m'][:8]
                if mutation == 'duplicate_tet': changed['tetrahedra'][0] = changed['tetrahedra'][1]
                if mutation == 'uneven_grid': changed['rest_positions_m'][0][0] += .001
                with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                    validate_solid_discretization(changed, jobs[0])

    def test_versioned_factory_preserves_every_existing_motor_and_science_method(self):
        root = Path(__file__).resolve().parents[1]
        old = ast.parse((root / 'integrations/arena/furnished_workflow_v1.py').read_text())
        new = ast.parse((root / 'integrations/arena/furnished_workflow_core_v2.py').read_text())
        for class_name in ('NativeFurnishedWorkflow', 'NativeWorkflowAction'):
            before = next(node for node in old.body if isinstance(node, ast.ClassDef) and node.name == class_name)
            after = next(node for node in new.body if isinstance(node, ast.ClassDef) and node.name == class_name)
            methods = lambda node: {child.name: ast.dump(child, include_attributes=False) for child in node.body
                if isinstance(child, ast.FunctionDef) and child.name != '__init__'}
            self.assertEqual(methods(before), methods(after))
            before_init = next(child for child in before.body if isinstance(child, ast.FunctionDef) and child.name == '__init__')
            after_init = deepcopy(next(child for child in after.body if isinstance(child, ast.FunctionDef) and child.name == '__init__'))
            if class_name == 'NativeFurnishedWorkflow':
                after_init.args.kwonlyargs = []
                after_init.args.kw_defaults = []
                after_init.body = [node for node in after_init.body if not (
                    isinstance(node, ast.If) and isinstance(node.test, ast.UnaryOp)
                    and isinstance(node.test.operand, ast.Call) and isinstance(node.test.operand.func, ast.Name)
                    and node.test.operand.func.id == 'callable')]
                for node in ast.walk(after_init):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'instrument_factory':
                        node.func.id = 'RoomSpatialInstrument'
            else:
                for node in ast.walk(after_init):
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'NativeFurnishedWorkflow':
                        node.keywords = [k for k in node.keywords if k.arg != 'instrument_factory']
            self.assertEqual(ast.dump(before_init, include_attributes=False), ast.dump(after_init, include_attributes=False))
        constructor = next(node for node in new.body if isinstance(node, ast.ClassDef) and node.name == 'NativeFurnishedWorkflow')
        init = next(node for node in constructor.body if isinstance(node, ast.FunctionDef) and node.name == '__init__')
        self.assertEqual([arg.arg for arg in init.args.kwonlyargs], ['instrument_factory'])
        self.assertEqual(init.args.kw_defaults, [None])
        factories = [node for node in ast.walk(init) if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == 'instrument_factory']
        self.assertEqual(len(factories), 1)
        self.assertFalse(any(isinstance(node, ast.Name) and node.id == 'RoomSpatialInstrument' for node in ast.walk(init)))


if __name__ == '__main__':
    unittest.main()
