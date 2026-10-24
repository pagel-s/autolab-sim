"""Supplemental retained-data closure; never substitutes the failed formal audit."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from labenv.contact_short_cycle_audit_v1 import _walk_frames, clean_owned_exit, verify_generation_frame

OUT = Path(__file__).resolve().parent
if (OUT/'review.json').exists():
    raise SystemExit('Refusing repeated supplemental review')
inputs = {}
def pin(name, digest=None):
    path = Path(name)
    path = path if path.is_absolute() else ROOT/path
    data = path.read_bytes()
    actual = hashlib.sha256(data).hexdigest()
    assert digest is None or actual == digest, str(path)
    inputs[str(path.relative_to(ROOT))] = actual
    return path, data
def read(name, digest=None):
    return json.loads(pin(name, digest)[1])
checks = []
def check(name, condition):
    checks.append(dict(name=name, passed=bool(condition)))
    assert condition, name

formal_path = 'reports/native-contact-short-cycle-cpu-v3-independent-assessment-001/qualification.json'
formal = read(formal_path, 'b8b2f2c0875184fd3dd6d1979ae25ca6c48c98297dc566ec68922164eca0d541')
check('formal_failure_preserved_without_override', formal['status']=='not_qualified'
    and formal['error']=="FileNotFoundError(2, 'No such file or directory')"
    and formal['bounded_cpu_short_cycle_numerical_qualified'] is False
    and formal['force_acquisition_qualified'] is False and formal['ownership']=={})
for name, digest in formal['input_sha256'].items():
    pin(name, digest)
check('all14573_formal_input_hashes_still_match', len(formal['input_sha256'])==14573)
check('all_four_raw_numerical_and_refinement_diagnostics_passed', len(formal['cases'])==4
    and all(c['metrics']['accepted'] for c in formal['cases'].values())
    and formal['refinement']['passed'] is True)
check('2160_steps_and2500_retained_iteration_records',
    sum(c['metrics']['actual_steps'] for c in formal['cases'].values())==2160
    and sum(c['iteration_evidence']['retained_iteration_records'] for c in formal['cases'].values())==2500)

owner = ROOT/'reports/development-owned-qualification-145'
campaign = ROOT/'reports/native-contact-short-cycle-cpu-003'
check('required_outer_admission_is_missing', not (owner/'admission.json').exists())
launch = read(owner/'launch.json')
life = read(owner/'command/owner.json')
prelaunch = read(owner/'prelaunch.json')
approval = read(launch['root_approval_path'], launch['root_approval_sha256'])
gate_name = 'reports/software-qualification-172/qualification.json'
gate = read(gate_name, launch['software_gate_sha256'])
metadata = read(launch['metadata_preflight_path'], launch['metadata_preflight_sha256'])
check('separately_existing_prelaunch_approval_and_software172_bindings',
    prelaunch['jobs']==[] and prelaunch['created_utc']==launch['created_utc']
    and prelaunch['root_approval_sha256']==launch['root_approval_sha256']
    and approval['status']=='authorized_matrix_once_after_actual172_and_independent144'
    and approval['input_sha256'][gate_name]==launch['software_gate_sha256']
    and gate['status']=='passed' and gate['test_count']==1324
    and all(gate[k]==0 for k in ('failures','errors','skipped'))
    and gate['sources_unchanged_during_run'] is True
    and datetime.fromisoformat(gate['supervision']['finished_utc']) <= datetime.fromisoformat(approval['utc'])
    <= datetime.fromisoformat(launch['created_utc'])
    and metadata['status']=='passed_actual_admission_metadata_only')
for name, digest in gate['source_sha256'].items(): pin(name, digest)
for field in ('source_sha256','input_sha256'):
    for name, digest in approval[field].items(): pin(name, digest)

interpreter = str(ROOT/'.cache/python-stability-001/install/bin/python3.12')
producer = str(ROOT/'scripts/probe_native_contact_short_cycle_cpu_v3.py')
command = [interpreter,'-X','faulthandler','-u',producer,'--output',str(campaign)]
job = launch['jobs'][0]
outer = [interpreter,'-X','faulthandler','-u',str(ROOT/'scripts/run_owned_command.py'),
    '--output',str(owner/'command'),'--cwd',str(ROOT),'--',*command]
check('exact_clean_outer_and_coordinator_commands', len(launch['jobs'])==1
    and clean_owned_exit(life) and life['command']==command
    and life['coordinator_pid']==job['pid'] and job['command']==outer
    and launch['output']==str(campaign))
roles = [dict(role='outer',pid=job['pid'],ticks=job['start_ticks'],command=outer,parent=None,
    life=dict(life,started_utc=launch['created_utc']),native=False),
    dict(role='coordinator',pid=life['owned_pid'],ticks=life['owned_start_ticks'],
    command=command,parent=job['pid'],life=life,native=True)]
for s,i in ((64,96),(64,192),(128,96),(128,192)):
    label=f'substeps-{s}-iterations-{i}'
    record=read(campaign/('owner-'+label)/'owner.json')
    expected=[interpreter,'-X','faulthandler','-u',producer,'--output',str(campaign/label),
        '--substeps',str(s),'--iterations',str(i),'--captured-input',str(campaign)]
    check(label+'_exact_clean_owner',clean_owned_exit(record) and record['command']==expected
        and record['coordinator_pid']==life['owned_pid']
        and datetime.fromisoformat(life['started_utc'])<=datetime.fromisoformat(record['started_utc'])
        <=datetime.fromisoformat(record['finished_utc'])<=datetime.fromisoformat(life['finished_utc']))
    roles.append(dict(role=label,pid=record['owned_pid'],ticks=record['owned_start_ticks'],
        command=expected,parent=life['owned_pid'],life=record,native=True))

manifest=read(owner/'host-observations.json')
frames=[]
for name in manifest['preterminal_paths']:
    frames.extend(_walk_frames(read(name)))
for role in roles:
    candidates=[(f,t) for f,t in frames if f['pid']==role['pid'] and f['start_ticks']==role['ticks']]
    errors=[]
    matched=None
    for frame, observed in candidates:
        try:
            verify_generation_frame(frame,role['pid'],role['ticks'],role['command'],role['parent'],
                ROOT,role['life'],observed,native_environment=role['native'],
                runtime_sha='87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82')
            matched=frame
            break
        except (ValueError,KeyError,TypeError) as exc: errors.append(str(exc))
    check(role['role']+'_genuine_live_generation_parent_command_runtime', matched is not None)
terminal=read(manifest['postterminal_path'])
check('terminal_host_observer_and_time',type(terminal['reviewer_host_pid']) is int
    and terminal['reviewer_host_pid']>1 and datetime.fromisoformat(terminal['observed_utc'])
    >= max(datetime.fromisoformat(r['life']['finished_utc']) for r in roles))
for role in roles:
    rows=[r for r in terminal['processes'] if r['pid']==role['pid'] and r['recorded_start_ticks']==role['ticks']]
    check(role['role']+'_original_generation_inactive',len(rows)==1 and rows[0]['same_generation_running'] is False
        and (rows[0].get('proc_exists') is False or (type(rows[0].get('stat')) is str
            and (int(rows[0]['stat'].rsplit(')',1)[1].split()[19])!=role['ticks']
                or rows[0]['stat'].rsplit(')',1)[1].split()[0] in ('Z','X','x')))))
monitor=read(owner/'host-monitor-summary.json')
check('early_monitor_error_preserved_and_no_missing_roles',monitor['all_expected_generations_observed'] is True
    and monitor['missing_positive_roles']==[] and len(monitor['observation_errors'])==1
    and monitor['observation_errors'][0]['error']=="FileNotFoundError(2, 'No such file or directory')")
for name,digest in list(inputs.items()): pin(name,digest)
check('all_supplemental_inputs_unchanged',True)

result=dict(schema_version='native-contact-short-cycle-v3-supplemental-terminal-review-1',
    status='not_qualified_missing_required_outer_admission', reviewed_utc=datetime.now(timezone.utc).isoformat(),
    formal_assessment_path=formal_path, formal_assessment_sha256=inputs[formal_path],
    checks=checks,check_count=len(checks),all_supplemental_checks_passed=all(c['passed'] for c in checks),
    missing_required_path='reports/development-owned-qualification-145/admission.json',
    ownership=dict(exact_clean_generations=6,all_live_frames_bound=True,all_original_generations_inactive=True,
        generations=[{k:r[k] for k in ('role','pid','ticks')} for r in roles]),
    input_sha256=inputs, bounded_cpu_short_cycle_numerical_qualified=False,force_acquisition_qualified=False,
    sdk_steps_performed_by_reviewer=0,model_calls=False,process_signals_sent=False,
    scope='Supplemental retained-array result/host/source closure only. Does not create a missing pre-execution admission, override the held assessor, rerun physics, or qualify the experiment.')
(OUT/'review.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps({k:result[k] for k in ('status','check_count','all_supplemental_checks_passed')}))
