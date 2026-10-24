"""V2 operational binding with explicit immutable V1 physics composition.

Software169 covers ordinary application/auditor sources. The one native-package
bootstrap has a separate exact135/current/frozen binding;169 did not exercise it.
The failed zero-step141 attempt remains failed. No Newton/Warp, monkeypatch,
producer accounting or source/receipt rewriting occurs here.
"""
from datetime import datetime
import hashlib
from pathlib import Path

from .contact_short_cycle_audit_v1 import (
    Archive, DESIGN, DESIGN_SHA256, PROFILES, _walk_frames, analyze_steps,
    audit_iterations, clean_owned_exit, refinement_gates, require, schedule,
    validate_declaration, verify_generation_frame,
)

V1_PURE_PATH='labenv/contact_short_cycle_audit_v1.py'
V1_PURE_SHA256='8e78ccd2bff8345876c8565865d9e55552b1935d428ad977e008f8574b381915'
BOOTSTRAP='integrations/contact_cpu_bootstrap_v1/sitecustomize.py'
BOOTSTRAP_SHA256='b6959dd9d3629ece5b383ec197eb5e0b97338b6bdf2ea0134d62822c5bfb901c'
PRIOR_REVIEW='reports/native-contact-conditioning-cpu-independent-review-001/review.json'
PRIOR_REVIEW_SHA256='978ebb80463814f1a5a741814529fd313dd9748ec9a1d92a7d25ef9e882533c1'
PRIOR_CASE='reports/native-contact-conditioning-cpu-001/alpha-0p25/qualification.json'
PRIOR_CASE_SHA256='c6faebe368acb8bcc87604de0150e2cda6eb022ddaa7a6a8861ec46ed4a161e7'
PRIOR_COPY='reports/native-contact-conditioning-cpu-001/alpha-0p25/sources/'+BOOTSTRAP
PRIOR_CHECK='alpha-0p25_exact_current_copied_sources_and_runtime_bytes'
REFUSAL='reports/development-owned-qualification-141/refusal-closure.json'
REFUSAL_SHA256='1f617e5069a96890fb5ba03706c4ad852136589a526b21d52e38902984e954f1'
SOFTWARE='reports/software-qualification-169/qualification.json'
OWNER='reports/development-owned-qualification-143/launch.json'


def validate_software_domain(gate,sources):
    """Only the exact one bootstrap may be outside the global source inventory."""
    require(gate['status']=='passed' and gate['sources_unchanged_during_run'] is True
        and all(gate[name]==0 for name in ('failures','errors','skipped')),
        'A complete clean software169 result is required')
    require(type(sources) is dict and bool(sources),'Exact ordinary executed source inventory required')
    outside={name for name,value in sources.items() if gate['source_sha256'].get(name)!=value}
    require(outside=={BOOTSTRAP} and sources[BOOTSTRAP]==BOOTSTRAP_SHA256
        and BOOTSTRAP not in gate['source_sha256'],
        'The sole global-domain exception is the exact separately bound native bootstrap')
    return True


