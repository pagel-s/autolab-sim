"""V5 postterminal audit with strict JSON representation of unchanged physics.

This new contract was not admitted before the experiment. It does not fabricate
the missing outer admission, alter the failed V3 receipt, or rerun physical work.
"""
from datetime import datetime, timezone
import json
import math
from pathlib import Path

from . import contact_short_cycle_audit_v3 as v3
from .contact_short_cycle_audit_v1 import Archive, PROFILES, _walk_frames, clean_owned_exit, require, verify_generation_frame
from scripts.qualify_software import source_manifest

ORIGINAL = 'reports/native-contact-short-cycle-cpu-v3-independent-assessment-001/qualification.json'
ORIGINAL_SHA256 = 'b8b2f2c0875184fd3dd6d1979ae25ca6c48c98297dc566ec68922164eca0d541'
PRIOR_OPERATIONAL = 'reports/native-contact-short-cycle-cpu-v4-independent-assessment-001/qualification.json'
PRIOR_OPERATIONAL_SHA256 = '6652cdcc9efa32b6b87859422561ec404cabcc5ac8671137fb02cb61c4e9733a'
PRIOR_OPERATIONAL_SOURCES = {
    'labenv/contact_short_cycle_audit_v4.py':'a8fbfa09b937bbf55d8fba3493f4ef62687db8f790bd60a9c56b44d34d8b7f0f',
    'scripts/assess_native_contact_short_cycle_cpu_v4.py':'9c0f84cae255d8c92ddd1b25632cf42a468139a991bdd783c406b63da40fd236',
}
PRIOR_SOFTWARE = 'reports/software-qualification-173/qualification.json'
PRIOR_SOFTWARE_SHA256 = '8d7ec32002fa4f5862321a58db73f567a7d917b49896d75a67d5d9dd809dbd3d'
SUPPLEMENTAL = 'reports/native-contact-short-cycle-cpu-v3-independent-terminal-review-001/review.json'
SUPPLEMENTAL_SHA256 = '6d5798ed48e623212dc0b4882b7070383eeb2bea6d2ff1aacc000a9362217db1'
OWNER = 'reports/development-owned-qualification-145'
CAMPAIGN = 'reports/native-contact-short-cycle-cpu-003'
MISSING = OWNER+'/admission.json'
SOFTWARE = 'reports/software-qualification-174/qualification.json'
OLD_SOFTWARE = 'reports/software-qualification-172/qualification.json'
OLD_SOFTWARE_SHA256 = '5046e4b71f7f23da1bf790fd5639a1ac20bd2c62ea8d1c7e6fb5262b61fb807a'
APPROVAL = 'reports/native-contact-v3-root-admission-001/matrix-approval.json'
APPROVAL_SHA256 = '3c7781071364464ca88fd8c565f10a373ea6b8384a071133f09fe32ef7acaefc'
LAUNCHER = 'reports/native-contact-v3-owned-launch-design-001/launch-matrix-once.py'
LAUNCHER_SHA256 = '901082fd4e7ca228f116a6eb62359dfdf7c449144a710e8dd9ee996a03655dc9'
RETAINED = {
    OWNER+'/prelaunch.json': '337251222f34ba2caf57e58afae87de3d1b01094deb444de2d7a789c4555d75d',
    OWNER+'/launch.json': 'a9d52130759f3adc364f634e271e113a2f2ad647fe215a933877eaed1d609411',
    OWNER+'/host-observations.json': '99ed4dd5ee36235c056c9ea90d4c190bb5bc362a32c6d4c515cf89c81fd0c956',
    APPROVAL: APPROVAL_SHA256,
    LAUNCHER: LAUNCHER_SHA256,
}
IMMUTABLE_SOURCES = {
    'labenv/contact_short_cycle_audit_v1.py': '8e78ccd2bff8345876c8565865d9e55552b1935d428ad977e008f8574b381915',
    'labenv/contact_short_cycle_audit_v2.py': '15c460bde574b50a5523f227b1718226d24d585418d04fb593ef776c44d7c4f8',
    'labenv/contact_short_cycle_audit_v3.py': 'b5b50acc16fc87ca1ebd9d56760db9886ca5ac7bcdc4abd4cc28055a5f715929',
    'scripts/assess_native_contact_short_cycle_cpu_v3.py': 'f6e60fb6b9a9b2332fa3ccd1ba2f3ae3c05c016ce80c3d690900767b340d547d',
}
NEW_SOURCES = ('labenv/contact_short_cycle_audit_v5.py',
    'scripts/assess_native_contact_short_cycle_cpu_v5.py', 'tests/test_contact_short_cycle_audit_v5.py')
