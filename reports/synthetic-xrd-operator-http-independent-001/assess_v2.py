from pathlib import Path
import hashlib,http.client,json,os,time
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
checks=[];inputs={};requests=[]
def sha(raw):return hashlib.sha256(raw).hexdigest()
def load(name):
 p=ROOT/name;raw=p.read_bytes();inputs[name]=sha(raw);return json.loads(raw)
def check(name,condition,**facts):checks.append(dict(name=name,passed=bool(condition),**facts))
def host(pid):
 p=Path('/proc')/str(pid);before=(p/'stat').read_text();fields=before.rsplit(')',1)[1].split()
 value={'pid':pid,'raw_stat_before':before,'start_ticks':int(fields[19]),'state':fields[0],'ppid':int(fields[1]),
  'cmdline':(p/'cmdline').read_bytes().decode().split('\0')[:-1],'cwd':str((p/'cwd').resolve()),'exe':str((p/'exe').resolve()),'maps':(p/'maps').read_text()}
 env=(p/'environ').read_bytes().decode().split('\0');value['selected_environment']={k:v for row in env if '='in row for k,v in [row.split('=',1)] if k in ('CUDA_VISIBLE_DEVICES','PYTHONPATH','PYTHONHOME','LD_PRELOAD','AUTOLAB_OWNED_COMMAND_PARENT_PID')}
 value['raw_stat_after']=(p/'stat').read_text();value['same_generation_during_observation']=value['raw_stat_after'].rsplit(')',1)[1].split()[19]==str(value['start_ticks'])
 return value
def request(path,method='GET',hosts=('127.0.0.1:8813',)):
 c=http.client.HTTPConnection('127.0.0.1',8813,timeout=10);c.putrequest(method,path,skip_host=True,skip_accept_encoding=True)
 for h in hosts:c.putheader('Host',h)
 c.endheaders();r=c.getresponse();raw=r.read();headers=dict(r.getheaders());c.close()
 index=len(requests);name=f'responses/{index:03d}.bin';p=OUT/name;p.parent.mkdir(exist_ok=True);p.write_bytes(raw)
 row={'path':path,'method':method,'hosts':list(hosts),'status':r.status,'sha256':sha(raw),'bytes':len(raw),'headers':headers,'body_artifact':name};requests.append(row)
 return r.status,raw
service=load('reports/synthetic-xrd-operator-service-preparation-001/service.json')
launch=load('reports/development-owned-qualification-149/launch.json');owner=load('reports/development-owned-qualification-149/command/owner.json')
bundle=ROOT/'reports/synthetic-xrd-operator-export-001/bundle';manifest=load('reports/synthetic-xrd-operator-export-001/bundle/manifest.json')
pre={'utc':datetime.now(timezone.utc).isoformat(),'observer_pid':os.getpid(),'supervisor':host(service['supervisor_pid']),'child':host(service['child_pid'])}
(OUT/'preterminal-live-host.json').write_text(json.dumps(pre,indent=2)+'\n')
check('exact current supervisor generation/command/cwd',pre['supervisor']['start_ticks']==launch['jobs'][0]['start_ticks'] and pre['supervisor']['cmdline']==launch['jobs'][0]['command'] and pre['supervisor']['cwd']==str(ROOT) and pre['supervisor']['same_generation_during_observation'])
check('actual child generation/parent/command/cwd',pre['child']['start_ticks']==owner['owned_start_ticks'] and pre['child']['ppid']==service['supervisor_pid'] and pre['child']['cmdline']==owner['command'] and pre['child']['cwd']==str(ROOT) and pre['child']['same_generation_during_observation'])
for name,digest in service['source_and_input_sha256'].items():
 raw=(ROOT/name).read_bytes();inputs[name]=sha(raw);check('current service source/input '+name,sha(raw)==digest)
expected={'index.html','app.css','app.js','data.json','evidence/independent-review-summary.json'}|{f'evidence/case-{i}-{p}-public.json'for i in range(4)for p in ('nominal','reference_and_reacquisition')}
check('exact public-only manifest aliases',set(manifest['files'])==expected and manifest['private_source_files_published']is False)
served={}
for name,digest in {**manifest['files'],'manifest.json':inputs['reports/synthetic-xrd-operator-export-001/bundle/manifest.json']}.items():
 status,raw=request('/'+name);served[name]=raw
 check('actual HTTP exact manifest body '+name,status==200 and sha(raw)==digest and raw==(bundle/name).read_bytes())
status,raw=request('/',hosts=('localhost:8813',));check('actual localhost Host index',status==200 and sha(raw)==manifest['files']['index.html'])
for hosts in ((),('evil.example:8813',),('localhost',),('localhost:8814',),('127.1:8813',),('localhost:8813','localhost:8813')):
 status,raw=request('/data.json',hosts=hosts);check('invalid Host rejected '+repr(hosts),status==404)