def verify_bootstrap_binding(archive,admission,campaign):
    receipt=admission['native_bootstrap_source_binding']
    expected={PRIOR_REVIEW:PRIOR_REVIEW_SHA256,PRIOR_CASE:PRIOR_CASE_SHA256,
        BOOTSTRAP:BOOTSTRAP_SHA256,PRIOR_COPY:BOOTSTRAP_SHA256}
    require(receipt['schema_version']=='native-contact-short-cycle-bootstrap-binding-1'
        and receipt['path']==receipt['bootstrap_path']==BOOTSTRAP
        and receipt['sha256']==receipt['bootstrap_sha256']==BOOTSTRAP_SHA256
        and receipt['prior_review_path']==PRIOR_REVIEW and receipt['prior_review_sha256']==PRIOR_REVIEW_SHA256
        and receipt['prior_case_path']==PRIOR_CASE and receipt['prior_case_sha256']==PRIOR_CASE_SHA256
        and receipt['prior_source_copy_path']==PRIOR_COPY and receipt['prior_source_check']==PRIOR_CHECK
        and receipt['bound_sha256']==expected
        and receipt['domain']=='independently_observed_actual_native_CPU_135'
        and receipt['software_gate_exercised_native_bootstrap'] is False,
        'Exact explicit135 bootstrap domain binding required')
    require(all(admission['input_sha256'].get(name)==digest for name,digest in expected.items()),
        'All four135/current bootstrap bindings must be frozen before execution')
    review=archive.json(PRIOR_REVIEW,PRIOR_REVIEW_SHA256)
    prior=archive.json(PRIOR_CASE,PRIOR_CASE_SHA256)
    require(review['schema_version']=='native-contact-conditioning-cpu-independent-retained-review-1'
        and review['status']=='passed_retained_diagnostic_evidence' and review['check_count']==378
        and len(review['checks'])==378 and all(row['passed'] is True for row in review['checks'])
        and any(row['name']==PRIOR_CHECK and row['passed'] is True for row in review['checks'])
        and review['input_sha256'].get(PRIOR_CASE)==PRIOR_CASE_SHA256
        and review['sdk_solver_steps_performed_by_review']==0
        and prior['source_sha256'].get(BOOTSTRAP)==BOOTSTRAP_SHA256
        and prior['runtime']['bootstrap_path']==str(archive.root/BOOTSTRAP),
        'The prior independent135 review does not bind the actual native bootstrap')
    for name,digest in expected.items():
        archive.pin(name,digest)
        archive.pin(campaign/'frozen'/name,digest)
    archive.pin(campaign/'sources'/BOOTSTRAP,BOOTSTRAP_SHA256)
    return dict(bootstrap_path=BOOTSTRAP,bootstrap_sha256=BOOTSTRAP_SHA256,
        prior_independent_review_sha256=PRIOR_REVIEW_SHA256,prior_case_sha256=PRIOR_CASE_SHA256,
        exact_current_and_frozen_verified=True,software_gate_exercised_native_bootstrap=False)


def verify_retained141_refusal(archive,admission):
    digest=admission['input_sha256'].get(REFUSAL)
    require(digest==REFUSAL_SHA256,'Exact original zero-step141 failure must be a frozen input')
    refusal=archive.json(REFUSAL,digest)
    require(refusal['status']=='preserved_pre_admission_source_guard_failure'
        and refusal['actual_SDK_calls']==refusal['native_workers_created']==refusal['planned_conditions_started']==0
        and refusal['output_admission_exists'] is False and refusal['restarted'] is False
        and refusal['owned_exit']['status']=='exited' and type(refusal['owned_exit']['returncode']) is int
        and refusal['owned_exit']['returncode']==1 and refusal['owned_exit']['stopped'] is True
        and not any(refusal['owned_exit'].get(k) for k in ('termination_signal','forced_kill','interruption_signal')),
        'The failed141 attempt may not be relabelled, erased or restarted')
    for name,value in refusal['input_sha256'].items():
        archive.pin(name,value)
        require(admission['input_sha256'].get(name)==value,'Original141 refusal inputs must remain frozen')
    return True


