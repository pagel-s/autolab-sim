"""Gate a native solid profile on the complete predeclared numerical probe.

This is a configuration/lineage guard, not new physical qualification. A fresh
physically loaded device job is still required on every assay. Failed profiles
remain in the probe; a caller cannot choose a convenient lower-resolution pass.
"""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path


PROFILES = ((8, 12), (16, 12), (16, 48), (16, 96), (32, 48), (32, 96), (64, 96))
PARAMETERS = ('dimensions_m', 'mass_kg', 'young_pa', 'poisson', 'max_strain', 'cells')
EXPECTED_RUNTIME = {'newton': '1.5.2', 'warp-lang': '1.16.0'}
REQUIRED_SOURCES = {
    'scripts/probe_native_solid_numerics_v3.py', 'labenv/owned_lease_command_v1.py', 'labenv/spatial_process_refined_v2.py',
    'labenv/spatial_process_kernels.py', 'labenv/spatial_fem.py', 'labenv/gpu_lease.py',
    'labenv/owned_command.py', 'labenv/owned_job_dependency.py', 'labenv/graph_replay_equivalence_v1.py'}


def _finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate_solid_discretization(trace, job):
    import numpy as np
    cells = job['cells']
    rest, tets = np.asarray(trace['rest_positions_m']), np.asarray(trace['tetrahedra'])
    # Pinned Newton1.5.2 add_soft_grid uses five parity-alternating tetrahedra
    # per cell, not a generic six-tetrahedron cube decomposition.
    if rest.shape != ((cells + 1) ** 3, 3) or tets.shape != (5 * cells ** 3, 4):
        raise ValueError('Actual solid nodes/tetrahedra do not match the declared grid resolution')
    if not np.isfinite(rest).all() or len({tuple(p) for p in rest.tolist()}) != len(rest):
        raise ValueError('Actual solid grid has nonfinite or duplicate rest nodes')
    if len({tuple(sorted(t)) for t in tets.tolist()}) != len(tets):
        raise ValueError('Actual solid grid has duplicated tetrahedra')
    for axis, dimension in enumerate(job['dimensions_m']):
        levels = np.unique(rest[:, axis])
        if len(levels) != cells + 1 or not np.allclose(np.diff(levels), dimension / cells, rtol=1e-5, atol=1e-8):
            raise ValueError('Actual solid rest coordinates do not match the declared grid/dimensions')


