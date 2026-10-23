"""Typed, retained runtime-baseline evidence for a NEW machine-control diagnostic.

A numerically rejected but complete graph2 probe is eligible as replay evidence;
it is never described as a qualified scientific profile. Every raw worker, trace,
source and original graph baseline is reopened, not inferred from a passed flag.
"""
from copy import deepcopy
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path

from .native_spatial_profile_v1 import PROFILES,PARAMETERS,EXPECTED_RUNTIME,REQUIRED_SOURCES,validate_solid_discretization


def _finite(value):return type(value) in (int,float) and math.isfinite(value)


def _inside(path,boundary):
    result=Path(path).resolve();result.relative_to(Path(boundary).resolve());return result


def validate_runtime_completion(admission,qualification,jobs):
    from .graph_replay_equivalence_v1 import TOLERANCES
    if qualification.get('status') not in ('passed','failed_checks'):
        raise ValueError('A terminal complete numerical assessment is required')
    if qualification.get('full_lab_qualified') is not False:
        raise ValueError('A numerical baseline cannot qualify a whole laboratory')
    if (admission.get('execution_mode')!='isolated_owned_worker_per_profile'
            or qualification.get('execution_mode')!=admission['execution_mode']
            or admission.get('graph_capture_substeps')!=2
            or admission.get('baseline_replay_tolerances')!=TOLERANCES):
        raise ValueError('Actual graph2 isolated-worker baseline required')
    if qualification.get('sources_unchanged') is not True or qualification.get('original_inputs_unchanged') is not True or qualification.get('physical_model_changed') is not False:
        raise ValueError('Actual unchanged source/input/physical-model closure required')
    expected_acceptance=dict(provider_work_energy_ratio=[.8,1.2],max_hold_force_imbalance=.05,min_deformation_determinant=.1,
        finest_two_energy_relative_change_lt=.02,finest_two_reaction_relative_change_lt=.02,finest_two_work_relative_change_lt=.02)
    if admission.get('acceptance')!=expected_acceptance or admission.get('fixed_contact_stiffness_N_per_m')!=1e6 or admission.get('runtime')!=EXPECTED_RUNTIME:
        raise ValueError('Baseline changed original gates/contact/native runtime')
    if admission.get('profiles')!=[dict(substeps=s,iterations=i) for s,i in PROFILES]:
        raise ValueError('Every predeclared numerical profile is required')
    if len(jobs)!=2 or len({j['specimen_id'] for j in jobs})!=2:
        raise ValueError('Both distinct physically loaded specimens required')
    from .spatial_process_refined_v2 import validate_job
    for job in jobs:validate_job(job)
    first={k:jobs[0][k] for k in PARAMETERS}
    if any({k:j[k] for k in PARAMETERS}!=first for j in jobs) or any(first[k]!=v for k,v in dict(max_strain=.08,young_pa=50000.,poisson=.3,cells=5).items()):
        raise ValueError('Actual refused solid material/mass/dimensions/strain changed')
    rows=qualification.get('profiles')
    if not isinstance(rows,list) or [(r.get('substeps'),r.get('iterations')) for r in rows]!=list(PROFILES):
        raise ValueError('No numerical profile may be omitted or reordered')
    for row in rows:
        if row.get('worker_clean_exit') is not True or len(row.get('worlds',[]))!=2:
            raise ValueError('Every declared worker must have two cleanly completed actual worlds')
        for value,job in zip(row['worlds'],jobs):
            if value.get('specimen_id')!=job['specimen_id'] or any(not _finite(value.get(k)) for k in ('energy_J','reaction_N','work_J','work_energy_ratio','minimum_J','force_imbalance')):
                raise ValueError('Baseline result lost finite per-world specimen identity')
            if value['energy_J']<=0 or value['reaction_N']<=0:raise ValueError('Positive actual energy/reaction required')
            ratio=value['work_J']/value['energy_J']
            accepted=.8<ratio<1.2 and value['minimum_J']>.1 and value['force_imbalance']<=.05
            if not math.isclose(ratio,value['work_energy_ratio'],rel_tol=1e-12,abs_tol=1e-12) or value.get('accepted') is not accepted:
                raise ValueError('Baseline result flags differ from unchanged numerical gates')
    checks=qualification.get('checks',{})
    if checks.get('all_seven_isolated_workers_completed_cleanly') is not True or checks.get('actual_eight_substep_baseline_replay_equivalent') is not True:
        raise ValueError('Runtime completion and original trace replay must both pass')
    if len(qualification.get('baseline_replay',[]))!=2 or any(r.get('status')!='passed' for r in qualification['baseline_replay']):
        raise ValueError('Both original baseline replay assessments required')
    return dict(scope='Complete graph2 runtime/replay evidence only; numerical quality is not inherited',
        numerical_profile_qualified=False,full_native_lab_qualified=False,
        physical_parameters=deepcopy(first),runtime=deepcopy(EXPECTED_RUNTIME))