for path in ('http://evil.example/data.json','/data.json?path=private','/%2e%2e/manifest.json','/../private.json',
 '/evidence/case-1-nominal-evaluator-only.json','/reports/synthetic-xrd-benchmark-validation-001/validation/case-001/nominal-evaluator-only.json','/api/evidence?path=private'):
 status,raw=request(path);check('private/absolute/query/traversal route rejected '+path,status==404)
status,raw=request('/data.json',method='POST');check('actual POST405',status==405)
view=json.loads(served['data.json']);review=load('reports/synthetic-xrd-benchmark-independent-result-review-001/review.json')
check('operator-only scope fixed',view['scope']['both_policies_scripted']is True and view['scope']['actual_model_calls']==0 and view['scope']['empirical_validation']is False and view['scope']['confidence_interval_coverage_qualified']is False and len(view['cases'])==4)
allbins=0
for i,case in enumerate(view['cases']):
 rc=review['cases'][i];check(f'case{i} postepisode truth separate',case['post_episode_evaluator']['human_only']is True and case['post_episode_evaluator']['never_agent_input']is True and case['post_episode_evaluator']['construction_anatase_mass_fraction']==rc['true_anatase_fraction'])
 for policy,m in case['methods'].items():
  original_name=f'reports/synthetic-xrd-benchmark-validation-001/validation/case-{i:03d}/{policy}-public.json';original=load(original_name)
  raw_original=(ROOT/original_name).read_bytes();check(f'case{i}{policy} actual public source alias',served[m['source']['href']]==raw_original and m['source']['sha256']==sha(raw_original)==review['input_sha256'][original_name])
  scans=[r['receipt']['observation']for r in original if r['command']['action']=='acquire'];reports=[r['command']['anatase_mass_fraction']for r in original if r['command']['action']=='report_fraction']
  check(f'case{i}{policy} report from actual command',len(reports)==1 and m['reported_fraction']==reports[0])
  check(f'case{i}{policy} complete scan count',len(scans)==len(m['scans'])==m['scan_count'])
  for a,b in zip(scans,m['scans']):
   allbins+=len(a['counts']);check(f'case{i}{policy}{a["id"]} full edges/counts/settings',all(a[k]==b[k]for k in ('id','specimen','window','exposure','edges_degree','counts')) and b['total_counts']==sum(a['counts']) and b['bins']==len(a['counts']))
  elapsed=0
  check(f'case{i}{policy} exact timeline length',len(m['timeline'])==len(original))
  for row,orig in zip(m['timeline'],original):
   cost=orig['receipt']['time_cost_ticks'];ok=row['action']==orig['command']['action'] and row['start_tick']==elapsed and row['end_tick']==elapsed+cost and row['time_cost_ticks']==cost
   if row['action']=='analyze':ok=ok and row['mode']==orig['command']['mode'] and row['anatase_mass_fraction']==orig['receipt']['analysis']['estimate']['anatase_mass_fraction']
   elapsed+=cost;check(f'case{i}{policy} timeline step{row["index"]}',ok)
  check(f'case{i}{policy} recorded costs467or7267',m['time_ticks']==elapsed== (467 if policy=='nominal' else 7267) and m['synthetic_seconds']==elapsed*.05)
  score=rc['nominal'if policy=='nominal'else'joint_reference_and_reacquisition'];check(f'case{i}{policy} evaluator fields exact separate',m['post_episode_evaluator']['never_agent_input']is True and m['post_episode_evaluator']['human_only']is True and m['post_episode_evaluator']['accurate']==score['accurate'] and m['post_episode_evaluator']['absolute_fraction_error']==score['absolute_error'])
text=served['data.json'].decode();check('projection excludes seeds/latent nuisance/private artifact paths',not any(token in text for token in ('"seed"','"truth"','expected_means','actual_nuisance','evaluator-only.json','cases-proposed-evaluator-only')))
post={'utc':datetime.now(timezone.utc).isoformat(),'observer_pid':os.getpid(),'supervisor':host(service['supervisor_pid']),'child':host(service['child_pid'])}
(OUT/'postrequests-live-host.json').write_text(json.dumps(post,indent=2)+'\n')
check('service original generations remain live unmodified',all(post[k]['start_ticks']==pre[k]['start_ticks'] and post[k]['cmdline']==pre[k]['cmdline'] and post[k]['same_generation_during_observation']for k in ('supervisor','child')))
check('all reviewed current input bytes unchanged',all(sha((ROOT/name).read_bytes())==digest for name,digest in inputs.items()))
(OUT/'requests.json').write_text(json.dumps(requests,indent=2)+'\n')
result={'status':'passed'if all(c['passed']for c in checks)else'failed','checks':checks,'requests':len(requests),'full_scan_bins_rechecked':allbins,
 'source_and_input_sha256':inputs,'service_url':'http://127.0.0.1:8813/','actual_model_calls':0,'new_acquisitions':0,'SDK_steps':0,'service_restarted':False,'scope':'Readonly HTTP/raw-record/provenance/genuine-live-generation assessment; browser and science qualification separate.'}
(OUT/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'status':result['status'],'checks':len(checks),'requests':len(requests),'full_scan_bins':allbins,'failed':[c['name']for c in checks if not c['passed']]}))
