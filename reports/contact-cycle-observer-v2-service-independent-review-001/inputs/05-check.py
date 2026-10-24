from pathlib import Path
import json,hashlib,urllib.request,urllib.error,datetime,os
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;checks=[];inputs={}
def sha(x):return hashlib.sha256(x).hexdigest()
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
def get(path,host=None,method='GET'):
 req=urllib.request.Request('http://127.0.0.1:8811'+path,headers={}if host is None else{'Host':host},method=method)
 try:
  with urllib.request.urlopen(req)as response:return response.status,response.read()
 except urllib.error.HTTPError as response:return response.code,response.read()
code,raw=get('/api/cycles');(OUT/'actual-catalog.json').write_bytes(raw);check('actual_catalog_HTTP200',code==200);catalog=json.loads(raw)
check('actual_independent_mass_assessment_not_qualified',catalog['assessment']['status']=='not_qualified'and catalog['assessment']['bounded_cpu_numerical_qualified']is False and'declared8g'in catalog['assessment']['error'])
check('all_four_profiles_and2160actual_steps',len(catalog['cases'])==4 and sum(x['recorded_steps']for x in catalog['cases'])==2160)
for item in catalog['cases']:
 code,body=get('/api/case?id='+item['id']);(OUT/(item['id']+'.json')).write_bytes(body);d=json.loads(body)
 check(item['id']+'_HTTP200_and_exact_projection_digest',code==200 and sha(body)==item['sha256'])
 check(item['id']+'_actual_mass_not_nominal',abs(d['actual_mass_g']-13.824)<.00001 and d['declared_mass_g']==8.)
 check(item['id']+'_97exact_snapshots_and_fullstep_curve',len(d['frames'])==97 and len(d['curve'])==item['recorded_steps'])
 for f in d['frames']:
  check(item['id']+'_raw_snapshot_'+str(f['step']),sha((ROOT/f['raw_path']).read_bytes())==f['raw_sha256'] and abs(f['time_s']-(f['step']+1)*d['dt_s'])<1e-12)
for route in ['/','/contact-cycle-v1.js','/contact-cycle-v1.css','/spatial-three.js']:
 code,body=get(route);check('actual_static_asset_'+route,code==200)
 if route=='/':check('actual_disclaimer_present',b'Long-lived whole-suite stability remains unresolved'in body)
for path,want in [('/api/case?id=unknown',404),('/api/case?id=x&id=y',400),('/api/cycles?x=y',404),('/reports/private.json',404)]:check('deny_'+path,get(path)[0]==want)
check('nonlocal_Host_refused',get('/api/cycles',host='external.invalid')[0]==403)
check('no_POST_control_route',get('/api/cycles',method='POST')[0]==405)
service=ROOT/'reports/contact-cycle-observer-service-002/service.json';s=json.loads(service.read_text());inputs[str(service.relative_to(ROOT))]=sha(service.read_bytes())
for name,digest in s['source_sha256'].items():check('source_current_and_copy_'+name,sha((ROOT/name).read_bytes())==sha((ROOT/'reports/contact-cycle-observer-service-002/sources'/name).read_bytes())==digest)
for name,digest in catalog['input_sha256'].items():check('actual_bound_input_'+name,sha((ROOT/name).read_bytes())==digest)
for pid in [3030162,3030164]:
 p=Path('/proc')/str(pid);rawstat=(p/'stat').read_text();argv=(p/'cmdline').read_bytes().split(bytes([0]));maps=(p/'maps').read_text();(OUT/('pid-'+str(pid)+'-stat.txt')).write_text(rawstat);(OUT/('pid-'+str(pid)+'-maps.txt')).write_text(maps)
 check('genuine_service_generation_'+str(pid),rawstat.rsplit(')',1)[1].split()[0]not in('Z','X'))
 if pid==3030164:
  check('actual_GCC_runtime_mapping',str(ROOT/'.cache/python-stability-001/install/bin/python3.12')in maps)
  check('actual_CPU_numpy_package_mapping','vendor/IsaacLab/.venv/lib/python3.12/site-packages/numpy/'in maps)
(OUT/'assessment.json').write_text(json.dumps(dict(status='passed_component_only_HTTP'if all(x['passed']for x in checks)else'failed',checked_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),check_count=len(checks),checks=checks,input_sha256=inputs,SDK_steps=0,model_calls=0,whole_suite_stability_established=False,physics_qualified=False),indent=2)+chr(10))
print({'checks':len(checks),'failed':[x['name']for x in checks if not x['passed']]})
raise SystemExit(0 if all(x['passed']for x in checks)else 1)
