from pathlib import Path
import hashlib,json,os,re
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
checks=[];inputs={}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def read(name):
 raw=(ROOT/name).read_bytes();inputs[name]=sha(raw);return raw
def load(name):return json.loads(read(name))
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def check(name,value,**facts):checks.append(dict(name=name,passed=bool(value),**facts))
base='reports/synthetic-xrd-benchmark-hardening-validation-002';q=load(base+'/validation/qualification.json')
plan=load('reports/synthetic-xrd-benchmark-hardening-002/plan.json');terminal=load(base+'/terminal-closure.json');live=load(base+'/actual-preoperation-host.json');inv=load(base+'/actual-invocation.json');owner=load(base+'/command/owner.json');ready=load(base+'/validation/ready.json')
pins=load(base+'/validation/input-sha256.json');expected={**plan['source_sha256'],**plan['frozen_input_sha256']}
expected['reports/synthetic-xrd-benchmark-hardening-002/plan.json']=inputs['reports/synthetic-xrd-benchmark-hardening-002/plan.json']
check('all mandatory planned raw/source inputs retained',all(pins.get(k)==v for k,v in expected.items()))
for name,digest in pins.items():
 original=read(name);copy=read(base+'/validation/frozen/'+name)
 check('original+frozen exact '+name,sha(original)==sha(copy)==digest)
check('actual26tests and5numeric-integrity checks pass',q['status']=='qualified_exact_saved_synthetic_receipt_replay' and q['actual_tests']==26 and len(q['checks'])==5 and all(c['passed']is True for c in q['checks']))
text=read(base+'/validation/unittest.log').decode();ids=re.findall(r'\(test_strict_replay\.(StrictReplayTests\.test_[A-Za-z0-9_]+)\) \.\.\. ok',text)
check('all exact26distinct unittest IDs no omission/error/skip',len(ids)==len(set(ids))==26 and sorted(ids)==sorted(plan['test_ids']) and 'Ran 26 tests' in text and '\nOK\n' in text and ' ... skipped' not in text)
check('exact8 output trajectory records',len(q['original_trajectories'])==8 and {(r['case_index'],r['policy']) for r in q['original_trajectories']}=={(i,p)for i in range(4)for p in ('nominal','reference_and_reacquisition')})
biased=0;decisions=0
for i,row in enumerate(plan['trajectories']):
 saved=load(base+f'/validation/trajectory-{i:03d}.json');trace=load(row['public_trace']);original=load(row['evaluator_bundle']);r=saved['replay']
 check(f'trajectory{i} exact saved identity/complete flag',saved['source']==row and r['status']=='qualified_exact_typed_receipt_replay' and r['complete_canonical_receipts_and_states_equal']is True and r['decisions_compared']==len(trace) and len(r['comparisons'])==len(trace) and r['original_trace_sha256']==sha(canonical(trace)))
 for index,(comp,entry) in enumerate(zip(r['comparisons'],trace)):
  check(f'trajectory{i} canonical recorded command/receipt{index}',comp['decision']==index and comp['command_sha256']==sha(canonical(entry['command'])) and comp['receipt_sha256']==sha(canonical(entry['receipt'])) and comp['accepted']==entry['receipt']['accepted'] and comp['effect']==entry['receipt']['effect'])
 check(f'trajectory{i} exact original independent numeric score preserved',canonical(r['numeric_score'])==canonical(original['score']) and q['original_trajectories'][i]['numeric_score']==original['score'])
 check(f'trajectory{i} audit creates no experimental/model claim',all(r[k]==0 for k in ('new_agent_observations','new_experimental_acquisitions','new_independent_preparations')) and all(r[k]is False for k in ('actual_model_wire_qualified','scientific_accuracy_inferred_from_replay_pass','empirical_validation','uncertainty_coverage_qualified')) and r['replayed_saved_acquisitions']==sum(e['receipt']['effect']=='new_acquisition'for e in trace))
 biased+=original['score']['accepted_biased_fraction'];decisions+=len(trace)