def validate_probe_summary(admission, qualification, jobs):
    """Recompute the finest-pair gates rather than trusting a passed label."""
    if qualification.get('status') != 'passed':
        raise ValueError('Native solid refinement did not pass')
    if admission.get('execution_mode') != 'isolated_owned_worker_per_profile' or qualification.get('execution_mode') != admission['execution_mode']:
        raise ValueError('Only the actual complete isolated-worker numerical probe is eligible')
    from .graph_replay_equivalence_v1 import TOLERANCES
    if admission.get('graph_capture_substeps')!=2 or admission.get('baseline_replay_tolerances')!=TOLERANCES:
        raise ValueError('Actual bounded graph capture and predeclared baseline tolerances are required')
    if len(qualification.get('baseline_replay',[]))!=2 or any(row.get('status')!='passed'for row in qualification['baseline_replay']):
        raise ValueError('Both actual baseline replay comparisons must pass')
    if qualification.get('sources_unchanged') is not True or qualification.get('original_inputs_unchanged') is not True:
        raise ValueError('Numerical probe source/input closure is absent')
    if qualification.get('physical_model_changed') is not False:
        raise ValueError('This factory requires unchanged physical parameters')
    if admission.get('profiles') != [dict(substeps=s, iterations=i) for s, i in PROFILES]:
        raise ValueError('The complete predeclared profile sequence is required')
    expected_acceptance = dict(provider_work_energy_ratio=[.8, 1.2], max_hold_force_imbalance=.05,
        min_deformation_determinant=.1, finest_two_energy_relative_change_lt=.02,
        finest_two_reaction_relative_change_lt=.02, finest_two_work_relative_change_lt=.02)
    if admission.get('acceptance') != expected_acceptance or admission.get('fixed_contact_stiffness_N_per_m') != 1e6:
        raise ValueError('Native numerical acceptance gates or contact stiffness changed')
    if not isinstance(jobs, list) or len(jobs) != 2:
        raise ValueError('Both actual failed native loaded inputs are required')
    if any(set(job) != {'specimen_id', *PARAMETERS} for job in jobs):
        raise ValueError('Only the declared solid input schema is qualified')
    from .spatial_process_refined_v2 import validate_job
    for job in jobs:
        validate_job(job)
    if len({job['specimen_id'] for job in jobs}) != 2:
        raise ValueError('Two distinct actual specimen identities are required')
    if admission.get('runtime') != EXPECTED_RUNTIME:
        raise ValueError('Only the original native Newton1.5.2/Warp1.16 runtime is qualified')
    first = {key: jobs[0][key] for key in PARAMETERS}
    if any({key: job[key] for key in PARAMETERS} != first for job in jobs):
        raise ValueError('The probe must contain the identical two native physical profiles')
    if first['max_strain'] != .08 or first['young_pa'] != 50000. or first['poisson'] != .3 or first['cells'] != 5:
        raise ValueError('The probe changed the refused native material/strain/discretization')
    profiles = qualification.get('profiles')
    if not isinstance(profiles, list) or [(r.get('substeps'), r.get('iterations')) for r in profiles] != list(PROFILES):
        raise ValueError('A probe profile was missing, reordered or selectively removed')
    for profile in profiles:
        if profile.get('worker_clean_exit') is not True:
            raise ValueError('A crashed numerical profile cannot be hidden by a passed result')
        rows = profile.get('worlds')
        if not isinstance(rows, list) or len(rows) != 2:
            raise ValueError('Every numerical profile must retain both independent worlds')
        for row, job in zip(rows, jobs):
            if row.get('specimen_id') != job['specimen_id']:
                raise ValueError('Numerical profile lost its actual specimen identity')
            if any(not _finite(row.get(key)) for key in ('energy_J', 'reaction_N', 'work_J', 'work_energy_ratio', 'minimum_J', 'force_imbalance')):
                raise ValueError('Numerical result is missing or nonfinite')
            if row['energy_J'] <= 0 or row['reaction_N'] <= 0:
                raise ValueError('Numerical result lacks positive energy/reaction')
            ratio = row['work_J'] / row['energy_J']
            if not math.isclose(row['work_energy_ratio'], ratio, rel_tol=1e-12, abs_tol=1e-12):
                raise ValueError('Numerical work/energy readout changed')
            accepted = .8 < ratio < 1.2 and row['minimum_J'] > .1 and row['force_imbalance'] <= .05
            if row.get('accepted') is not accepted:
                raise ValueError('Numerical accepted flag differs from the unchanged gates')
    coarse, fine = profiles[-2:]
    for world in range(2):
        if coarse['worlds'][world]['accepted'] is not True or fine['worlds'][world]['accepted'] is not True:
            raise ValueError('Both finest profiles must pass in both worlds')
        for key in ('energy_J', 'reaction_N', 'work_J'):
            if abs(coarse['worlds'][world][key] / fine['worlds'][world][key] - 1) >= .02:
                raise ValueError('The finest numerical pair did not converge within2%')
    return dict(substeps=64, solver_iterations=96, contact_penalty=1e6,
                physical_parameters=deepcopy(first), runtime=deepcopy(admission.get('runtime')),
                scope='Bounded declared8%solid only; fresh device solve required, no empirical fidelity')