def load_completed_baseline(root, probe, *, expected_qualification_sha256=None, runtime=None):
    """Reopen all actual graph2 evidence without inheriting scientific qualification."""
    root, probe = Path(root).resolve(), Path(probe).resolve()
    probe.relative_to(root)
    for name in ('qualification.json','admission.json','loaded-inputs.json','gpu-lease.json'):
        _inside(probe/name,probe)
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
    profile = validate_runtime_completion(admission, qualification, jobs)
    sources = admission.get('source_sha256', {})
    if set(sources) != REQUIRED_SOURCES or qualification.get('source_sha256') != sources:
        raise ValueError('Numerical admission and qualification source sets differ')
    for name, sha in sources.items():
        path = (root / name).resolve()
        path.relative_to(root)
        if hashlib.sha256(path.read_bytes()).hexdigest() != sha or hashlib.sha256(_inside(probe / 'sources' / name,probe/'sources').read_bytes()).hexdigest() != sha:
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
            raw_source = _inside(directory / name,directory).read_bytes()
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


def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def freeze_completed_baseline(root,probe,owner_record,out,*,runtime=None):
    """Copy exact actual baseline receipts/sources/raw traces before admission."""
    root=Path(root).resolve();probe=_inside(probe,root/'reports');out=_inside(out,root/'reports')
    record_path=_inside(owner_record,root/'reports');receipt_path=out/'baseline-prerequisite.json'
    if receipt_path.exists() or (out/'prerequisite').exists():raise ValueError('Refusing to overwrite baseline prerequisite evidence')
    profile=load_completed_baseline(root,probe,runtime=runtime)
    admission=json.loads((probe/'admission.json').read_bytes());qualification=json.loads((probe/'qualification.json').read_bytes())
    record=json.loads(record_path.read_bytes());jobs=record.get('jobs',[])
    if len(jobs)!=1:raise ValueError('One exact completed numerical supervisor required')
    launch=jobs[0];command=launch.get('command',[])
    if (type(launch.get('pid'))is not int or launch['pid']<=0 or type(launch.get('start_ticks'))is not int or launch['start_ticks']<=0
            or not isinstance(command,list) or command.count('--')!=1):raise ValueError('Positive exact supervisor generation and command required')
    if command[:5]!=[str(root/'vendor/IsaacLab/.venv/bin/python'),'-X','faulthandler','-u',str(root/'scripts/run_owned_command.py')]:
        raise ValueError('Expected owned supervisor executable required')
    child_command=command[command.index('--')+1:]
    if child_command[:5]!=[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',str(root/'scripts/probe_native_solid_numerics_v3.py')]:
        raise ValueError('Actual graph2 probe worker executable required')
    def argument(name):
        if child_command.count(name)!=1:raise ValueError('Unique actual baseline argument required:'+name)
        return child_command[child_command.index(name)+1]
    if Path(argument('--output')).resolve()!=probe:raise ValueError('Numerical owner belongs to a different baseline')
    owner_path=record_path.parent/'command'/'owner.json';owner=json.loads(owner_path.read_bytes())
    expected_return=0 if qualification['status']=='passed' else 1
    if (owner.get('command')!=child_command or owner.get('coordinator_pid')!=launch['pid']
            or owner.get('status')!='exited' or owner.get('returncode')!=expected_return or owner.get('stopped')is not True
            or owner.get('termination_signal') or owner.get('interruption_signal')
            or type(owner.get('owned_pid'))is not int or owner['owned_pid']<=0
            or type(owner.get('owned_start_ticks'))is not int or owner['owned_start_ticks']<=0):
        raise ValueError('Exact baseline owned child did not terminate cleanly with its actual assessment')
    original_input=_inside(argument('--input-batch'),root/'reports')
    if _sha(original_input)!=admission['input_batch_sha256']:
        raise ValueError('Actual owned input differs from baseline admission')
    aliases=dict(profile['raw_artifact_sha256'])
    for path in (probe/'qualification.json',probe/'admission.json',probe/'loaded-inputs.json',record_path,owner_path,original_input):
        aliases[str(path.relative_to(root))]=_sha(path)
    for name,expected in admission['source_sha256'].items():
        aliases[name]=expected;aliases[str((probe/'sources'/name).relative_to(root))]=expected
    artifacts=[]
    for name,expected in sorted(aliases.items()):
        relative=Path(name)
        if relative.is_absolute() or '..'in relative.parts:raise ValueError('Canonical baseline artifact path required')
        source=_inside(root/relative,root);target=out/'prerequisite'/'tree'/relative
        if _sha(source)!=expected:raise ValueError('Actual baseline artifact changed before retention')
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes())
        artifacts.append(dict(original_path=name,copied_path=str(target.relative_to(out)),sha256=expected))
    receipt=dict(schema_version='native-contact-baseline-prerequisite-1',baseline=str(probe.relative_to(root)),
        baseline_assessment_status=qualification['status'],runtime_completion_verified=True,
        numerical_profile_qualified=False,full_native_lab_qualified=False,
        qualification_sha256=profile['qualification_sha256'],admission_sha256=profile['admission_sha256'],
        input_batch_sha256=profile['input_batch_sha256'],owner_record=str(record_path.relative_to(root)),
        owner_record_sha256=_sha(record_path),owned_pid=owner['owned_pid'],owned_start_ticks=owner['owned_start_ticks'],
        supervisor_pid=launch['pid'],supervisor_start_ticks=launch['start_ticks'],artifacts=artifacts,
        scope='Runtime/replay and retained raw evidence only; rejected numerical quality is not inherited')
    receipt_path.write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


