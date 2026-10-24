"""V3 operational audit of a construction correction; immutable V1 physics.

The failed V2 actual capture remains failed. A separate zero-step construction
readback must establish the intended mass allocation before the new matrix.
No Newton/Warp, producer qualification function, model service or signals.
"""
import numpy as np

from .contact_short_cycle_audit_v1 import material_state, model_identity, require


def validate_corrected_construction(model, prior_model):
    """Accept only the declared element-lumped mass change to actual143 geometry."""
    identity = model_identity(model)
    changed = []
    for name, old in prior_model.items():
        require(name in model, 'A retained actual143 construction field is missing: '+name)
        require(np.asarray(model[name]).dtype == np.asarray(old).dtype,
            'A retained actual143 construction field changed dtype: '+name)
        if not np.array_equal(model[name], old):
            changed.append(name)
    require(set(changed) == {'particle_mass', 'particle_inv_mass'},
        'Construction correction may change only actual particle mass and inverse mass')
    initial = material_state(identity['inverse'], identity['tetrahedra'], identity['materials'],
        model['initial_particle_q_m'], model['initial_particle_q_m'], 1./(60*64))
    require(abs(initial['elastic_J']) < 1e-10, 'Actual initial elastic reference not established')
    gaps = []
    potential = 0.
    for body in (0, 1):
        sign = np.float32(1. if body == 0 else -1.)
        surface = float(np.asarray(model['initial_body_q'])[body, 2]
            + sign*np.asarray(model['shape_scale'])[body, 2])
        distance = (identity['rest'][:, 2]-surface)*float(sign)
        gap = distance-np.asarray(model['particle_radius'], dtype=float)
        gaps.append(gap)
        potential += float(np.sum(.5e6*np.maximum(-gap, 0.)**2))
    require(potential < 1e-10
        and np.allclose(model['initial_planar_gaps_m'], np.stack(gaps, axis=1), rtol=0, atol=2e-12)
        and abs(float(np.asarray(model['initial_penalty_reference_J']))-potential) < 1e-16,
        'Actual initial contact-reference arrays differ from the zero preload reconstruction')
    mass, rest = identity['mass'], identity['rest']
    center = np.sum(mass[:, None] * rest, axis=0) / mass.sum()
    relative = rest - center
    inertia = np.eye(3) * np.sum(mass * np.sum(relative * relative, axis=1))
    inertia -= np.einsum('n,ni,nj->ij', mass, relative, relative)
    return dict(actual_mass_kg=float(mass.sum()),
        relative_mass_error=float(mass.sum()/.008-1.),
        lumped_center_of_mass_m=center.tolist(), lumped_inertia_kg_m2=inertia.tolist(),
        initial_elastic_J=initial['elastic_J'], initial_contact_J=potential,
        changed_actual_model_fields=sorted(changed),
        exact_original_geometry_material_shapes_colors_and_initial_state=True,
        scope='Geometry-derived point-lumped mass/COM/inertia; no continuum inertia or dynamics qualification.')


def require_same_construction(model, construction_model):
    """The actual matrix must use the independently reviewed zero-step model."""
    require(set(model) == set(construction_model)
        and all(np.asarray(model[name]).dtype == np.asarray(value).dtype
            and np.array_equal(model[name], value) for name, value in construction_model.items()),
        'Actual matrix construction differs from the prior zero-step readback')
    return True

from datetime import datetime
from pathlib import Path

from .contact_short_cycle_audit_v1 import (
    Archive, DESIGN, DESIGN_SHA256, PROFILES, _walk_frames, analyze_steps,
    audit_iterations, clean_owned_exit, refinement_gates, schedule,
    validate_declaration, verify_generation_frame,
)
from .contact_short_cycle_audit_v2 import (
    BOOTSTRAP, BOOTSTRAP_SHA256, V1_PURE_PATH, V1_PURE_SHA256,
    validate_software_domain, verify_bootstrap_binding, verify_retained141_refusal,
)

