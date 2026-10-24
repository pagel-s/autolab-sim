"""Fresh continuation of retained preinstall metadata-serialization failure. Reuses exact official metadata and wheels; no dependency re-resolution or solver calls."""
from pathlib import Path
from datetime import datetime, timezone
import email.parser, hashlib, json, os, re, subprocess, sys, time, urllib.parse, urllib.request, zipfile
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
NEW=ROOT/'.cache/diffraction-physics-001'
BASE=ROOT/'.cache/python-stability-001/install/bin/python3.12'
ENV=NEW/'venv'
RECORDS=[]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(name,value):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,indent=2)+'\n')
def generation(pid):
 try:
  raw=Path(f'/proc/{pid}/stat').read_text();tail=raw[raw.rindex(')')+2:].split()
  return {'pid':pid,'ppid':int(tail[1]),'start_ticks':int(tail[19]),'raw':raw}
 except (FileNotFoundError,ProcessLookupError):return {'pid':pid,'already_exited_before_observation':True}
def run(label,argv,env):
 record={'label':label,'argv':[str(x)for x in argv],'started_utc':datetime.now(timezone.utc).isoformat()}
 with(OUT/(label+'.stdout')).open('wb')as stdout,(OUT/(label+'.stderr')).open('wb')as stderr:
  worker=subprocess.Popen(record['argv'],cwd=ROOT,env=env,stdout=stdout,stderr=stderr)
  record['observed_generation']=generation(worker.pid)
  try:record['returncode']=worker.wait(timeout=900)
  except subprocess.TimeoutExpired:
   worker.terminate();record['timeout_terminate_owned_child']=True;record['returncode']=worker.wait(timeout=30)
 record['finished_utc']=datetime.now(timezone.utc).isoformat();RECORDS.append(record);save('commands.json',RECORDS)
 if record['returncode']!=0:raise RuntimeError(f'{label} failed; exact logs retained')
 return (OUT/(label+'.stdout')).read_text()
def fetch_json(url,name):
 request=urllib.request.Request(url,headers={'User-Agent':'AutoLab-diffraction-runtime-source-verification/1'})
 with urllib.request.urlopen(request,timeout=60)as response:
  final=response.geturl();raw=response.read(20_000_001)
 if len(raw)>20_000_000 or urllib.parse.urlsplit(final).hostname!='pypi.org':raise ValueError('Unexpected registry metadata origin/size')
 p=OUT/'registry'/name;p.parent.mkdir(exist_ok=True);p.write_bytes(raw)
 return json.loads(raw),{'url':url,'final_url':final,'retained':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest()}
def download_source(url,expected,dest):
 if urllib.parse.urlsplit(url).hostname!='files.pythonhosted.org':raise ValueError('Nonofficial source artifact host')
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'AutoLab-source-provenance/1'}),timeout=60)as response:
  raw=response.read(30_000_001)
 if len(raw)>30_000_000 or hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('Source archive hash/size mismatch')
 dest.parent.mkdir(exist_ok=True);dest.write_bytes(raw)
 return {'url':url,'retained':str(dest.relative_to(ROOT)),'sha256':expected,'bytes':len(raw),'executed_or_built':False}