def load_qualified_profile(root, probe, *, expected_qualification_sha256=None, runtime=None):
    """Bind the closed probe and current solver bytes before constructing a device."""
    root, probe = Path(root).resolve(), Path(probe).resolve()
    probe.relative_to(root)
    raw = (probe / 'qualification.json').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if expected_qualification_sha256 is not None and digest != expected_qualification_sha256:
        raise ValueError('Numerical qualification bytes changed after configuration')
    qualification = json.loads(raw)
    admission = json.loads((probe / 'admission.json').read_bytes())
    inputs_raw = (probe / 'loaded-inputs.json').read_bytes()
    if hashlib.sha256(inputs_raw).hexdigest() != admission.get('input_batch_sha256'):
        raise ValueError('Actual numerical loaded inputs changed')
    jobs = json.loads(inputs_raw)['inputs']
    profile = validate_probe_summary(admission, qualification, jobs)
    sources = admission.get('source_sha256', {})
    if set(sources) != REQUIRED_SOURCES or qualification.get('source_sha256') != sources:
        raise ValueError('Numerical admission and qualification source sets differ')
    for name, sha in sources.items():
        path = (root / name).resolve()
        path.relative_to(root)
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha or hashlib.sha256((probe / 'sources' / name).read_bytes()).hexdigest() != sha:
            raise ValueError('A qualified solver or source copy changed:' + name)
    actual_runtime = runtime or {name: importlib.metadata.version(name) for name in ('newton', 'warp-lang')}
    if profile['runtime'] != actual_runtime:
        raise ValueError('Native solver runtime differs from the actual numerical probe')
    aliases = {}
    lease_path = probe / 'gpu-lease.json'
    coordinator_lease = json.loads(lease_path.read_bytes())
    if (coordinator_lease.get('path') != str(root / 'reports/.lab-gpu-owner.lock')
            or type(coordinator_lease.get('holder_pid')) is not int or coordinator_lease['holder_pid'] <= 0):
        raise ValueError('Isolated numerical coordinator lease identity is absent')
    aliases[str(lease_path.relative_to(root))] = hashlib.sha256(lease_path.read_bytes()).hexdigest()
    # Bind every raw result and trace, including failed coarse profiles. A future
    # evaluator can independently reopen them; the factory never hides failures.
    for substeps, iterations in PROFILES:
        directory = probe / f'substeps-{substeps:02d}-iterations-{iterations:02d}'
        row = qualification['profiles'][PROFILES.index((substeps, iterations))]
        owner_path = probe / 'owned-workers' / directory.name / 'owner.json'
        if row.get('worker_receipt') != str(owner_path.relative_to(probe)) or hashlib.sha256(owner_path.read_bytes()).hexdigest() != row.get('worker_sha256'):
            raise ValueError('An isolated numerical worker receipt changed or was misbound')
        owner = json.loads(owner_path.read_bytes())
        expected_command = [str(root / 'vendor/IsaacLab-Arena/.venv/bin/python'), '-X', 'faulthandler', '-u',
            str(root / 'scripts/probe_native_solid_numerics_v3.py'), '--worker', '--output', str(probe),
            '--substeps', str(substeps), '--iterations', str(iterations)]
        if (owner.get('status') != 'exited' or owner.get('returncode') != 0 or owner.get('stopped') is not True
                or owner.get('termination_signal') or owner.get('interruption_signal') or owner.get('command') != expected_command
                or type(owner.get('owned_pid')) is not int or owner['owned_pid'] <= 0
                or type(owner.get('owned_start_ticks')) is not int or owner['owned_start_ticks'] <= 0
                or owner.get('coordinator_pid') != coordinator_lease['holder_pid'] or owner.get('gpu_lease') != coordinator_lease):
            raise ValueError('Actual numerical worker did not exit cleanly under the exact coordinator lease')
        aliases[str(owner_path.relative_to(root))] = row['worker_sha256']
        batch_raw = (directory / 'batch.json').read_bytes()
        batch = json.loads(batch_raw)
        if batch.get('inputs') != jobs or batch.get('runtime') != actual_runtime:
            raise ValueError('Raw numerical batch lost actual input/runtime identity')
        expected = dict(substeps_per_frame=substeps, solver_iterations=iterations, contact_penalty=1e6, physical_model_unchanged=True,graph_capture_substeps=2)
        if batch.get('numerical_profile') != expected:
            raise ValueError('Raw numerical batch changed the declared physical profile')
        expected_sources = {Path(name).name: sources[name] for name in (
            'labenv/spatial_process_refined_v2.py', 'labenv/spatial_process_kernels.py', 'labenv/spatial_fem.py')}
        if batch.get('source_sha256') != expected_sources:
            raise ValueError('The raw numerical batch used different production/kernel/FEM sources')
        for name, sha in expected_sources.items():
            raw_source = (directory / name).read_bytes()
            if hashlib.sha256(raw_source).hexdigest() != sha:
                raise ValueError('A raw numerical batch source copy changed')
            aliases[str((directory / name).relative_to(root))] = sha
        if batch.get('world_count') != 2 or batch.get('newton_world_count') != 2 or set(batch.get('world_ids', [])) != {0, 1}:
            raise ValueError('Raw numerical jobs are not two independent Newton worlds')
        aliases[str((directory / 'batch.json').relative_to(root))] = hashlib.sha256(batch_raw).hexdigest()
        rows = qualification['profiles'][PROFILES.index((substeps, iterations))]['worlds']
        for world, result in enumerate(batch.get('results', [])):
            trace_path = directory / f'job-{world}' / 'spatial-trace.json'
            if (result.get('specimen_id') != jobs[world]['specimen_id']
                    or result.get('dimensions_m') != jobs[world]['dimensions_m']
                    or result.get('max_strain') != jobs[world]['max_strain']
                    or result.get('provider') != 'newton_spatial_neo_hookean_v1'
                    or result.get('device') != 'cuda:0'
                    or Path(result.get('trace_artifact', '')).resolve() != trace_path.resolve()):
                raise ValueError('Raw numerical result lost its live provider/specimen/trace identity')
            trace_raw = trace_path.read_bytes()
            sha = hashlib.sha256(trace_raw).hexdigest()
            if sha != result.get('trace_sha256') or sha != rows[world].get('trace_sha256'):
                raise ValueError('Raw numerical trace identity differs from the probe')
            trace = json.loads(trace_raw)
            if trace.get('specimen_id') != jobs[world]['specimen_id']:
                raise ValueError('Raw numerical trace belongs to a different specimen')
            if result.get('particle_count') != len(trace['rest_positions_m']) or result.get('tetrahedron_count') != len(trace['tetrahedra']):
                raise ValueError('Raw numerical world lost its actual particle/tetrahedron range')
            validate_solid_discretization(trace, jobs[world])
            expected_numerics = dict(dt_s=1 / (60 * substeps), iterations=iterations,
                substeps_per_frame=substeps, self_contact=False, per_vertex_contact_stiffness_N_per_m=1e6,graph_capture_substeps=2)
            if trace.get('numerics') != expected_numerics:
                raise ValueError('Actual nodal trace changed its timestep/iterations/contact model')
            from .spatial_fem import elastic_evidence
            independent = [elastic_evidence(trace['rest_positions_m'], f['positions_m'], trace['tetrahedra'],
                jobs[world]['young_pa'], jobs[world]['poisson']) for f in trace['frames']]
            for frame, evidence in zip(trace['frames'], independent):
                if any(not math.isclose(frame[key], evidence[key], rel_tol=1e-10, abs_tol=1e-12)
                       for key in ('energy_J', 'min_volume_ratio', 'max_volume_ratio', 'rest_volume_m3')):
                    raise ValueError('Numerical frame fields differ from independently recomputed nodal physics')
            volume = math.prod(jobs[world]['dimensions_m'])
            if not independent or not math.isclose(independent[0]['rest_volume_m3'], volume, rel_tol=1e-5):
                raise ValueError('Rest tetrahedra do not occupy the declared solid volume')
            material = dict(young_pa=jobs[world]['young_pa'], poisson=jobs[world]['poisson'],
                density_kg_m3=jobs[world]['mass_kg'] / volume)
            if trace.get('material') != material:
                raise ValueError('Actual nodal trace changed the material or loaded mass density')
            hold = [f for f in trace['frames'] if .85 <= f['time_s'] <= 1.05]
            if not hold:
                raise ValueError('Raw numerical trace has no declared hold window')
            actual = dict(energy_J=sum(f['energy_J'] for f in hold) / len(hold),
                reaction_N=sum(f['upper_reaction_N'][2] for f in hold) / len(hold),
                work_J=hold[-1]['external_platen_work_J'], minimum_J=min(f['min_volume_ratio'] for f in trace['frames']),
                force_imbalance=max(abs(f['upper_reaction_N'][2] + f['lower_reaction_N'][2]) / max(abs(f['upper_reaction_N'][2]), 1e-12) for f in hold))
            if any(not math.isclose(value, rows[world][key], rel_tol=1e-10, abs_tol=1e-12) for key, value in actual.items()):
                raise ValueError('Numerical summary does not match the actual nodal trace')
            scalar_fields = dict(elastic_strain_energy_J='energy_J', hold_reaction_N='reaction_N',
                external_platen_work_J='work_J', min_volume_ratio='minimum_J')
            if any(not _finite(result.get(key)) or not math.isclose(result[key], actual[name], rel_tol=1e-10, abs_tol=1e-12)
                   for key, name in scalar_fields.items()):
                raise ValueError('Raw numerical device result differs from the independent trace summary')
            domain = actual['minimum_J'] > .1 and actual['energy_J'] > 0 and .8 < actual['work_J'] / actual['energy_J'] < 1.2
            if result.get('within_declared_domain') is not domain:
                raise ValueError('Raw numerical domain flag differs from the unchanged physical gates')
            aliases[str(trace_path.relative_to(root))] = sha
        if len(batch.get('results', [])) != 2:
            raise ValueError('Raw numerical batch is missing an independent world')
        expected_worlds = [world for world, row in enumerate(batch['results']) for _ in range(row['particle_count'])]
        if batch.get('world_ids') != expected_worlds:
            raise ValueError('Actual particle-world assignments are not independent contiguous native jobs')
        expected_status = 'passed' if all(row['within_declared_domain'] for row in batch['results']) else 'invalid_numerical_domain'
        if batch.get('status') != expected_status:
            raise ValueError('Raw batch status masks a failed numerical result')
    from .graph_replay_equivalence_v1 import compare_trace_replay
    baseline=admission.get('baseline_traces',[])
    if len(baseline)!=2:raise ValueError('Both frozen actual103 baseline traces are required')
    for world,item in enumerate(baseline):
        original=(root/item['original_path']).resolve();original.relative_to(root)
        copied=(probe/item['copied_path']).resolve();copied.relative_to(probe/'baseline-traces')
        if hashlib.sha256(original.read_bytes()).hexdigest()!=item['sha256'] or hashlib.sha256(copied.read_bytes()).hexdigest()!=item['sha256']:
            raise ValueError('Original or copied graph baseline changed')
        actual=compare_trace_replay(json.loads(copied.read_bytes()),json.loads((probe/'substeps-08-iterations-12'/f'job-{world}'/'spatial-trace.json').read_bytes()))
        if actual!=qualification['baseline_replay'][world]or actual['status']!='passed':raise ValueError('Actual graph baseline equivalence does not match its receipt')
        aliases[str(original.relative_to(root))]=item['sha256'];aliases[str(copied.relative_to(root))]=item['sha256']
    profile.update(probe=str(probe.relative_to(root)), qualification_sha256=digest,
        admission_sha256=hashlib.sha256((probe / 'admission.json').read_bytes()).hexdigest(),
        input_batch_sha256=admission['input_batch_sha256'], raw_artifact_sha256=aliases)
    return profile


