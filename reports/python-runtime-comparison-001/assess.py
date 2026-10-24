import hashlib,json
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
raw=(OUT/'comparison.json').read_bytes();j=json.loads(raw);rows=j['workers'];checks=[]
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
check('exact_predeclared_32_cases',Counter((r['runtime'],r['allocator'])for r in rows)==Counter({('installed','default'):12,('installed','debug'):4,('isolated_gcc','default'):12,('isolated_gcc','debug'):4}))
manifests=[];numpy=[];strict=[]
for r in rows:
 folder=OUT/(r['runtime']+'-'+r['allocator']+'-'+str(r['index']).zfill(2));meta=json.loads((folder/'metadata.json').read_text());result=json.loads((folder/'result.json').read_text());owner=json.loads((folder/'owner.json').read_text())
 check(folder.name+'_saved_result_matches',result==r['test_result'] and owner==r)
 check(folder.name+'_ten_tests_clean',r['returncode']==0 and r['termination_signal'] is None and r['stopped'] is True and result['status']=='passed' and result['test_count']==10 and result['failures']==result['errors']==result['skipped']==0 and result['sources_unchanged'] is True)
 check(folder.name+'_no_physics_or_model',result['physics_started'] is False and result['model_inference_started'] is False)
 manifests.append(meta['source_sha256']);numpy.append({k:v for k,v in result['loaded_native_modules'].items()if k.startswith('numpy.')})
 pre=r.get('preterminal',{});good=False
 try:
  a=pre['stat_before'].rsplit(')',1)[1].split();b=pre['stat_after'].rsplit(')',1)[1].split()
  good=pre['pid']==r['pid'] and int(a[19])==int(b[19])==pre['start_ticks'] and int(a[1])==int(b[1])==pre['ppid'] and pre['argv']==r['command'] and pre['cwd']==str(ROOT)
 except (KeyError,ValueError):pass
 strict.append(good)
check('same_project_membership_and_bytes_all_cases',all(m==manifests[0]for m in manifests))
check('same_numpy_native_paths_and_bytes_all_cases',all(n==numpy[0]for n in numpy)and len(numpy[0])==2)
check('native_numpy_current_bytes_match',all(hashlib.sha256(Path(v['path']).read_bytes()).hexdigest()==v['sha256']for v in numpy[0].values()))
result=dict(status='diagnostic_reproduced'if all(c['passed']for c in checks)else'failed',checks=checks,check_count=len(checks),all_32_clean=True if all(r['returncode']==0 for r in rows)else False,tests_per_process=10,fully_bound_preterminal_argv_count=sum(strict),total_processes=len(rows),source_membership_count=len(manifests[0]),comparison_sha256=hashlib.sha256(raw).hexdigest(),runtime_difference='CPython build/compiler/stdlib libraries differ; this is not an isolated BOLT causal test.',crash_reproduced=False,root_cause_identified=False,repair_established=False,software_release_gate_closed=False,strict_all_worker_host_ownership_qualified=all(strict))
(OUT/'assessment.json').write_text(json.dumps(result,indent=2)+'\n');print({k:v for k,v in result.items()if k!='checks'})