EXPECTED_CHECKS = [
    'original141_zero_step_refusal_preserved',
    'original143_mass_and_missing_live_host_refusals_preserved',
    'independent_zero_step_actual_construction_bound_before145',
    'software172_ordinary_domain_and_separate_exact_native_bootstrap_bound',
    'producer_never_self_qualifies', 'exact2160_issued_returned_and311040_original_iterations',
    *[f'substeps-{s}-iterations-{i}_independent_raw_method_sensor_and_numerical_gates' for s,i in PROFILES],
    'all_four_single_parameter_refinement_pairs_below2percent',
]
OPERATIONAL_SCOPE = ('New V5 postterminal operational audit of actual145 using its existing prelaunch, '
    'root approval, launch and genuine host records. V5 was not predeclared before145. '
    'No owner145/admission.json is invented or substituted; the original V3 refusal remains unchanged. '
    'Failed V4 is also preserved: it compared integer step keys directly to string keys from JSON. '
    'V5 corrects only that representation comparison with collision-checked finite JSON roundtrip '
    'and exact values, without numerical tolerance or method changes. Software174 covers the new assessor; '
    'the original producer and constructor retain software172, and V4 remains a failed software173-bound audit.')


def strict_json_value(value):
    """Normalize only legal finite JSON data and unambiguous integer object keys.

    Integer keys are required by the immutable per-step digest collector. No
    arbitrary object/string conversion, float-key conversion or key overwrite
    is permitted. In particular, {1:..., '1':...} is rejected before json.dumps.
    """
    def visit(node):
        kind=type(node)
        if kind is dict:
            seen=set()
            for key,child in node.items():
                require(type(key) in (str,int), 'Non-JSON object key type')
                canonical=str(key) if type(key) is int else key
                require(canonical not in seen, 'JSON object key collision')
                seen.add(canonical)
                visit(child)
        elif kind is list:
            for child in node:visit(child)
        elif kind is float:
            require(math.isfinite(node), 'Nonfinite JSON number')
        else:
            require(node is None or kind in (str,int,bool), 'Non-JSON value type')
    visit(value)
    return json.loads(json.dumps(value,allow_nan=False))


def exact_json_values(left,right):
    """Exact JSON value/type equality, without floating tolerances or coercion."""
    if type(left) is not type(right):return False
    if type(left) is dict:
        return left.keys()==right.keys() and all(exact_json_values(left[k],right[k]) for k in left)
    if type(left) is list:
        return len(left)==len(right) and all(exact_json_values(a,b) for a,b in zip(left,right))
    return left==right


def time(value):
    result = datetime.fromisoformat(value)
    require(result.tzinfo is not None, 'Explicit timezone required')
    return result