V2_OPERATIONAL_PATH='labenv/contact_short_cycle_audit_v2.py'
V2_OPERATIONAL_SHA256='15c460bde574b50a5523f227b1718226d24d585418d04fb593ef776c44d7c4f8'
SOFTWARE='reports/software-qualification-172/qualification.json'
OWNER='reports/development-owned-qualification-145/launch.json'
CONSTRUCTION='reports/native-contact-construction-cpu-001'
CONSTRUCTION_OWNER='reports/development-owned-qualification-144/launch.json'
CONSTRUCTION_REVIEW='reports/native-contact-construction-independent-001/qualification.json'
PRIOR_CAMPAIGN='reports/native-contact-short-cycle-cpu-002'
PRIOR_MODEL=PRIOR_CAMPAIGN+'/substeps-64-iterations-96/actual-model.npz'
PRIOR_MODEL_SHA256='ca20f7c1d80008b3b2e1c17244e65af0fabb1965bac7c120538213589115c907'
RETAINED143={
    'reports/native-contact-short-cycle-cpu-v2-independent-assessment-001/qualification.json':'5b59bca512b1ccba89f46dca12804b546512d456cf34b923e16ed1a5641a37c5',
    'reports/native-contact-short-cycle-cpu-v2-independent-terminal-review-001/review.json':'c4cdab86a2e8e9975ccfe8e90c610348d4f4cdff9ce6b1242178367d6c6fa7b9',
    'reports/native-contact-short-cycle-cpu-v2-independent-terminal-review-001/postterminal-host.json':'bbc861a266a1a9a22d03db228f861770693ac365bc8ccaaceade9acccc2752d9',
    'reports/native-contact-short-cycle-cpu-v2-independent-terminal-review-001/postterminal-review.json':'1d7b15ed88af00452d31c1f33033ec5f74ac6dd1d45b154956ade16362c0afdc',
    PRIOR_CAMPAIGN+'/qualification.json':'86c92f2fa244071f63453a8903cf4de9b62ef70d7e3be6b351a244ed59bf33fc',
    PRIOR_CAMPAIGN+'/substeps-64-iterations-96/qualification.json':'ec2e3dbfd8ad2f63ef62da14055f16c00cbd5c97e639945dd77e68a6e9ada74b',
    PRIOR_MODEL:PRIOR_MODEL_SHA256,
}


def verify_retained143_refusal(archive, admission):
    for name, digest in RETAINED143.items():
        require(admission['input_sha256'].get(name) == digest,
            'The exact failed143 mass/host evidence must remain a frozen V3 input')
        archive.pin(name, digest)
    formal = archive.json('reports/native-contact-short-cycle-cpu-v2-independent-assessment-001/qualification.json')
    review = archive.json('reports/native-contact-short-cycle-cpu-v2-independent-terminal-review-001/review.json')
    require(formal['schema_version'] == 'native-contact-short-cycle-independent-audit-2'
        and formal['status'] == review['status'] == 'not_qualified'
        and formal['bounded_cpu_short_cycle_numerical_qualified'] is False
        and formal['force_acquisition_qualified'] is False
        and formal['error'] == "ValueError('Actual mass/inverse mass is not the declared8g')"
        and formal['sdk_steps_performed_by_assessor'] == 0
        and review['ownership']['all_live_frames_bound'] is False
        and 'substeps-64-iterations-192' in review['ownership']['error'],
        'Actual143 must retain both the strict mass refusal and missing positive live-host proof')
    return True