def require_qualified_jobs(jobs, profile):
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 2:
        raise ValueError('Only one or two freshly loaded native solid jobs are qualified')
    expected = profile['physical_parameters']
    for job in jobs:
        if set(job) != {'specimen_id', *PARAMETERS} or {key: job[key] for key in PARAMETERS} != expected:
            raise ValueError('A fresh loaded specimen is outside the qualified physical profile')


@dataclass(frozen=True)
class QualifiedInstrumentFactory:
    root: str
    probe: str
    qualification_sha256: str

    def __call__(self, **kwargs):
        profile = load_qualified_profile(self.root, self.probe,
            expected_qualification_sha256=self.qualification_sha256)
        return RefinedRoomSpatialInstrument(profile=profile, **kwargs)


from .room_instrument_runtime import RoomSpatialInstrument


class RefinedRoomSpatialInstrument(RoomSpatialInstrument):
    """Retain all physical loading, guard, display and raw readback checks."""
    def __init__(self, *, profile, **kwargs):
        self.qualified_profile = deepcopy(profile)
        super().__init__(**kwargs)
        self.report['qualified_numerical_profile'] = deepcopy(profile)

    def solve(self, parameters, batch_index):
        from .spatial_process_refined_v2 import solve_jobs
        require_qualified_jobs(parameters, self.qualified_profile)
        return solve_jobs(parameters, self.output / 'spatial-batches' / f'batch-{batch_index:03d}',
            substeps=self.qualified_profile['substeps'], solver_iterations=self.qualified_profile['solver_iterations'],
            contact_penalty=self.qualified_profile['contact_penalty'])
