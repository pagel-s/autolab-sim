"""Retained-data evaluator of actual174; imports/runs no production tests."""
import ast
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
CAPTURE=ROOT/'reports/software-qualification-174'
inputs={}
checks=[]
details={}

def pin(path, expected=None):
    path=Path(path)
    if not path.is_absolute():path=ROOT/path
    path=path.resolve()
    if not path.is_relative_to(ROOT):raise ValueError('Review input escaped repository')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if expected is not None and digest!=expected:raise ValueError('Retained byte mismatch: '+str(path.relative_to(ROOT)))
    inputs[str(path.relative_to(ROOT))]=digest
    return path

def read(path, expected=None):return json.loads(pin(path,expected).read_text())
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
def require(value,message):
    if not value:raise ValueError(message)
def clean(row):
    return row['status']=='exited' and type(row['returncode']) is int and row['returncode']==0 and row['stopped'] is True and not any(row.get(k) for k in ('termination_signal','interruption_signal','forced_kill'))

error=None
launch_metadata_admissible=False
try:
    a=read('reports/python-runtime-full-assessment-011/assessment.json')
    q=read(CAPTURE/'qualification.json')
    coordinator=read(CAPTURE/'coordinator-result.json')
    admission=read(CAPTURE/'admission.json')
    sources=read(CAPTURE/'source-snapshot.json',admission['source_snapshot_sha256'])
    invocation=read('reports/python-runtime-full-assessment-011/launch-invocation.json')
    approval=read(invocation['approval_path'],invocation['approval_sha256'])
    runner_review=read(invocation['runner_review_path'],invocation['runner_review_sha256'])
    runner=pin(runner_review['path'],runner_review['sha256'])
    require(approval['status']=='authorized_174_once_source_contract_clear'
        and approval['production_target']=='reports/software-qualification-174'
        and approval['automatic_retries_allowed'] is False and approval['all_current_app_test_viewer_sources_held'] is True
        and approval['SDK_calls_authorized']==approval['model_calls_authorized']==0
        and approval['actual_V5_assessment_authorized'] is approval['new_service_authorized'] is False
        and runner_review['status']=='runner_contract_clear' and runner_review['automatic_retry'] is False
        and runner_review['SDK_or_model_calls_authorized']==0,
        'Exact prior root174 approval and held-source-only scope required')
    for field in ('source_sha256','input_sha256'):
        for name,digest in approval[field].items():pin(name,digest)
    metadata_failure=read(invocation['metadata_failure_path'],invocation['metadata_failure_sha256'])
    failure_raw=pin('reports/python-runtime-full-assessment-011/prelaunch-metadata-failure.stderr.log').read_text()
    launch_metadata_admissible=(
        invocation['approved_source_sha256']==approval['source_sha256']
        and invocation['approved_input_sha256']==approval['input_sha256']
        and invocation['runner_sha256']==runner_review['sha256']
        =='9171282811cede82c2efd067a36562b8c8aacf10a95af6236a1fbf3cb2175c8e'
        and invocation['automatic_retries'] is False
        and datetime.fromisoformat(approval['utc'])<=datetime.fromisoformat(runner_review['utc'])
        and datetime.fromisoformat(runner_review['utc']).timestamp()<=a['started_unix']
        and invocation['status']=='actual_launch_recorded_after_start' and 'prepared_utc' not in invocation
        and datetime.fromisoformat(invocation['recorded_utc']).timestamp()>=a['started_unix']
        and invocation['actual_runner_started_unix']==a['started_unix'] and invocation['actual_suite_pid']==a['pid']
        and metadata_failure['status']=='preserved_prelaunch_report_formatter_failure'
        and metadata_failure['error']=="KeyError('no_automatic_retries')"
        and metadata_failure['actual_suite_retried'] is False
        and metadata_failure['source_or_suite_contract_changed'] is False
        and metadata_failure['prelaunch_receipt_not_synthesized'] is True
        and failure_raw=="Traceback (most recent call last):\n  File \"<stdin>\", line 6, in <module>\nKeyError: 'no_automatic_retries'\n"
        and all(sources.get(name)==digest for name,digest in approval['source_sha256'].items()
            if Path(name).suffix!='.md'))
    check('genuine_prior_root_and_runner_approval_admissible_despite_retained_report_formatter_failure',launch_metadata_admissible)
    mode='fresh_process_per_test_module_v1'
    require(a['status']=='exited' and a['returncode']==0 and a['isolated_runtime_suite_passed'] is True
        and q['status']=='passed' and q['qualification_mode']==mode and q['production_scope'] is True
        and q['production_full_suite_qualified'] is True, 'Actual174 is not a completed passing module-isolated suite')
    check('explicit_passing_new_architecture_not_long_lived_repair',a['qualification_mode']==mode
        and a['long_lived_runtime_stability_established'] is False
        and q['long_lived_runtime_repaired'] is False and q['root_cause_identified'] is False)
    current_paths=[*ROOT.glob('labenv/*.py'),*ROOT.glob('scripts/*.py'),*ROOT.glob('tests/test_*.py'),
        *ROOT.glob('integrations/arena/*.py'),*ROOT.glob('viewer/*')]
    membership={str(path.relative_to(ROOT)) for path in current_paths if path.is_file()}
    check('original_full_source_membership_and_before_after_bytes',set(sources)==membership
        and q['source_sha256']==coordinator['source_sha256']==sources
        and q['sources_unchanged_during_run'] is coordinator['sources_unchanged_during_run'] is True
        and all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in sources.items()))
    modules=sorted(str(path.relative_to(ROOT)) for path in (ROOT/'tests').glob('test_*.py'))
    check('all_current_sorted_test_modules_exactlyonce',admission['module_inventory']==q['module_inventory']==modules
        and [row['module'] for row in q['attempts']]==modules
        and [row['index'] for row in q['attempts']]==list(range(len(modules))))
    baseline_path='reports/software-qualification-170/unittest.log'
    baseline=pin(baseline_path,'7331728fe93b24c9695e4acd5d9340336e6531a10f02988e9498d28b9c9abc35').read_text()
    original_ids=re.findall(r'^\w+ \(([^)]+)\) \.\.\. ',baseline,re.MULTILINE)
    require(len(original_ids)==len(set(original_ids))==1311
        and re.findall(r'^Ran (\d+) tests in ',baseline,re.MULTILINE)==['1311'], 'Original complete1311 ID baseline missing')
    check('actual_original_baseline_receipt_exact1311_unique',admission['baseline']==dict(path=baseline_path,
        sha256=inputs[baseline_path],test_count=1311,test_ids=original_ids))
    old_modules={test_id.split('.')[0] for test_id in original_ids}
    additional_modules=[name for name in modules if Path(name).stem not in old_modules]
    new_ids=[]
    for name in additional_modules:
        tree=ast.parse(pin(name).read_text())
        for cls in tree.body:
            if isinstance(cls,ast.ClassDef):
                for method in cls.body:
                    if isinstance(method,ast.FunctionDef) and method.name.startswith('test'):
                        new_ids.append(Path(name).stem+'.'+cls.name+'.'+method.name)
    check('all234_original_modules_and_all_new_module_files_present',len(old_modules)==234
        and old_modules|{Path(name).stem for name in additional_modules}=={Path(name).stem for name in modules})
    runtime=admission['runtime']
    interpreter=str(ROOT/'.cache/python-stability-001/install/bin/python3.12')
    check('exact_entry_interpreter_and_hidden_CUDA_runtime',runtime['executable']==interpreter
        and runtime['executable_sha256']==hashlib.sha256(pin(interpreter).read_bytes()).hexdigest()
        ==a['runtime_sha256']=='87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82'
        and runtime['environment']['CUDA_VISIBLE_DEVICES']==''
        and runtime['environment']['PYTHONNOUSERSITE']==runtime['environment']['PYTHONDONTWRITEBYTECODE']=='1')
    bootstrap=pin(a['bootstrap_path'],a['bootstrap_sha256'])
    check('exact_software_bootstrap_package_and_selected_environment',
        str(bootstrap)==str(ROOT/'.cache/python-stability-001/bootstrap/sitecustomize.py')
        and a['bootstrap_sha256']=='bbcd1c454bd23e62b9df9ae9d799ead6fe648ad0c90b652b9beb38e4f91edf69'
        and a['package_root']==str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages')
        and a['runtime_metadata']['numpy']=='2.5.1'
        and Path(a['runtime_metadata']['numpy_path']).is_relative_to(Path(a['package_root']))
        and all(a['environment'][k]==runtime['environment'][k] for k in
            ('PYTHONPATH','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','PYTHONNOUSERSITE','PYTHONDONTWRITEBYTECODE')))
    runner_generation=a['runner_generation']
    before,after=[runner_generation[k].rsplit(')',1)[1].split() for k in ('stat_before','stat_after')]
    argv=runner_generation['argv']
    normalized=[str((ROOT/argv[0]).resolve()),*argv[1:-1],str((ROOT/argv[-1]).resolve())]
    check('genuine_actual_runner_generation_and_exact_isolated_S_entry',
        runner_generation['pid']>1 and runner_generation['same_generation'] is True
        and int(before[19])==int(after[19])==runner_generation['start_ticks']
        and int(before[1])==int(after[1])==runner_generation['ppid']
        and before[0] not in ('Z','X','x') and after[0] not in ('Z','X','x')
        and normalized==invocation['command']==[interpreter,'-S',str(runner)]
        and runner_generation['cwd']==invocation['cwd']==str(ROOT))
    cli=str(ROOT/'scripts/qualify_software_isolated_modules_v1.py')
    digest=inputs[str((CAPTURE/'admission.json').relative_to(ROOT))]
    top=[interpreter,'-X','faulthandler',cli,'--output',str(CAPTURE)]
    owned=[interpreter,'-X','faulthandler','-u',cli,'--output',str(CAPTURE),'--coordinator','--admission-sha256',digest]
    life=read(CAPTURE/'worker/owner.json')
    check('clean_exact_original_coordinator_ownership',clean(life) and q['supervision']==life
        and life['command']==owned and life['coordinator_pid']==a['pid'] and a['command']==top)
    for role,pid,ticks,parent,command in (
        ('supervisor',a['pid'],a['supervisor_preterminal']['start_ticks'],a['runner_generation']['pid'],top),
        ('worker',life['owned_pid'],life['owned_start_ticks'],a['pid'],owned)):
        row=a[role+'_preterminal']
        before,after=[row[key].rsplit(')',1)[1].split() for key in ('stat_before','stat_after')]
        check(role+'_genuine_original_host_generation_parent_argv_cwd',row['pid']==pid and row['start_ticks']==ticks
            and int(before[19])==int(after[19])==ticks and int(before[1])==int(after[1])==parent
            and row['ppid']==parent and row['argv']==command and row['cwd']==str(ROOT)
            and row['same_generation'] is True and before[0] not in ('Z','X','x') and after[0] not in ('Z','X','x'))
    all_ids=[]
    generations=[]
    counts=dict(test_count=0,failures=0,errors=0,skipped=0)
    last_end=None
    for index,(name,attempt) in enumerate(zip(modules,q['attempts'])):
        folder=CAPTURE/'modules'/f'{index:04d}-{Path(name).stem}'
        owner=read(folder/'command/owner.json',attempt['owner_sha256'])
        result=read(CAPTURE/attempt['result_path'],attempt['result_sha256'])
        start=read(folder/'worker-start.json')
        inventory=read(CAPTURE/attempt['test_inventory_path'],attempt['test_inventory_sha256'])
        events_path=pin(CAPTURE/attempt['test_events_path'],attempt['test_events_sha256'])
        events=[json.loads(line) for line in events_path.read_text().splitlines()]
        command=[interpreter,'-X','faulthandler','-u',cli,'--output',str(CAPTURE),
            '--module-worker','--module-index',str(index),'--admission-sha256',digest]
        require(clean(owner) and owner['command']==attempt['command']==command
            and owner['coordinator_pid']==life['owned_pid'] and attempt['status']=='passed', 'Unclean or repeated module worker: '+name)
        require(datetime.fromisoformat(life['started_utc'])<=datetime.fromisoformat(owner['started_utc'])
            <=datetime.fromisoformat(owner['finished_utc'])<=datetime.fromisoformat(life['finished_utc']), 'Module lifetime outside exact coordinator')
        require(last_end is None or last_end<=datetime.fromisoformat(owner['started_utc']), 'Module order/overlap differs')
        last_end=datetime.fromisoformat(owner['finished_utc'])
        generation=result['process_generation'];raw=generation['raw_stat'].rsplit(')',1)[1].split()
        require(generation==start['process_generation'] and generation['pid']==owner['owned_pid']
            and generation['start_ticks']==int(raw[19])==owner['owned_start_ticks']
            and int(raw[1])==generation['parent_pid']==owner['coordinator_pid']
            and generation['raw_stat'].split(' ',1)[0]==str(owner['owned_pid'])
            and generation['executable']==interpreter, 'Module raw self generation/runtime not exact')
        generations.append((owner['owned_pid'],owner['owned_start_ticks']))
        ids=result['discovered_test_ids']
        require(result['status']=='passed' and result['qualification_mode']==mode and result['production_scope'] is True
            and result['runtime']==start['runtime']==runtime and result['source_sha256']==start['source_sha256']==sources
            and result['sources_unchanged_during_run'] is True and result['exception'] is None, 'Module source/mode/runtime mismatch')
        require(bool(ids) and len(ids)==len(set(ids)) and all(test_id.startswith(Path(name).stem+'.') for test_id in ids)
            and result['started_test_ids']==result['finished_test_ids']==ids
            and inventory==dict(module=name,test_count=len(ids),test_ids=ids)
            and events==[dict(event=event,test_id=test_id) for test_id in ids for event in ('start','finish')], 'Module IDs/events omitted or reordered')
        require(result['test_count']==len(ids) and all(type(result[key]) is int and result[key]==0
            for key in ('failures','errors','skipped','expected_failures','unexpected_successes')), 'Nonzero or incomplete module outcome')
        for relative,expected in attempt['artifact_sha256'].items():pin(CAPTURE/relative,expected)
        log=pin(folder/'unittest.log').read_text()
        require(log.endswith('\nOK\n') and re.findall(r'^Ran (\d+) tests? in ',log,re.MULTILINE)[-1:]==[str(len(ids))], 'Module raw log not complete')
        all_ids.extend(ids)
        for key in counts:counts[key]+=result[key]
    check('all_fresh_module_generations_distinct_and_completed',len(generations)==len(set(generations))==len(modules)
        and q['expected_module_workers']==q['module_invocations_issued']==q['actual_module_workers_started']
        ==q['completed_module_workers']==len(modules))
    check('all_original1311_IDs_plus_exact_new_AST_methods_once',len(all_ids)==len(set(all_ids))
        and Counter(all_ids)==Counter(original_ids)+Counter(new_ids))
    check('all_top_level_test_counts_and_ID_aggregates_match_raw_modules',q['test_count']==len(all_ids)
        and all(q[key]==value for key,value in counts.items())
        and q['test_ids']==q['finished_test_ids']==q['verified_complete_module_test_ids']==all_ids
        and q['observed_test_starts']==q['observed_test_finishes']==q['completed_test_count']==len(all_ids)
        and q['test_id_coverage']['baseline_missing_test_ids']==[]
        and q['test_id_coverage']['baseline_test_count']==1311
        and Counter(q['test_id_coverage']['additional_test_ids'])==Counter(new_ids)
        and q['infrastructure_errors']==q['unittest_errors']==0)
    progress=read(CAPTURE/'module-progress.json')
    module_events=[json.loads(line) for line in pin(CAPTURE/'module-events.jsonl').read_text().splitlines()]
    check('exact_once_issued_and_passed_module_journal_no_retry',len(module_events)==2*len(modules)
        and all(module_events[2*i]['status']=='issued' and module_events[2*i+1]['status']=='passed'
            and module_events[2*i]['index']==module_events[2*i+1]['index']==i
            and module_events[2*i]['module']==module_events[2*i+1]['module']==name for i,name in enumerate(modules))
        and progress['status']=='passed' and progress['attempts']==q['attempts'])
    details=dict(source_count=len(sources),module_count=len(modules),test_count=len(all_ids),baseline_test_count=1311,
        new_test_count=len(new_ids),new_test_module_paths=additional_modules)
    check('runner_original_failure_records_and_scope_preserved',all(a[key] is False for key in
        ('installed_runtime_modified','queued_jobs_modified','root_cause_identified','repair_established'))
        and read('reports/software-qualification-170/qualification.json')['status']=='failed'
        and read('reports/software-qualification-171/qualification.json')['status']=='failed')
    for name in ('reports/python-runtime-full-assessment-011/run.py',
        'reports/python-runtime-full-assessment-011/launch-invocation.json',
        'reports/python-module-isolation-independent-source-review-002/review.json',
        'reports/software-module-qualification-preflight-003/assessment.json'):
        pin(name)
    for name,digest in list(inputs.items()):pin(name,digest)
    check('all_evaluation_input_bytes_unchanged',True)