def _verify_host_roles(archive, host_observations, expected):
    manifest = archive.json(host_observations)
    require(type(manifest.get('preterminal_paths')) is list and bool(manifest['preterminal_paths'])
        and type(manifest.get('postterminal_path')) is str, 'Explicit existing host-proof paths required')
    frames = []
    for path in manifest['preterminal_paths']:
        frames.extend(_walk_frames(archive.json(path)))
    for role in expected:
        candidates = [(frame, time) for frame, time in frames
            if frame['pid'] == role['pid'] and frame['start_ticks'] == role['ticks']]
        errors = []
        require(bool(candidates), 'No genuine live-host observation for '+role['role'])
        for frame, time in candidates:
            try:
                verify_generation_frame(frame, role['pid'], role['ticks'], role['command'],
                    role['parent'], archive.root, role['life'], time,
                    native_environment=role['native'], runtime_sha=role.get('runtime_sha'))
                break
            except (ValueError, KeyError, TypeError) as exc:
                errors.append(str(exc))
        else:
            raise ValueError('No exact complete live-host frame for '+role['role']+': '+repr(errors))
    terminal = archive.json(manifest['postterminal_path'])
    require(type(terminal.get('reviewer_host_pid')) is int and terminal['reviewer_host_pid'] > 1
        and datetime.fromisoformat(terminal['observed_utc']) >= max(
            datetime.fromisoformat(role['life']['finished_utc']) for role in expected),
        'Genuine terminal host observation must follow all original owner lifetimes')
    for role in expected:
        rows = [row for row in terminal['processes'] if row['pid'] == role['pid']
            and row['recorded_start_ticks'] == role['ticks']]
        require(len(rows) == 1 and rows[0].get('same_generation_running') is False,
            'All original generations must be inactive')
        row = rows[0]
        require(row.get('proc_exists') is False or (type(row.get('stat')) is str
            and (int(row['stat'].rsplit(')', 1)[1].split()[19]) != role['ticks']
                or row['stat'].rsplit(')', 1)[1].split()[0] in ('Z', 'X', 'x'))),
            'A present terminal PID needs raw state/generation evidence')
    return dict(exact_clean_generations=len(expected), all_live_frames_bound=True,
        all_original_generations_inactive=True)


def audit_construction_ownership(archive, campaign, owner_record, host_observations, case, gate):
    require(owner_record == archive.root/CONSTRUCTION_OWNER and campaign == archive.root/CONSTRUCTION,
        'The separate exact zero-step owner144 and construction output are required')
    launch = archive.json(owner_record)
    life = archive.json(owner_record.parent/'command/owner.json')
    require(len(launch.get('jobs', [])) == 1 and clean_owned_exit(life),
        'Construction owner must complete normally without interruption or forced cleanup')
    job = launch['jobs'][0]
    require(datetime.fromisoformat(gate['supervision']['finished_utc']) <= datetime.fromisoformat(launch['created_utc']),
        'Construction cannot precede fresh complete software172')
    root = archive.root
    interpreter = str(root/'.cache/python-stability-001/install/bin/python3.12')
    command = [interpreter, '-X', 'faulthandler', '-u',
        str(root/'scripts/probe_native_contact_construction_cpu_v3.py'), '--output', str(campaign)]
    expected_outer = [interpreter, '-X', 'faulthandler', '-u', str(root/'scripts/run_owned_command.py'),
        '--output', str(owner_record.parent/'command'), '--cwd', str(root), '--', *command]
    allowed_outer = [expected_outer, [interpreter, '-S', '-u', *expected_outer[4:]]]
    require(life['command'] == command and life['coordinator_pid'] == job['pid']
        and job['command'] in allowed_outer and launch['output'] == str(campaign),
        'Exact predeclared zero-step construction command/parent/output required')
    expected = [dict(role='construction-outer', pid=job['pid'], ticks=job['start_ticks'],
        command=job['command'], parent=None, life=dict(life, started_utc=launch['created_utc']), native=False),
        dict(role='construction-readback', pid=life['owned_pid'], ticks=life['owned_start_ticks'], command=command,
            parent=job['pid'], life=life, native=True,
            runtime_sha=case['runtime']['runtime_file_sha256'][interpreter])]
    return _verify_host_roles(archive, host_observations, expected)