def expected_environment(root):
    return dict(CUDA_VISIBLE_DEVICES='', PYTHONNOUSERSITE='1',
        PYTHONPATH=str(root/'integrations/contact_cpu_bootstrap_v1'),
        OMP_NUM_THREADS='2', OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2')


def validate_v3_refusal(original, replay, *, missing_exists):
    """Require the exact complete numerical result and the sole original gap."""
    require(not missing_exists, 'The originally missing outer admission must remain absent')
    require(original['schema_version']=='native-contact-short-cycle-independent-audit-3'
        and original['status']=='not_qualified'
        and original['error']=="FileNotFoundError(2, 'No such file or directory')"
        and original['ownership']=={}
        and original['bounded_cpu_short_cycle_numerical_qualified'] is False
        and original['force_acquisition_qualified'] is False
        and original['sdk_steps_performed_by_assessor']==0
        and original['model_calls'] is False and original['process_signals_sent'] is False,
        'Only the exact original V3 operational refusal is eligible')
    require(original['checks']==[dict(name=name,passed=True) for name in EXPECTED_CHECKS]
        and original['check_count']==len(EXPECTED_CHECKS)
        and set(original['cases'])=={f'substeps-{s}-iterations-{i}' for s,i in PROFILES}
        and all(case['metrics']['accepted'] is True for case in original['cases'].values())
        and original['refinement']['passed'] is True,
        'Every original case and paired numerical gate must already pass')
    require(sum(c['metrics']['actual_steps'] for c in original['cases'].values())==2160
        and sum(c['metrics']['actual_original_iterations'] for c in original['cases'].values())==311040
        and sum(c['iteration_evidence']['retained_iteration_records'] for c in original['cases'].values())==2500,
        'Complete original raw-step and retained-iteration coverage required')
    core={key:value for key,value in original.items() if key not in ('assessed_utc','review_source_sha256')}
    require(exact_json_values(strict_json_value(replay),core),
        'Immutable V3 JSON numerical/input replay differs from the preserved original result')
    require(original['review_source_sha256']==IMMUTABLE_SOURCES,
        'The original V3 reviewer source binding differs')
    return True


def verify_prior_operational_refusal(archive, original):
    prior=archive.json(PRIOR_OPERATIONAL,PRIOR_OPERATIONAL_SHA256)
    require(prior['schema_version']=='native-contact-short-cycle-independent-audit-4'
        and prior['status']=='not_qualified'
        and prior['error']=="ValueError('Immutable V3 numerical/input replay differs from the preserved original result')"
        and prior['checks']==[dict(name='fresh173_covers_new_postterminal_assessor_only',passed=True)]
        and prior['check_count']==1 and prior['ownership']=={} and prior['original_missing_callsite']=={}
        and prior['original_assessment_path']==ORIGINAL and prior['original_assessment_sha256']==ORIGINAL_SHA256
        and prior['original_assessment_status']=='not_qualified' and prior['original_refusal_preserved'] is True
        and prior['posthoc_operational_audit'] is True and prior['numerical_method_and_limits_unchanged'] is False
        and prior['bounded_cpu_short_cycle_numerical_qualified'] is False
        and prior['force_acquisition_qualified'] is False and prior['sdk_steps_performed_by_assessor']==0
        and prior['model_calls'] is False and prior['process_signals_sent'] is False
        and prior['review_source_sha256']==dict(IMMUTABLE_SOURCES,**PRIOR_OPERATIONAL_SOURCES)
        and prior['software_gate']==PRIOR_SOFTWARE
        and prior['input_sha256'][PRIOR_SOFTWARE]==PRIOR_SOFTWARE_SHA256,
        'The exact failed V4 representation refusal and software173/source history must remain unchanged')
    for name in ('cases','refinement','construction_readback_binding','native_bootstrap_source_binding'):
        require(exact_json_values(prior[name],original[name]), 'Failed V4 serialized numerical/provenance values differ from original V3')
    for name,digest in prior['input_sha256'].items():archive.pin(name,digest)
    return prior


def validate_assessor_gate(gate, current_sources, started_utc, *, prior_test_ids, original_assessed_utc):
    require(gate['status']=='passed' and gate['qualification_mode']=='fresh_process_per_test_module_v1'
        and gate['production_scope'] is True and gate['production_full_suite_qualified'] is True
        and clean_owned_exit(gate['supervision']) and gate['sources_unchanged_during_run'] is True
        and gate['final_source_bytes_match'] is True
        and all(type(gate[k]) is int and gate[k]==0 for k in
            ('failures','errors','skipped','unittest_errors','infrastructure_errors')),
        'Fresh software174 must pass the complete module-isolated software contract')
    require(gate['source_sha256']==current_sources
        and set(NEW_SOURCES).issubset(current_sources)
        and all(current_sources.get(name)==digest for name,digest in IMMUTABLE_SOURCES.items()),
        'Software174 must bind exact current membership, new assessor/tests and unchanged numerical helpers')
    count=gate['test_count']
    require(type(count) is int and count>=1342 and count==gate['completed_test_count']
        ==gate['observed_test_starts']==gate['observed_test_finishes']
        and len(gate['test_ids'])==len(set(gate['test_ids']))==count
        and gate['test_ids']==gate['finished_test_ids']==gate['verified_complete_module_test_ids']
        and gate['test_id_coverage']['baseline_test_count']==1311
        and gate['test_id_coverage']['baseline_missing_test_ids']==[]
        and set(prior_test_ids).issubset(gate['test_ids'])
        and any(name.startswith('test_contact_short_cycle_audit_v5.') for name in gate['test_ids']),
        'Complete unique baseline and current test IDs required')
    modules=sorted(name for name in current_sources
        if Path(name).parent==Path('tests') and Path(name).name.startswith('test_') and Path(name).suffix=='.py')
    require(all(type(gate[name]) is int and gate[name]>0 for name in ('expected_module_workers',
        'module_invocations_issued','actual_module_workers_started','completed_module_workers'))
        and gate['expected_module_workers']==gate['module_invocations_issued']
        ==gate['actual_module_workers_started']==gate['completed_module_workers']==len(gate['module_inventory'])
        and gate['module_inventory']==modules
        and time(original_assessed_utc)<time(gate['supervision']['started_utc'])
        and time(gate['supervision']['finished_utc'])<=time(started_utc),
        'Software174 must complete once per current module before this postterminal assessment')
    return True


def verify_exact_old_ownership_refusal(archive, campaign, owner_record, host_observations):
    """Prove the original missing callsite without changing its fail-closed code."""
    try:
        v3.audit_ownership_v3(archive, campaign, owner_record, host_observations, {})
    except FileNotFoundError as exc:
        require(exc.errno==2 and exc.filename is not None
            and Path(exc.filename).resolve()==archive.root/MISSING,
            'The immutable old ownership failure is not the sole known missing outer admission')
        return dict(path=MISSING,errno=2,immutable_old_ownership_callsite_verified=True)
    raise ValueError('The original ownership code must still refuse its missing outer admission')


def validate_prelaunch_records(root, prelaunch, launch, approval, gate, metadata):
    require(prelaunch==dict(launch,jobs=[]) and len(launch['jobs'])==1
        and launch['schema_version']=='native-contact-v3-owned-launch-1'
        and launch['output']==str(root/CAMPAIGN)
        and launch['environment']==expected_environment(root)
        and launch['observer_source_sha256']==LAUNCHER_SHA256
        and type(launch['observer_pid']) is int and launch['observer_pid']>1
        and type(launch['observer_start_ticks']) is int and launch['observer_start_ticks']>0,
        'Exact existing prelaunch/launch/observer/environment binding required')
    require(launch['root_approval_path']==APPROVAL and launch['root_approval_sha256']==APPROVAL_SHA256
        and launch['software_gate_sha256']==OLD_SOFTWARE_SHA256
        and approval['status']=='authorized_matrix_once_after_actual172_and_independent144'
        and approval['owner']==OWNER and approval['output']==CAMPAIGN
        and approval['max_SDK_calls']==2160 and approval['predeclared_profiles']==[list(p) for p in PROFILES]
        and approval['no_automatic_retries'] is True and approval['no_GPU_or_queue_intervention'] is True
        and approval['source_sha256'][LAUNCHER]==LAUNCHER_SHA256
        and approval['input_sha256'][OLD_SOFTWARE]==OLD_SOFTWARE_SHA256,
        'Exact actual root approval, original172 and four-profile limits required')
    require(gate['status']=='passed' and gate['qualification_mode']=='fresh_process_per_test_module_v1'
        and gate['production_scope'] is True and gate['production_full_suite_qualified'] is True
        and clean_owned_exit(gate['supervision']) and gate['sources_unchanged_during_run'] is True
        and all(type(gate[k]) is int and gate[k]==0 for k in ('failures','errors','skipped')),
        'The original producer must retain complete software172')
    require(metadata['status']=='passed_actual_admission_metadata_only'
        and metadata['software_gate']==OLD_SOFTWARE and metadata['software_gate_sha256']==OLD_SOFTWARE_SHA256
        and metadata['SDK_calls']==metadata['worker_processes_started']==0
        and time(gate['supervision']['finished_utc'])<=time(approval['utc'])<=time(launch['created_utc']),
        'Actual gate172/zero-SDK metadata/root approval must precede the original execution')
    return True


def owned_roles(root, launch, life, workers):
    interpreter=str(root/'.cache/python-stability-001/install/bin/python3.12')
    producer=str(root/'scripts/probe_native_contact_short_cycle_cpu_v3.py')
    campaign=root/CAMPAIGN
    coordinator=[interpreter,'-X','faulthandler','-u',producer,'--output',str(campaign)]
    outer=[interpreter,'-X','faulthandler','-u',str(root/'scripts/run_owned_command.py'),
        '--output',str(root/OWNER/'command'),'--cwd',str(root),'--',*coordinator]
    job=launch['jobs'][0]
    require(clean_owned_exit(life) and job['command']==outer and life['command']==coordinator
        and life['coordinator_pid']==job['pid']
        and time(launch['created_utc'])<=time(life['started_utc'])<=time(life['finished_utc']),
        'Exact clean original outer/coordinator command and lifetime required')
    roles=[dict(role='outer',pid=job['pid'],ticks=job['start_ticks'],command=outer,
        parent=launch['observer_pid'],life=dict(life,started_utc=launch['created_utc'])),
        dict(role='coordinator',pid=life['owned_pid'],ticks=life['owned_start_ticks'],
        command=coordinator,parent=job['pid'],life=life)]
    require(set(workers)=={f'substeps-{s}-iterations-{i}' for s,i in PROFILES}, 'All four original worker records required')
    for s,i in PROFILES:
        label=f'substeps-{s}-iterations-{i}';record=workers[label]
        command=[interpreter,'-X','faulthandler','-u',producer,'--output',str(campaign/label),
            '--substeps',str(s),'--iterations',str(i),'--captured-input',str(campaign)]
        require(clean_owned_exit(record) and record['command']==command and record['coordinator_pid']==life['owned_pid']
            and time(life['started_utc'])<=time(record['started_utc'])<=time(record['finished_utc'])<=time(life['finished_utc']),
            'Every original worker must have its exact command/parent and clean contained lifetime')
        roles.append(dict(role=label,pid=record['owned_pid'],ticks=record['owned_start_ticks'],
            command=command,parent=life['owned_pid'],life=record))
    require(all(type(r['pid']) is int and r['pid']>1 and type(r['ticks']) is int and r['ticks']>0 for r in roles)
        and len({r['pid'] for r in roles})==6 and len({(r['pid'],r['ticks']) for r in roles})==6,
        'Six distinct exact original process generations required')
    return roles


def validate_live_frame(frame, role, root, observed):
    require(frame['role']==role['role'] and frame['environment']==expected_environment(root)
        and frame['executable']==role['command'][0]
        and frame['executable_sha256']=='87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82',
        'Every original live role needs exact native CPU environment and interpreter bytes')
    return verify_generation_frame(frame,role['pid'],role['ticks'],role['command'],role['parent'],root,
        role['life'],observed,native_environment=True,
        runtime_sha='87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82')


def validate_terminal(terminal, roles, observer_pid):
    require(terminal['reviewer_host_pid']==observer_pid
        and time(terminal['observed_utc'])>=max(time(r['life']['finished_utc']) for r in roles)
        and len(terminal['processes'])==6, 'The original genuine host terminal proof must follow all six lifetimes')
    for role in roles:
        rows=[r for r in terminal['processes'] if r['pid']==role['pid'] and r['recorded_start_ticks']==role['ticks']]
        require(len(rows)==1 and rows[0]['same_generation_running'] is False,
            'All six exact original generations must be inactive')
        row=rows[0]
        require(row['proc_exists'] is False or (type(row.get('stat')) is str
            and (int(row['stat'].rsplit(')',1)[1].split()[19])!=role['ticks']
                or row['stat'].rsplit(')',1)[1].split()[0] in ('Z','X','x'))),
            'A present PID needs raw inactive state or different-generation evidence')
    return True


def verify_live_roles(frames, roles, root):
    for role in roles:
        candidates=[(f,t) for f,t in frames if f['pid']==role['pid'] and f['start_ticks']==role['ticks']]
        errors=[]
        for frame,observed in candidates:
            try:
                validate_live_frame(frame,role,root,observed)
                break
            except (ValueError,KeyError,TypeError) as exc: errors.append(str(exc))
        else: raise ValueError('No exact genuine live-host proof for '+role['role']+': '+repr(errors))
    return True


def verify_supplemental_anchor(archive):
    retained=archive.json(SUPPLEMENTAL,SUPPLEMENTAL_SHA256)
    require(retained['status']=='not_qualified_missing_required_outer_admission'
        and retained['formal_assessment_path']==ORIGINAL
        and retained['formal_assessment_sha256']==ORIGINAL_SHA256
        and retained['missing_required_path']==MISSING
        and retained['bounded_cpu_short_cycle_numerical_qualified'] is False
        and retained['force_acquisition_qualified'] is False
        and retained['check_count']==len(retained['checks'])==26
        and all(row['passed'] is True for row in retained['checks'])
        and retained['all_supplemental_checks_passed'] is True
        and retained['ownership']['exact_clean_generations']==6
        and retained['ownership']['all_live_frames_bound'] is True
        and retained['ownership']['all_original_generations_inactive'] is True
        and len(retained['input_sha256'])==15497,
        'Exact pre-V4 supplemental failure/host/source closure must remain unchanged')
    for name,digest in retained['input_sha256'].items(): archive.pin(name,digest)
    return dict(path=SUPPLEMENTAL,sha256=SUPPLEMENTAL_SHA256,input_count=15497,
        original_status=retained['status'],input_hashes_reverified=True)


def audit_existing_operational_closure(archive):
    root=archive.root
    for name,digest in RETAINED.items(): archive.pin(name,digest)
    launch=archive.json(OWNER+'/launch.json')
    prelaunch=archive.json(OWNER+'/prelaunch.json')
    approval=archive.json(APPROVAL)
    gate=archive.json(OLD_SOFTWARE,OLD_SOFTWARE_SHA256)
    metadata=archive.json(launch['metadata_preflight_path'],launch['metadata_preflight_sha256'])
    require(approval['input_sha256'].get(launch['metadata_preflight_path'])==launch['metadata_preflight_sha256'],
        'Actual metadata receipt must be bound by the prior root approval')
    validate_prelaunch_records(root,prelaunch,launch,approval,gate,metadata)
    for field in ('source_sha256','input_sha256'):
        for name,digest in approval[field].items(): archive.pin(name,digest)
    for name,digest in gate['source_sha256'].items(): archive.pin(name,digest)
    life=archive.json(OWNER+'/command/owner.json')
    workers={f'substeps-{s}-iterations-{i}':archive.json(CAMPAIGN+f'/owner-substeps-{s}-iterations-{i}/owner.json') for s,i in PROFILES}
    roles=owned_roles(root,launch,life,workers)
    manifest=archive.json(OWNER+'/host-observations.json')
    require(len(manifest['preterminal_paths'])==14 and len(set(manifest['preterminal_paths']))==14
        and manifest['postterminal_path']==OWNER+'/postterminal-host.json', 'Exact original host-proof manifest required')
    frames=[]
    for name in manifest['preterminal_paths']:
        require(Path(name).parent==Path(OWNER) and Path(name).name.startswith('preterminal-'), 'Host proof escaped the original owner')
        node=archive.json(name)
        require(node['reviewer_host_pid']==launch['observer_pid'] and node['observer_source_sha256']==LAUNCHER_SHA256,
            'Genuine live witness must be the exact approved original launcher')
        frames.extend(_walk_frames(node))
    verify_live_roles(frames,roles,root)
    terminal=archive.json(manifest['postterminal_path'])
    validate_terminal(terminal,roles,launch['observer_pid'])
    monitor=archive.json(OWNER+'/host-monitor-summary.json')
    names=sorted(r['role'] for r in roles)
    require(monitor['status']=='completed_readonly_host_observation' and monitor['outer_returncode']==0
        and monitor['known_roles']==monitor['positive_roles']==names and monitor['missing_positive_roles']==[]
        and monitor['all_expected_generations_observed'] is True and monitor['all_known_generations_inactive'] is True
        and monitor['observer_source_sha256']==LAUNCHER_SHA256
        and monitor['host_observation_manifest_sha256']==RETAINED[OWNER+'/host-observations.json']
        and monitor['SDK_modules_loaded']==[] and monitor['SDK_calls']==monitor['model_calls']==monitor['signals_sent']==monitor['automatic_retries']==0
        and monitor['qualification'] is False and len(monitor['observation_errors'])==1
        and monitor['observation_errors'][0]['error']=="FileNotFoundError(2, 'No such file or directory')"
        and time(launch['created_utc'])<=time(monitor['observation_errors'][0]['observed_utc'])<time(life['started_utc'])
        and time(monitor['finished_utc'])>=time(terminal['observed_utc']),
        'Only the retained early-before-owner observation error is allowed; every role must still be witnessed')
    return dict(exact_clean_generations=6,all_live_frames_bound=True,all_original_generations_inactive=True,
        original_prelaunch_and_root_approval_bound=True,original_software_gate=OLD_SOFTWARE,
        generations=[{key:r[key] for key in ('role','pid','ticks')} for r in roles],
        retained_early_before_owner_observation_errors=monitor['observation_errors'])


def assess_campaign(campaign,owner_record,host_observations,*,root):
    archive=Archive(root)
    started=datetime.now(timezone.utc).isoformat()
    checks=[];error=None;replay={};ownership={};original={};new_gate={};missing_proof={};numerics=False;supplemental={};prior={}
    def check(name,value):
        require(value,name);checks.append(dict(name=name,passed=True))
    try:
        require(Path(campaign).resolve()==archive.root/CAMPAIGN
            and Path(owner_record).resolve()==archive.root/OWNER/'launch.json'
            and Path(host_observations).resolve()==archive.root/OWNER/'host-observations.json',
            'V5 is limited to the exact retained actual145 campaign, owner and host manifest')
        for name,digest in dict(IMMUTABLE_SOURCES,**PRIOR_OPERATIONAL_SOURCES).items(): archive.pin(name,digest)
        original=archive.json(ORIGINAL,ORIGINAL_SHA256)
        prior=verify_prior_operational_refusal(archive,original)
        supplemental=verify_supplemental_anchor(archive)
        previous_gate=archive.json(PRIOR_SOFTWARE,PRIOR_SOFTWARE_SHA256)
        new_gate=archive.json(SOFTWARE)
        check('fresh174_covers_new_postterminal_assessor_only',validate_assessor_gate(new_gate,source_manifest(archive.root),started,
            prior_test_ids=previous_gate['test_ids'],original_assessed_utc=prior['assessed_utc']))
        for name,digest in new_gate['source_sha256'].items(): archive.pin(name,digest)
        for name,digest in original['input_sha256'].items(): archive.pin(name,digest)
        replay=v3.assess_campaign(campaign,owner_record,host_observations,root=archive.root)
        check('exact_original_v3_refusal_and_complete_immutable_numerical_replay',
            validate_v3_refusal(original,replay,missing_exists=(archive.root/MISSING).exists()))
        numerics=True
        for name,digest in replay['input_sha256'].items(): archive.pin(name,digest)
        missing_proof=verify_exact_old_ownership_refusal(archive,Path(campaign).resolve(),Path(owner_record).resolve(),Path(host_observations).resolve())
        check('exact_missing_callsite_proven_without_error_substitution',bool(missing_proof))
        ownership=audit_existing_operational_closure(archive)
        check('actual_preexecution_records_and_all_six_genuine_generations',bool(ownership))
        for name,digest in list(archive.inputs.items()): archive.pin(name,digest)
        check('all_current_retained_raw_source_runtime_and_input_hashes_unchanged',True)
        check('software174_current_source_membership_unchanged',source_manifest(archive.root)==new_gate['source_sha256'])
        check('missing_outer_receipt_not_synthesized',(archive.root/MISSING).exists() is False)
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError) as exc:
        error=repr(exc)
    complete=error is None and len(checks)==7
    return dict(schema_version='native-contact-short-cycle-independent-audit-5',
        status='qualified_bounded_cpu_short_cycle' if complete else 'not_qualified',
        bounded_cpu_short_cycle_numerical_qualified=complete,force_acquisition_qualified=complete,
        posthoc_operational_audit=True, original_assessment_path=ORIGINAL,
        original_assessment_sha256=ORIGINAL_SHA256, original_assessment_status='not_qualified',
        original_refusal_preserved=bool(original) and original.get('status')=='not_qualified',
        prior_operational_assessment_path=PRIOR_OPERATIONAL,
        prior_operational_assessment_sha256=PRIOR_OPERATIONAL_SHA256,
        prior_operational_assessment_status='not_qualified',
        prior_operational_refusal_preserved=bool(prior),
        replay_representation='collision_checked_finite_JSON_roundtrip_then_exact_value_and_type_equality',
        numerical_method_and_limits_unchanged=numerics,operational_audit_scope=OPERATIONAL_SCOPE,
        original_missing_callsite=missing_proof,
        pre_v4_supplemental_anchor=supplemental,
        software_gate=SOFTWARE,software_gate_exercised_native_bootstrap=False,
        cases=replay.get('cases',{}),refinement=replay.get('refinement',{}),ownership=ownership,
        native_bootstrap_source_binding=replay.get('native_bootstrap_source_binding',{}),
        construction_readback_binding=replay.get('construction_readback_binding',{}),
        full_native_lab_qualified=False,GPU_qualification=False,empirical_material_qualified=False,
        original107_protocol_qualified=False,causal_whole_protocol_improvement_qualified=False,closed_energy_law_qualified=False,
        checks=checks,check_count=len(checks),error=error,input_sha256=archive.inputs,
        sdk_steps_performed_by_assessor=0,model_calls=False,process_signals_sent=False,
        assessment_started_utc=started,scope='One retained accelerated synthetic CPU cycle; no new physical execution, empirical/rate/GPU/original107/full-room qualification.')
