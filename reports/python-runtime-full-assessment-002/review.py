import hashlib,json
from datetime import datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
checks=[];hashes={}
def load(path):
 raw=path.read_bytes();hashes[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
a=load(OUT/'assessment.json');q=load(ROOT/'reports/software-qualification-165/qualification.json');source=load(ROOT/'reports/software-qualification-165/source-snapshot.json');owner=load(ROOT/'reports/software-qualification-165/worker/owner.json');build=load(ROOT/'reports/python-stability-build-003/build.json');old=load(ROOT/'reports/software-qualification-164/source-snapshot.json')
check('recorded_fullsuite_snapshot_agrees_and_previous_admitted_bytes_unchanged',q['status']=='passed' and q['test_count']==1204 and q['failures']==q['errors']==q['skipped']==0 and q['sources_unchanged_during_run']is True and q['source_sha256']==source and set(old)<set(source) and all(source[k]==v for k,v in old.items()))
check('exact_snapshot_filehash',a['source_snapshot_sha256']==hashes['reports/software-qualification-165/source-snapshot.json'])
check('root_assessment_matches_original_result',a['software_result']=={k:v for k,v in q.items()if k not in('source_sha256','supervision')}and a['isolated_runtime_suite_passed']is True)
check('qualifier_owner_is_original_saved_owner',q['supervision']==owner)
check('clean_actor_and_root_lifetimes',a['status']==owner['status']=='exited' and type(a['returncode'])is type(owner['returncode'])is int and a['returncode']==owner['returncode']==0 and a['stopped']is owner['stopped']is True and a['termination_signal']is owner['termination_signal']is None and owner.get('interruption_signal')is None and not owner.get('forced_kill'))
for role,command,pid,parent,ticks in [('supervisor',a['command'],a['pid'],None,None),('worker',owner['command'],owner['owned_pid'],a['pid'],owner['owned_start_ticks'])]:
 s=a[role+'_preterminal'];before=s['stat_before'].rsplit(')',1)[1].split();after=s['stat_after'].rsplit(')',1)[1].split()
 check(role+'_actual_generation_argv_and_cwd',s['pid']==pid and s['same_generation']is True and s['argv']==command and s['cwd']==str(ROOT)and s['start_ticks']==int(before[19])==int(after[19])and before[0]not in('Z','X','x')and after[0]not in('Z','X','x')and (ticks is None or s['start_ticks']==ticks)and(parent is None or s['ppid']==int(before[1])==int(after[1])==parent))
check('worker_is_exact_child_of_qualified_supervisor',owner['coordinator_pid']==a['pid']and owner['command']==[a['command'][0],'-X','faulthandler',str(ROOT/'scripts/qualify_software.py'),'--worker','--output',str(ROOT/'reports/software-qualification-165')])
check('qualifier_lifetime_within_root_record',a['started_unix']<=datetime.fromisoformat(owner['started_utc']).timestamp()<=datetime.fromisoformat(owner['finished_utc']).timestamp()<=a['finished_unix'])
check('build_succeeded_with_declared_signed_same_version_source',build['build_succeeded']is True and build['source_tarball_sha256']=='5c8462af5790baf43a321a1559dbe0db06d1be4300fb85fb53c40060668e548a'and build['verified_gpg_primary_fingerprint']=='7169605F62C751356D054A26A821E680E5FA6305')
check('actual_runtime_bytes_match_build_and_assessment',hashlib.sha256(Path(a['command'][0]).read_bytes()).hexdigest()==a['runtime_sha256']==build['built_interpreter_sha256'])
check('actual_bootstrap_bytes_and_retained_copy_match',hashlib.sha256((ROOT/a['bootstrap_path']).read_bytes()).hexdigest()==a['bootstrap_sha256']==hashlib.sha256((OUT/'bootstrap/sitecustomize.py').read_bytes()).hexdigest())
check('role_environment_is_explicit_cpu_existing_packages',a['environment']=={'PYTHONPATH':str(ROOT/'.cache/python-stability-001/bootstrap')+':'+str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'),'CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'})
check('not_a_claim_of_original_runtime_repair',a['root_cause_identified']is False and a['repair_established']is False and a['installed_runtime_modified']is False and a['queued_jobs_modified']is False)
for name,expected in source.items():
 check('current_admitted_bytes:'+name,hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==expected)
result=dict(status='passed'if all(c['passed']for c in checks)else'failed',checks=checks,check_count=len(checks),input_sha256=hashes,scope='Separate recorded-result/source/runtime/host-generation consistency assessment; not a new software execution, repair, scientific or physics qualification.',original_runtime_repaired=False,physical_qualification=False,scientific_qualification=False)
(OUT/'review.json').write_text(json.dumps(result,indent=2)+'\n');print({k:result[k]for k in('status','check_count','scope')})
