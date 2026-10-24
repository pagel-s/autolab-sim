"""Independently retain failed/incomplete171; never rerun or hide the abort."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
inputs={}
checks=[]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def pin(name):
    path=Path(name)
    if not path.is_absolute():path=ROOT/path
    inputs[str(path.relative_to(ROOT))]=sha(path)
    return path
def read(name):return json.loads(pin(name).read_text())
def check(name,value):checks.append(dict(name=name,passed=bool(value)))

a=read('reports/python-runtime-full-assessment-008/assessment.json')
q=read('reports/software-qualification-171/qualification.json')
s=read('reports/software-qualification-171/source-snapshot.json')
o=read('reports/software-qualification-171/worker/owner.json')
previous=read('reports/software-qualification-170/source-snapshot.json')
previous_failure=read('reports/software-qualification-170/qualification.json')
prior_runtime=read('reports/python-runtime-full-assessment-006/assessment.json')
build=read('reports/python-stability-build-003/build.json')
check('actual_failed_incomplete_suite_has_no_invented_test_count',
    q['status']=='failed' and q['test_count'] is q['failures'] is q['skipped'] is None
    and q['errors']==1 and q['error']=='Worker exited without a final test result'
    and not (ROOT/'reports/software-qualification-171/worker-result.json').exists()
    and a['isolated_runtime_suite_passed'] is False)
check('exact910_current_source_inventory_and_unchanged_during_run',
    len(s)==910 and q['source_sha256']==s and q['sources_unchanged_during_run'] is True
    and all(sha(ROOT/name)==digest for name,digest in s.items()))
paths=[*ROOT.glob('labenv/*.py'),*ROOT.glob('scripts/*.py'),*ROOT.glob('tests/test_*.py'),
    *ROOT.glob('integrations/arena/*.py'),*ROOT.glob('viewer/*')]
check('exact_current_source_membership910',set(s)=={str(path.relative_to(ROOT)) for path in paths if path.is_file()})
changed={name for name,digest in previous.items() if s.get(name)!=digest}
expected={'labenv/contact_short_cycle_audit_v3.py','scripts/probe_native_contact_construction_cpu_v3.py',
    'scripts/probe_native_contact_short_cycle_cpu_v3.py','tests/test_parent_bound_binary.py'}
check('only_three_unadmitted_gate_pointers_and_one_test_observer_changed',
    set(s)==set(previous) and changed==expected)
for name in expected-{'tests/test_parent_bound_binary.py'}:
    prior=(ROOT/'reports/native-contact-short-cycle-audit-v3-gate-supersession-001/previous'/name
        if name.startswith('labenv/') else ROOT/'reports/native-contact-construction-v3-gate-supersession-001/prior170-candidate'/name)
    check('exact_ascii170_to171_only_'+name,
        sha(pin(prior))==previous[name] and pin(name).read_bytes()==prior.read_bytes().replace(b'170',b'171'))
original=pin('reports/parent-proc-observation-repair-001/original/tests/test_parent_bound_binary.py')
test=pin('tests/test_parent_bound_binary.py')
check('only_exact_absent_process_exception_tuple_repair',sha(original)==previous['tests/test_parent_bound_binary.py']
    and test.read_text()==original.read_text().replace('except FileNotFoundError:return True',
        'except(FileNotFoundError,ProcessLookupError):return True'))
check('failed170_result_remains_failed_not_rewritten',previous_failure['status']=='failed'
    and previous_failure['test_count']==1311 and previous_failure['errors']==1)
runtime=pin(a['command'][0])
bootstrap=pin(a['bootstrap_path'])
saved_bootstrap=pin('reports/python-runtime-full-assessment-003/bootstrap/sitecustomize.py')
check('same_actual_isolated_interpreter_build_and_bootstrap_bytes',
    sha(runtime)==a['runtime_sha256']==build['built_interpreter_sha256']==prior_runtime['runtime_sha256']
    and sha(bootstrap)==sha(saved_bootstrap)==a['bootstrap_sha256']==prior_runtime['bootstrap_sha256'])
check('same_explicit_cpu_package_environment_metadata',a['environment']==prior_runtime['environment']
    and a['environment']['CUDA_VISIBLE_DEVICES']=='' and a['metadata_returncode']==0
    and a['runtime_metadata']['executable']==str(runtime)
    and a['runtime_metadata']['numpy']=='2.5.1'
    and a['runtime_metadata']['numpy_path']==str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages/numpy/__init__.py'))
command=[str(runtime),'-X','faulthandler',str(ROOT/'scripts/qualify_software.py'),
    '--output',str(ROOT/'reports/software-qualification-171')]
check('exact_original_supervisor_worker_commands_and_receipts',a['command']==command
    and o['command']==command[:4]+['--worker']+command[4:]
    and q['supervision']==o and o['coordinator_pid']==a['pid'])
check('actual_worker_SIGABRT_and_outer_failure_are_retained',a['status']==o['status']=='exited'
    and a['returncode']==1 and o['returncode']==-6 and o['termination_signal']==6
    and a['stopped'] is o['stopped'] is True and not o.get('interruption_signal') and not o.get('forced_kill'))
for role,pid,ticks,parent,argv in (
    ('supervisor',3013092,23568412,3013088,command),
    ('worker',3013093,23568419,3013092,o['command'])):
    row=a[role+'_preterminal']
    before,after=[row[key].rsplit(')',1)[1].split() for key in ('stat_before','stat_after')]
    check(role+'_genuine_saved_PID_generation_parent_argv_cwd',row['pid']==pid and row['start_ticks']==ticks
        and int(before[19])==int(after[19])==ticks and int(before[1])==int(after[1])==parent
        and row['ppid']==parent and row['argv']==argv and row['cwd']==str(ROOT)
        and row['same_generation'] is True and before[0] not in ('Z','X','x') and after[0] not in ('Z','X','x'))
check('worker_lifetime_nested_inside_assessment',a['started_unix']<=datetime.fromisoformat(o['started_utc']).timestamp()
    <=datetime.fromisoformat(o['finished_utc']).timestamp()<=a['finished_unix'])
crash=pin('reports/software-qualification-171/worker/stdout-stderr.log').read_text()
log=pin('reports/software-qualification-171/unittest.log').read_text()
check('stack_smashing_abort_and_unfinished_test_log_retained',
    '*** stack smashing detected ***' in crash and 'Fatal Python error: Aborted' in crash
    and 'copy.py' in crash and 'biology_acquisition.py' in crash and not log.endswith('\nOK\n'))
check('no_runtime_repair_or_causal_claim',all(a[key] is False for key in
    ('installed_runtime_modified','queued_jobs_modified','root_cause_identified','repair_established')))
for name in ('reports/python-runtime-full-assessment-008/run.py',
    'reports/python-runtime-full-assessment-008/metadata-stdout.txt',
    'reports/python-runtime-full-assessment-008/metadata-stderr.txt',
    'scripts/qualify_software.py','labenv/owned_command.py',
    'reports/python-runtime-independent-review-007/source-inventory-review.json'):
    pin(name)
pin(__file__)
result=dict(schema_version='python-runtime-independent-record-review-8',status='failed_incomplete_suite',
    reviewed_utc=datetime.now(timezone.utc).isoformat(),evidence_checks=checks,check_count=len(checks),
    all_evidence_bindings_verified=all(row['passed'] for row in checks),input_sha256=inputs,
    source_count=910,test_count=None,worker_returncode=-6,worker_signal='SIGABRT',
    full_suite_qualified=False,isolated_runtime_stability_established=False,
    original_runtime_repaired=False,root_cause_identified=False,
    scientific_qualification=False,physical_qualification=False,
    traceback_scope='Observed current Python stack location only; no causal attribution to deepcopy, biology acquisition, a particular extension or the process-exit test repair.',
    scope='Independent exact source/runtime/ownership and incomplete failure review. No rerun, SDK/model/service calls, source changes or process signals.')
with (OUT/'review.json').open('x') as stream:stream.write(json.dumps(result,indent=2)+'\n')
print(json.dumps(dict(status=result['status'],check_count=len(checks),all_evidence_bindings_verified=result['all_evidence_bindings_verified'],
    failed=[row['name'] for row in checks if not row['passed']])))