def _read_construction(archive, campaign):
    case = archive.json(campaign/'qualification.json')
    require(case['schema_version'] == 'native-contact-short-cycle-construction-case-3'
        and case['status'] == 'completed_construction_readback_unqualified'
        and type(case['actual_SDK_steps']) is int and case['actual_SDK_steps'] == 0
        and type(case['model_constructions']) is int and case['model_constructions'] == 1,
        'A separate single model construction with exactly zero SDK steps is required')
    require(case['actual_solver_step_calls'] == case['solver_step_invocations_issued'] == 0
        and case['model_constructions_issued'] == 1 and case['post_construction_mass_rewrite'] is False
        and case['source_and_input_bytes_unchanged'] is True
        and all(case[key] is False for key in ('force_acquisition_qualified', 'numerical_profile_qualified',
            'GPU_qualification', 'full_native_lab_qualified')),
        'Complete unchanged one-construction/zero-step capture without post-construction mass rewriting required')
    require(case['actual_Warp_device'] == 'cpu' and case['visible_CUDA_devices'] == []
        and case['gpu_used'] is False, 'Construction must be actual CPU with no visible CUDA device')
    archive.copies(case['input_sha256'], campaign/'frozen')
    archive.copies(case['source_sha256'], campaign/'sources')
    verify_retained143_refusal(archive, case)
    require(case['software_gate'] == SOFTWARE and SOFTWARE in case['input_sha256'],
        'Construction must explicitly bind complete software172')
    gate = archive.json(SOFTWARE, case['software_gate_sha256'])
    require(case['input_sha256'][SOFTWARE] == case['software_gate_sha256'],
        'Construction software172 input receipt differs')
    ordinary = {name: digest for name, digest in case['source_sha256'].items()
        if Path(name).parts[0] in ('labenv', 'scripts', 'integrations')}
    validate_software_domain(gate, ordinary)
    required = {V1_PURE_PATH, V2_OPERATIONAL_PATH, 'labenv/contact_short_cycle_audit_v3.py',
        'scripts/assess_native_contact_short_cycle_cpu_v3.py', 'labenv/contact_short_cycle_construction_v3.py',
        'scripts/probe_native_contact_construction_cpu_v3.py', BOOTSTRAP}
    require(required.issubset(case['source_sha256']), 'Construction/auditor/transitive source inventory incomplete')
    verify_bootstrap_binding(archive, case, campaign)
    verify_retained141_refusal(archive, case)
    interpreter = str(archive.root/'.cache/python-stability-001/install/bin/python3.12')
    runtime = case['runtime']
    native = archive.root/'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages'
    require(runtime['executable'] == interpreter and runtime['CUDA_VISIBLE_DEVICES'] == ''
        and runtime['PYTHONNOUSERSITE'] == '1'
        and runtime['PYTHONPATH'] == str(archive.root/'integrations/contact_cpu_bootstrap_v1')
        and runtime['versions'] == {'newton': '1.5.2', 'warp-lang': '1.16.0', 'numpy': '2.3.1'}
        and runtime['runtime_file_sha256'][interpreter] == '87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82'
        and set(runtime['package_paths']) == {'numpy', 'warp', 'newton'}
        and all(Path(path).resolve().is_relative_to(native) for path in runtime['package_paths'].values()),
        'Exact native CPU construction runtime required')
    for path, digest in runtime['runtime_file_sha256'].items():
        archive.pin(path, digest)
    require(case['actual_model_counts'] == dict(particle_count=216, tet_count=625, body_count=2,
        spring_count=0, tri_count=300, edge_count=450, shape_count=2), 'Actual construction topology/extra-force counts changed')
    require(case['actual_model_artifact']['path'] == 'actual-model.npz', 'Exact zero-step model raw path required')
    model = archive.npz(campaign/'actual-model.npz', case['actual_model_artifact']['sha256'])
    prior = archive.npz(PRIOR_MODEL, PRIOR_MODEL_SHA256)
    corrected = validate_corrected_construction(model, prior)
    return case, model, gate, corrected


def assess_construction(campaign, owner_record, host_observations, *, root):
    archive = Archive(root)
    campaign, owner_record, host_observations = [Path(path).resolve()
        for path in (campaign, owner_record, host_observations)]
    error = None
    corrected = {}
    ownership = {}
    try:
        archive.pin(V1_PURE_PATH, V1_PURE_SHA256)
        archive.pin(V2_OPERATIONAL_PATH, V2_OPERATIONAL_SHA256)
        case, model, gate, corrected = _read_construction(archive, campaign)
        ownership = audit_construction_ownership(archive, campaign, owner_record, host_observations, case, gate)
        for name, digest in list(archive.inputs.items()):
            archive.pin(name, digest)
    except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError) as exc:
        error = repr(exc)
    complete = error is None and bool(ownership) and ownership['all_live_frames_bound']
    return dict(schema_version='native-contact-short-cycle-construction-independent-audit-3',
        status='passed_construction_readback' if complete else 'not_qualified',
        construction_readback_qualified=complete, construction=corrected, ownership=ownership,
        error=error, input_sha256=archive.inputs, actual_SDK_steps=0,
        force_acquisition_qualified=False, bounded_cpu_short_cycle_numerical_qualified=False,
        full_native_lab_qualified=False, empirical_material_qualified=False,
        model_calls=False, process_signals_sent=False,
        scope='Independent zero-step actual constructor mass/geometry/material/runtime/ownership readback; no dynamic, force or physical qualification.')