check('two original false acceptances remain false',biased==2==plan['original_biased_acceptance_count'])
check('aggregate zero new observations and scope preserved',all(q[k]==0 for k in ('new_agent_observations','new_experimental_acquisitions','new_independent_preparations','model_calls','SDK_steps')) and q['actual_model_wire_qualified']is False and q['scientific_success_inferred_from_execution_integrity']is False and q['empirical_validation']is False and q['GPU_used']is False)
manifest=load(plan['installed_stack_manifest']);bad=[]
for name,digest in manifest['file_sha256'].items():
 if sha((ROOT/name).read_bytes())!=digest:bad.append(name)
site=ROOT/'.cache/diffraction-physics-001/venv/lib/python3.12/site-packages'
membership=sorted(str(p.relative_to(ROOT))for p in site.rglob('*')if p.is_file()and p.suffix!='.pyc'and '__pycache__'not in p.parts)
check('all actual11639 installed files current and membership exact',not bad and membership==manifest['site_membership'],files=len(manifest['file_sha256']),mismatches=bad)
check('actual before/after installed stack reports exact',q['installed_stack_before']==q['installed_stack_after'] and q['installed_stack_before']['manifest_sha256']==plan['installed_stack_manifest_sha256'] and q['installed_stack_before']['current_membership_and_bytes_equal']is True)
check('actual owned terminal clean/no interruption',terminal['status']=='passed' and terminal['actual_popen_returncode']==0 and owner==terminal['owner'] and owner['status']=='exited'and owner['returncode']==0 and owner['stopped']is True and not any(owner.get(k)for k in ('termination_signal','forced_kill','interruption_signal')))
check('actual invocation once-command matches live owner',inv['automatic_retries_allowed']is False and live['supervisor']['argv']==inv['command'] and live['child']['argv']==owner['command'] and live['child']['ppid']==live['supervisor']['pid']==owner['coordinator_pid'] and live['child']['pid']==owner['owned_pid'] and live['child']['start_ticks']==owner['owned_start_ticks'])
for role in ('supervisor','child'):
 observed=live[role];a=observed['raw_stat_before'].rsplit(')',1)[1].split();b=observed['raw_stat_after'].rsplit(')',1)[1].split()
 check('retained genuine live '+role,a[0]not in ('Z','X') and b[0]not in ('Z','X') and int(a[19])==int(b[19])==observed['start_ticks'] and observed['cwd']==str(ROOT) and observed['executable_sha256']==plan['runtime_sha256'])
check('ready bound to actual live child before scientific work',ready['pid']==owner['owned_pid'] and ready['start_ticks']==owner['owned_start_ticks'] and sha(read(base+'/validation/ready.json'))==live['ready_sha256'] and live['owner']['status']=='running' and live['owner']['owned_pid']==owner['owned_pid'])
post={'utc':datetime.now(timezone.utc).isoformat(),'observer_pid':os.getpid(),'generations':[]}
for role in ('supervisor','child'):
 observed=live[role];path=Path('/proc')/str(observed['pid'])/'stat'
 try:raw=path.read_text();fields=raw.rsplit(')',1)[1].split();alive=int(fields[19])==observed['start_ticks'] and fields[0]not in('Z','X')
 except FileNotFoundError:raw=None;alive=False
 post['generations'].append({'role':role,'pid':observed['pid'],'original_start_ticks':observed['start_ticks'],'current_raw_stat':raw,'original_generation_alive':alive})
 check('fresh genuine original generation inactive '+role,not alive)
(OUT/'postterminal-host.json').write_text(json.dumps(post,indent=2)+'\n')
check('all independent readset bytes stable at finish',all(sha((ROOT/n).read_bytes())==v for n,v in inputs.items()))
result={'schema_version':'synthetic-xrd-hardening-independent-result-review-2','status':'passed'if all(c['passed']for c in checks)else'failed','checks':checks,'input_sha256':inputs,'actual_tests_verified':26,'original_trajectories_verified':8,'canonical_recorded_decisions_verified':decisions,'original_false_acceptances_preserved':biased,
 'replays_or_fits_by_this_review':0,'scientific_imports_by_this_review':[],'model_calls':0,'SDK_steps':0,'new_observations':0,
 'scope':'Retained outcome/hash/source/package/runtime/actual owner review only; no independent scientific refit or re-execution. Original replay qualifies typed execution integrity, not actual model authorship or scientific success.'}
(OUT/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'checks':len(checks),'inputs':len(inputs),'decisions':decisions,'failed':[c['name']for c in checks if not c['passed']]}))