except (OSError,ValueError,KeyError,TypeError,IndexError) as exc:
    error=repr(exc)
    check('complete_module_isolated_full_suite_required',False)

passed=error is None and bool(checks) and all(row['passed'] for row in checks)
report=dict(schema_version='python-runtime-independent-module-isolated-review-11',status='passed' if passed else 'failed',
    reviewed_utc=datetime.now(timezone.utc).isoformat(),qualification_mode='fresh_process_per_test_module_v1',
    checks=checks,check_count=len(checks),error=error,input_sha256=inputs,**details,
    full_module_isolated_software_qualified=passed,long_lived_runtime_stability_established=False,
    original_runtime_repaired=False,root_cause_identified=False,scientific_qualification=False,physical_qualification=False,
    production_tests_or_SDK_calls_by_evaluator=0,
    launch_metadata_admissible=launch_metadata_admissible,
    launch_metadata_limitation='The reports-only prelaunch formatter failed on an approval field name; its exact stderr and record remain retained. The launch-invocation receipt is explicitly retrospective and is not used as prelaunch proof. Admissibility instead requires genuine prior root source approval plus prior exact runner-review timestamps/SHAs, the actual runner generation/command, and the qualifier source snapshot captured before module execution. The suite was invoked once under the explicit prior root GO.',
    reviewer_disclosure='Evaluator authored the qualifier. Parent and separate native reviewer independently cross-reviewed held code; this evaluator independently recomputes all actual retained artifacts/IDs without importing its helper or rerunning tests.',
    scope='Exact-source/runtime full software regression in fresh processes per module. Earlier170/171 failures remain failed; no long-lived interpreter repair or causal/scientific/physics qualification.')
pin(__file__)
with (OUT/'review.json').open('x') as stream:stream.write(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(status=report['status'],check_count=len(checks),error=error,**details,
    failed=[row['name'] for row in checks if not row['passed']])))