def verify_construction_binding(archive, admission, campaign, gate):
    receipt = admission['construction_readback_binding']
    require(set(receipt) == {'qualification_path', 'qualification_sha256', 'model_path', 'model_sha256',
        'independent_review_path', 'independent_review_sha256', 'owner_record_path', 'host_observations_path'}
        and receipt['qualification_path'] == CONSTRUCTION+'/qualification.json'
        and receipt['model_path'] == CONSTRUCTION+'/actual-model.npz'
        and receipt['independent_review_path'] == CONSTRUCTION_REVIEW
        and receipt['owner_record_path'] == CONSTRUCTION_OWNER
        and receipt['host_observations_path'] == str(Path(CONSTRUCTION_OWNER).parent/'host-observations.json'),
        'Exact separate owner144 construction/readback receipt required')
    for field, digest_field in (('qualification_path', 'qualification_sha256'), ('model_path', 'model_sha256'),
        ('independent_review_path', 'independent_review_sha256')):
        require(admission['input_sha256'].get(receipt[field]) == receipt[digest_field],
            'The complete actual construction proof must be a pre-execution frozen matrix input')
        archive.pin(receipt[field], receipt[digest_field])
    review = archive.json(receipt['independent_review_path'], receipt['independent_review_sha256'])
    require(review['schema_version'] == 'native-contact-short-cycle-construction-independent-audit-3'
        and review['status'] == 'passed_construction_readback' and review['construction_readback_qualified'] is True
        and review['actual_SDK_steps'] == 0 and review['error'] is None
        and review['force_acquisition_qualified'] is False
        and review['bounded_cpu_short_cycle_numerical_qualified'] is False,
        'Independent successful zero-step construction audit required before actual145')
    review_sources = {V1_PURE_PATH, V2_OPERATIONAL_PATH, 'labenv/contact_short_cycle_audit_v3.py',
        'scripts/assess_native_contact_short_cycle_cpu_v3.py'}
    require(set(review['review_source_sha256']) == review_sources
        and all(admission['source_sha256'].get(path) == digest == gate['source_sha256'].get(path)
            for path, digest in review['review_source_sha256'].items()),
        'The actual independent constructor reviewer must match the predeclared software172 source bytes')
    for path, digest in review['input_sha256'].items():
        archive.pin(path, digest)
        require(admission['input_sha256'].get(path) == digest,
            'A zero-step independently reviewed construction input was not frozen before the matrix')
    construction = archive.root/CONSTRUCTION
    case, model, construction_gate, corrected = _read_construction(archive, construction)
    require(case['software_gate_sha256'] == admission['input_sha256'][SOFTWARE]
        and case['actual_model_artifact']['sha256'] == receipt['model_sha256']
        and construction_gate == gate, 'Construction and matrix must bind the same exact complete source gate')
    audit_construction_ownership(archive, construction, archive.root/CONSTRUCTION_OWNER,
        archive.root/receipt['host_observations_path'], case, gate)
    launch = archive.json(OWNER)
    constructor_life = archive.json(Path(CONSTRUCTION_OWNER).parent/'command/owner.json')
    require(datetime.fromisoformat(constructor_life['finished_utc'])
        <= datetime.fromisoformat(review['assessed_utc']) <= datetime.fromisoformat(launch['created_utc']),
        'Independent construction readback must complete before the matrix starts')
    return model, dict(**receipt, independent_constructor_replayed=True, actual_mass_kg=corrected['actual_mass_kg'])