def main():
 prior=ROOT/'reports/diffraction-physics-runtime-001'
 failure=json.loads((prior/'preparation-failure.json').read_text())
 if not NEW.is_dir() or not (ENV/'bin/python').is_file() or failure.get('error') != "FileExistsError(17, 'File exists')":raise ValueError('Only the exact retained preinstall license-extraction failure is continuable')
 save('continuation-inputs.json',{str(p.relative_to(ROOT)):sha(p)for p in [prior/'prepare.py',prior/'preparation-failure.json',prior/'commands.json',prior/'top-level-primary-package-metadata.json',prior/'registry/gemmi-latest.json',prior/'registry/pymatgen-latest.json']})
 second=ROOT/'reports/diffraction-physics-runtime-002';save('second-preinstall-failure-preserved.json',{str(p.relative_to(ROOT)):sha(p)for p in [second/'prepare-continuation.py',second/'preparation-failure.json',second/'command/owner.json']})
 critical=[BASE,ROOT/'.cache/python-stability-001/bootstrap/sitecustomize.py',ROOT/'vendor/IsaacLab/.venv/pyvenv.cfg',ROOT/'vendor/IsaacLab-Arena/.venv/pyvenv.cfg']
 for runtime in ['IsaacLab','IsaacLab-Arena']:
  site=ROOT/f'vendor/{runtime}/.venv/lib/python3.12/site-packages'
  critical.extend(p for pattern in ['*.dist-info/METADATA','*.dist-info/RECORD']for p in site.glob(pattern))
 bundled=list((BASE.parents[1]/'lib/python3.12/ensurepip/_bundled').glob('*.whl'));critical.extend(bundled)
 before={str(p.relative_to(ROOT)):sha(p)for p in critical if p.is_file()};save('existing-runtime-selected-before.json',before)
 env={k:v for k,v in os.environ.items()if k not in {'PYTHONPATH','PYTHONHOME','PYTHONMALLOC','LD_PRELOAD','AUTOLAB_OWNED_COMMAND_PARENT_PID'}and not k.startswith('PIP_')}
 env.update(PYTHONNOUSERSITE='1',PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='2',OPENBLAS_NUM_THREADS='2',MKL_NUM_THREADS='2',PIP_CONFIG_FILE=os.devnull,PIP_INDEX_URL='https://pypi.org/simple',PIP_NO_INPUT='1',PIP_DISABLE_PIP_VERSION_CHECK='1',PIP_CACHE_DIR=str(NEW/'pip-cache'),TMPDIR=str(NEW/'tmp'),XDG_CACHE_HOME=str(NEW/'xdg-cache'),MPLCONFIGDIR=str(NEW/'mpl'))
 save('declared-environment.json',{k:env[k]for k in ['PYTHONNOUSERSITE','PYTHONDONTWRITEBYTECODE','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','PIP_CONFIG_FILE','PIP_INDEX_URL','PIP_NO_INPUT','PIP_DISABLE_PIP_VERSION_CHECK','PIP_CACHE_DIR','TMPDIR','XDG_CACHE_HOME','MPLCONFIGDIR']})
 py=ENV/'bin/python';top=[];registry=[];top_metadata={}
 original_before=json.loads((prior/'existing-runtime-selected-before.json').read_text())
 if original_before != before:raise ValueError('Original selected existing runtime bytes changed')
 for package in ['gemmi','pymatgen']:
  path=prior/'registry'/(package+'-latest.json');d=json.loads(path.read_text());registry.append({'url':f'https://pypi.org/pypi/{package}/json','retained_original':str(path.relative_to(ROOT)),'sha256':sha(path),'reused_exact_original_metadata':True});info=d['info'];version=info['version'];top.append(package+'=='+version);top_metadata[package]=d
  print(json.dumps({'exact_original_registry_package':package,'version':version,'requires_python':info.get('requires_python'),'license':info.get('license_expression')or info.get('license')}),flush=True)
 save('top-level-primary-package-metadata.json',{name:{k:data['info'].get(k)for k in ['name','version','license','license_expression','requires_python','project_urls','home_page']}for name,data in top_metadata.items()})
 downloaded=sorted((NEW/'wheelhouse').glob('*.whl'))
 if len(downloaded)!=40:raise ValueError('Original complete40wheel download required')
 save('02-reused-original-wheel-bytes.json',{str(p.relative_to(ROOT)):sha(p)for p in downloaded})
 wheels=[];names=set();requirements=[]
 for wheel in sorted((NEW/'wheelhouse').glob('*.whl')):
  with zipfile.ZipFile(wheel)as archive:
   meta_names=[name for name in archive.namelist()if name.endswith('.dist-info/METADATA')]
   if len(meta_names)!=1:raise ValueError('Ambiguous wheel metadata')
   metadata=email.parser.BytesParser().parsebytes(archive.read(meta_names[0]));name=metadata['Name'];version=metadata['Version'];canon=re.sub('[-_.]+','-',name).lower()
   if canon in names:raise ValueError('Ambiguous resolved versions')
   names.add(canon);metadata_path=ROOT/'reports/diffraction-physics-runtime-002/registry'/(canon+'-'+version+'.json');data=json.loads(metadata_path.read_text());binding={'url':f'https://pypi.org/pypi/{urllib.parse.quote(name)}/{urllib.parse.quote(version)}/json','retained_original':str(metadata_path.relative_to(ROOT)),'sha256':sha(metadata_path),'reused_exact_original_metadata':True};registry.append(binding)
   candidates=[f for f in data['urls']if f['filename']==wheel.name]
   if len(candidates)!=1 or candidates[0]['digests']['sha256']!=sha(wheel)or urllib.parse.urlsplit(candidates[0]['url']).hostname!='files.pythonhosted.org':raise ValueError('Wheel is not exact official registry artifact')
   license_files=[]
   for member in archive.namelist():
    if not archive.getinfo(member).is_dir() and '.dist-info/'in member and re.search(r'(license|copying|copyright)',Path(member).name,re.I):
     raw=archive.read(member);p=OUT/'wheel-licenses'/canon/member;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);license_files.append({'member':member,'retained':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(raw).hexdigest()})
   wheels.append({'name':name,'version':version,'wheel':str(wheel.relative_to(ROOT)),'bytes':wheel.stat().st_size,'sha256':sha(wheel),'official_url':candidates[0]['url'],'license_expression':str(metadata['License-Expression'])if metadata['License-Expression']is not None else None,'license_field':str(metadata['License'])if metadata['License']is not None else None,'project_urls':[str(value)for value in metadata.get_all('Project-URL',[])],'license_files':license_files})
   requirements.append(f'{canon}=={version} --hash=sha256:{sha(wheel)}')
 (NEW/'requirements.lock').write_text('\n'.join(sorted(requirements))+'\n');save('official-wheel-manifest.json',wheels);save('registry-bindings.json',registry)
 sources=[]
 for name,data in top_metadata.items():
  sdists=[f for f in data['urls']if f['packagetype']=='sdist']
  if len(sdists)!=1:raise ValueError('Exact top-level source archive unavailable/ambiguous')
  f=sdists[0];sources.append(download_source(f['url'],f['digests']['sha256'],OUT/'source-archives'/f['filename']))
 save('top-level-source-archives.json',sources)
 run('03-offline-hash-required-install',[py,'-B','-I','-m','pip','install','--no-index','--find-links',NEW/'wheelhouse','--require-hashes','--no-compile','-r',NEW/'requirements.lock'],env)
 freeze=run('04-resolved-freeze',[py,'-B','-I','-m','pip','freeze','--all'],env);(NEW/'resolved-freeze.txt').write_text(freeze)
 run('05-pip-check',[py,'-B','-I','-m','pip','check'],env)
 code="import json,sys,site,platform;print(json.dumps({'executable':sys.executable,'prefix':sys.prefix,'base_prefix':sys.base_prefix,'sys_path':sys.path,'user_site_enabled':site.ENABLE_USER_SITE,'python':platform.python_version()},indent=2))"
 identity=json.loads(run('06-isolation-identity',[py,'-B','-I','-c',code],env));save('isolation-identity.json',identity)
 if identity['prefix']!=str(ENV)or identity['base_prefix']!=str(BASE.parents[1])or identity['user_site_enabled']is not False or any('/vendor/IsaacLab' in p or '/vendor/IsaacLab-Arena' in p for p in identity['sys_path']):raise ValueError('Package environment not isolated')
 after={name:sha(ROOT/name)for name in before};save('existing-runtime-selected-after.json',after)
 if before!=after:raise ValueError('An existing selected runtime/package metadata byte changed')
 report={'status':'prepared_official_hash_pinned_isolated_runtime','utc':datetime.now(timezone.utc).isoformat(),'top_level':top,'resolved_wheels':len(wheels),'wheel_bytes':sum(x['bytes']for x in wheels),'requirements_lock_sha256':sha(NEW/'requirements.lock'),'freeze_sha256':sha(NEW/'resolved-freeze.txt'),'new_executable':str(py),'new_executable_sha256':sha(py),'base_executable_sha256':sha(BASE),'selected_existing_runtime_files_checked':len(before),'selected_existing_runtime_files_unchanged':True,'package_isolation_qualified':True,'shared_base_stdlib_read_only':True,'scattering_or_atomic_input_qualification':False,'scientific_provider_implemented':False,'SDK_steps':0,'model_calls':0,'GPU_used':False}
 save('preparation.json',report);print(json.dumps(report),flush=True)

try:main()
except BaseException as error:
 save('preparation-failure.json',{'status':'failed_preparation','utc':datetime.now(timezone.utc).isoformat(),'error':repr(error),'commands_completed':len(RECORDS),'SDK_steps':0,'model_calls':0,'existing_runtimes_intentionally_modified':False});raise