def verify_frozen_baseline(root,out,expected_receipt_sha256):
    root=Path(root).resolve();out=_inside(out,root/'reports');path=out/'baseline-prerequisite.json'
    if _sha(path)!=expected_receipt_sha256:raise ValueError('Typed baseline receipt changed')
    receipt=json.loads(path.read_bytes())
    if (receipt.get('schema_version')!='native-contact-baseline-prerequisite-1' or receipt.get('runtime_completion_verified')is not True
            or receipt.get('numerical_profile_qualified')is not False or receipt.get('full_native_lab_qualified')is not False
            or not receipt.get('artifacts')):raise ValueError('Typed runtime-only prerequisite is absent')
    seen=set()
    for item in receipt['artifacts']:
        name=item['original_path'];relative=Path(name)
        if name in seen or relative.is_absolute() or '..'in relative.parts:raise ValueError('Canonical unique artifact paths required')
        seen.add(name);expected_copy=Path('prerequisite')/'tree'/relative
        if item['copied_path']!=str(expected_copy):raise ValueError('Actual baseline retained-copy identity changed')
        original=_inside(root/relative,root);copied=_inside(out/expected_copy,out/'prerequisite'/'tree')
        if _sha(original)!=item['sha256'] or _sha(copied)!=item['sha256']:raise ValueError('Original or retained baseline evidence changed')
    return receipt


def require_qualified_jobs(jobs, profile):
    if not isinstance(jobs, list) or not 1 <= len(jobs) <= 2:
        raise ValueError('Only one or two freshly loaded native solid jobs are qualified')
    expected = profile['physical_parameters']
    for job in jobs:
        if set(job) != {'specimen_id', *PARAMETERS} or {key: job[key] for key in PARAMETERS} != expected:
            raise ValueError('A fresh loaded specimen is outside the qualified physical profile')