def audit_ownership_v3(archive,campaign,owner_record,host_observations,case_metadata):
    root=archive.root
    launch=archive.json(owner_record)
    life=archive.json(owner_record.parent/'command/owner.json')
    require(len(launch.get('jobs',[]))==1 and clean_owned_exit(life),'Clean exact outer ownership required')
    job=launch['jobs'][0]
    outer_admission=archive.json(owner_record.parent/'admission.json')
    require(outer_admission['software_gate']=='reports/software-qualification-172/qualification.json',
        'Fresh complete software172 admission required before actual execution')
    gate=archive.json(outer_admission['software_gate'],outer_admission['software_gate_sha256'])
    require(gate['status']=='passed' and gate['sources_unchanged_during_run'] is True
        and all(gate[name]==0 for name in ('failures','errors','skipped'))
        and datetime.fromisoformat(gate['supervision']['finished_utc'])<=datetime.fromisoformat(launch['created_utc']),
        'Actual145 cannot precede or bypass the fresh full source gate')
    for path,digest in gate['source_sha256'].items():archive.pin(path,digest)
    interpreter=str(root/'.cache/python-stability-001/install/bin/python3.12')
    producer=str(root/'scripts/probe_native_contact_short_cycle_cpu_v3.py')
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
    error=None;ownership={};refinement={};bootstrap={};construction_binding={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    try:
        require(campaign.is_relative_to(archive.root/'reports') and owner_record.is_relative_to(archive.root/'reports')
            and owner_record.name=='launch.json' and host_observations.is_relative_to(archive.root/'reports'), 'Exact reports-owned campaign/owner/proofs required')
        require(owner_record==archive.root/OWNER,'V3 requires the new exact145 owner; failed141/143 cannot be substituted')
        archive.pin(V1_PURE_PATH,V1_PURE_SHA256)
        archive.pin(V2_OPERATIONAL_PATH,V2_OPERATIONAL_SHA256)
        archive.pin(DESIGN,DESIGN_SHA256)
        approval=archive.json('reports/native-contact-short-cycle-design-001/root-approval.json')
        require(approval['design_sha256']==DESIGN_SHA256,'Actual predeclared root approval differs')
        admission=archive.json(campaign/'admission.json')
        require(admission['schema_version']=='native-contact-short-cycle-cpu-admission-3','Exact short-cycle admission required')
        validate_declaration(admission['declaration'])
        archive.copies(admission['input_sha256'],campaign/'frozen')
        archive.copies(admission['source_sha256'],campaign/'sources')
        gate=archive.json(SOFTWARE,admission['input_sha256'].get(SOFTWARE))
        require(SOFTWARE in admission['input_sha256'],'Software172 must be a frozen original input')
        validate_software_domain(gate,admission['source_sha256'])
        bootstrap=verify_bootstrap_binding(archive,admission,campaign)
        check('original141_zero_step_refusal_preserved',verify_retained141_refusal(archive,admission))
        check('original143_mass_and_missing_live_host_refusals_preserved',verify_retained143_refusal(archive,admission))
        construction_model,construction_binding=verify_construction_binding(archive,admission,campaign,gate)
        check('independent_zero_step_actual_construction_bound_before145',True)
        check('software172_ordinary_domain_and_separate_exact_native_bootstrap_bound',True)
        required={'labenv/contact_short_cycle_audit_v1.py','labenv/contact_short_cycle_audit_v2.py','labenv/contact_short_cycle_audit_v3.py',
            'scripts/assess_native_contact_short_cycle_cpu_v3.py',
            'labenv/contact_short_cycle_contract_v1.py','labenv/contact_short_cycle_construction_v3.py','scripts/probe_native_contact_short_cycle_cpu_v3.py',
            'labenv/contact_relaxation_cpu_kernels_v1.py','integrations/contact_cpu_bootstrap_v1/sitecustomize.py'}
        require(required.issubset(admission['source_sha256']),'Independent audit/method/bootstrap were not admitted before execution')
        aggregate=archive.json(campaign/'qualification.json')
        require(aggregate['schema_version']=='native-contact-short-cycle-cpu-probe-3','Exact new V3 capture manifest required')
        validate_declaration(aggregate['declaration'])
        check('producer_never_self_qualifies',all(aggregate[k] is False for k in
            ('force_acquisition_qualified','numerical_profile_qualified','full_native_lab_qualified','causal_explanation_qualified','GPU_qualification')))
        check('exact2160_issued_returned_and311040_original_iterations',aggregate['actual_solver_step_calls']==aggregate['solver_step_invocations_issued']==2160
            and aggregate['original_particle_iteration_calls']==311040)
        for s,i in PROFILES:
            label=f'substeps-{s}-iterations-{i}';folder=campaign/label
            case=archive.json(folder/'qualification.json',aggregate['case_qualification_sha256'][label])
            metadata[(s,i)]=case;cfg=schedule(s,i)
            require(case['schema_version']=='native-contact-short-cycle-cpu-case-3'
                and case['profile']==admission['declaration']['profiles'][PROFILES.index((s,i))], 'Exact declared case/profile required')
            require(case['actual_solver_step_calls']==case['solver_step_invocations_issued']==cfg['steps']
                and case['original_particle_iteration_calls']==case['numerical_underrelaxation_stage_calls']==cfg['steps']*i
                and case['pending_solver_step_index'] is None,'Incomplete call/iteration/stage accounting')
            require(case['actual_Warp_device']=='cpu' and case['visible_CUDA_devices']==[]
                and case['gpu_used'] is False,'Actual CPU device/CUDA visibility changed')
            require(case['input_sha256']==admission['input_sha256'],'Case inputs differ from predeclared matrix')
            archive.copies(case['source_sha256'],folder/'sources')
            require(all(case['source_sha256'].get(name)==value for name,value in admission['source_sha256'].items()),'Case source differs from original admission')
            ordinary={name:value for name,value in case['source_sha256'].items()
                if Path(name).parts[0] in ('labenv','scripts','integrations')}
            validate_software_domain(gate,ordinary)
            require(case.get('native_bootstrap_source_binding')==admission['native_bootstrap_source_binding'],
                'V3 worker must retain the exact separate bootstrap-domain receipt')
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
            require_same_construction(model,construction_model)
            rows=archive.journal(folder/'steps.jsonl',case['step_journal_artifact']['sha256'])
            raw_steps=(archive.npz(folder/row['path'],row['sha256']) for row in rows)
            computed=analyze_steps(model,raw_steps,rows,s,i)
            computed['iteration_evidence']=audit_iterations(archive,folder,case,model,s,i,computed['last_iteration_state_sha256'])
            cases[(s,i)]=computed
            check(label+'_independent_raw_method_sensor_and_numerical_gates',computed['metrics']['accepted'])
        refinement=refinement_gates({key:value['metrics'] for key,value in cases.items()})
        check('all_four_single_parameter_refinement_pairs_below2percent',refinement['passed'])
        ownership=audit_ownership_v3(archive,campaign,owner_record,host_observations,metadata)
        check('exact_current_frozen_source_raw_runtime_and_owned_host_closure',ownership['all_live_frames_bound'] and ownership['all_original_generations_inactive'])
        # Re-read every admitted input after computation. Current and frozen
        # source/raw digests must remain the same throughout this assessment.
        for name,digest in list(archive.inputs.items()):archive.pin(name,digest)
        check('all_assessment_inputs_unchanged_during_review',True)
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError) as exc:
        error=repr(exc)
    complete=error is None and len(cases)==4 and bool(checks) and all(row['passed'] for row in checks)
    return dict(schema_version='native-contact-short-cycle-independent-audit-3',status='qualified_bounded_cpu_short_cycle' if complete else 'not_qualified',
        bounded_cpu_short_cycle_numerical_qualified=complete,force_acquisition_qualified=complete,
        full_native_lab_qualified=False,GPU_qualification=False,empirical_material_qualified=False,
        original107_protocol_qualified=False,causal_whole_protocol_improvement_qualified=False,closed_energy_law_qualified=False,
        cases={f'substeps-{s}-iterations-{i}':value for (s,i),value in cases.items()},
        refinement=refinement,ownership=ownership,native_bootstrap_source_binding=bootstrap,construction_readback_binding=construction_binding,
        software_gate_exercised_native_bootstrap=False,
        immutable_v1_pure_physics_source_sha256=V1_PURE_SHA256,
        checks=checks,check_count=len(checks),error=error,input_sha256=archive.inputs,
        sdk_steps_performed_by_assessor=0,model_calls=False,process_signals_sent=False,
        scope='Independent exact retained-array/source/runtime/ownership assessment of one fixed accelerated synthetic CPU cycle; no empirical/rate/GPU/original107/full-room qualification')