def audit_ownership_v2(archive,campaign,owner_record,host_observations,case_metadata):
    root=archive.root
    launch=archive.json(owner_record)
    life=archive.json(owner_record.parent/'command/owner.json')
    require(len(launch.get('jobs',[]))==1 and clean_owned_exit(life),'Clean exact outer ownership required')
    job=launch['jobs'][0]
    outer_admission=archive.json(owner_record.parent/'admission.json')
    require(outer_admission['software_gate']=='reports/software-qualification-169/qualification.json',
        'Fresh complete software169 admission required before actual execution')
    gate=archive.json(outer_admission['software_gate'],outer_admission['software_gate_sha256'])
    require(gate['status']=='passed' and gate['sources_unchanged_during_run'] is True
        and all(gate[name]==0 for name in ('failures','errors','skipped'))
        and datetime.fromisoformat(gate['supervision']['finished_utc'])<=datetime.fromisoformat(launch['created_utc']),
        'Actual143 cannot precede or bypass the fresh full source gate')
    for path,digest in gate['source_sha256'].items():archive.pin(path,digest)
    interpreter=str(root/'.cache/python-stability-001/install/bin/python3.12')
    producer=str(root/'scripts/probe_native_contact_short_cycle_cpu_v2.py')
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
    error=None;ownership={};refinement={};bootstrap={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    try:
        require(campaign.is_relative_to(archive.root/'reports') and owner_record.is_relative_to(archive.root/'reports')
            and owner_record.name=='launch.json' and host_observations.is_relative_to(archive.root/'reports'), 'Exact reports-owned campaign/owner/proofs required')
        require(owner_record==archive.root/OWNER,'V2 requires the new exact143 owner; failed141 cannot be substituted')
        archive.pin(V1_PURE_PATH,V1_PURE_SHA256)
        archive.pin(DESIGN,DESIGN_SHA256)
        approval=archive.json('reports/native-contact-short-cycle-design-001/root-approval.json')
        require(approval['design_sha256']==DESIGN_SHA256,'Actual predeclared root approval differs')
        admission=archive.json(campaign/'admission.json')
        require(admission['schema_version']=='native-contact-short-cycle-cpu-admission-2','Exact short-cycle admission required')
        validate_declaration(admission['declaration'])
        archive.copies(admission['input_sha256'],campaign/'frozen')
        archive.copies(admission['source_sha256'],campaign/'sources')
        gate=archive.json(SOFTWARE,admission['input_sha256'].get(SOFTWARE))
        require(SOFTWARE in admission['input_sha256'],'Software169 must be a frozen original input')
        validate_software_domain(gate,admission['source_sha256'])
        bootstrap=verify_bootstrap_binding(archive,admission,campaign)
        check('original141_zero_step_refusal_preserved',verify_retained141_refusal(archive,admission))
        check('software169_ordinary_domain_and_separate_exact_native_bootstrap_bound',True)
        required={'labenv/contact_short_cycle_audit_v1.py','labenv/contact_short_cycle_audit_v2.py',
            'scripts/assess_native_contact_short_cycle_cpu_v2.py',
            'labenv/contact_short_cycle_contract_v1.py','scripts/probe_native_contact_short_cycle_cpu_v2.py',
            'labenv/contact_relaxation_cpu_kernels_v1.py','integrations/contact_cpu_bootstrap_v1/sitecustomize.py'}
        require(required.issubset(admission['source_sha256']),'Independent audit/method/bootstrap were not admitted before execution')
        aggregate=archive.json(campaign/'qualification.json')
        require(aggregate['schema_version']=='native-contact-short-cycle-cpu-probe-2','Exact capture manifest required')
        validate_declaration(aggregate['declaration'])
        check('producer_never_self_qualifies',all(aggregate[k] is False for k in
            ('force_acquisition_qualified','numerical_profile_qualified','full_native_lab_qualified','causal_explanation_qualified','GPU_qualification')))
        check('exact2160_issued_returned_and311040_original_iterations',aggregate['actual_solver_step_calls']==aggregate['solver_step_invocations_issued']==2160
            and aggregate['original_particle_iteration_calls']==311040)
        for s,i in PROFILES:
            label=f'substeps-{s}-iterations-{i}';folder=campaign/label
            case=archive.json(folder/'qualification.json',aggregate['case_qualification_sha256'][label])
            metadata[(s,i)]=case;cfg=schedule(s,i)
            require(case['schema_version']=='native-contact-short-cycle-cpu-case-2'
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
                'V2 worker must retain the exact separate bootstrap-domain receipt')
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
        ownership=audit_ownership_v2(archive,campaign,owner_record,host_observations,metadata)
        check('exact_current_frozen_source_raw_runtime_and_owned_host_closure',ownership['all_live_frames_bound'] and ownership['all_original_generations_inactive'])
        # Re-read every admitted input after computation. Current and frozen
        # source/raw digests must remain the same throughout this assessment.
        for name,digest in list(archive.inputs.items()):archive.pin(name,digest)
        check('all_assessment_inputs_unchanged_during_review',True)
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError) as exc:
        error=repr(exc)
    complete=error is None and len(cases)==4 and bool(checks) and all(row['passed'] for row in checks)
    return dict(schema_version='native-contact-short-cycle-independent-audit-2',status='qualified_bounded_cpu_short_cycle' if complete else 'not_qualified',
        bounded_cpu_short_cycle_numerical_qualified=complete,force_acquisition_qualified=complete,
        full_native_lab_qualified=False,GPU_qualification=False,empirical_material_qualified=False,
        original107_protocol_qualified=False,causal_whole_protocol_improvement_qualified=False,closed_energy_law_qualified=False,
        cases={f'substeps-{s}-iterations-{i}':value for (s,i),value in cases.items()},
        refinement=refinement,ownership=ownership,native_bootstrap_source_binding=bootstrap,
        software_gate_exercised_native_bootstrap=False,
        immutable_v1_pure_physics_source_sha256=V1_PURE_SHA256,
        checks=checks,check_count=len(checks),error=error,input_sha256=archive.inputs,
        sdk_steps_performed_by_assessor=0,model_calls=False,process_signals_sent=False,
        scope='Independent exact retained-array/source/runtime/ownership assessment of one fixed accelerated synthetic CPU cycle; no empirical/rate/GPU/original107/full-room qualification')

