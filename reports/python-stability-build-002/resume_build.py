"""Isolated official CPython3.12.14 GCC build; no global/venv mutation or GPU work."""
import os,sys,json,time,hashlib,subprocess,tarfile,urllib.request,signal,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;CACHE=ROOT/'.cache/python-stability-001';DOWNLOAD=CACHE/'downloads';BUILD=CACHE/'build-002';INSTALL=CACHE/'install';DEPS=CACHE/'dependencies'
EXPECTED='5c8462af5790baf43a321a1559dbe0db06d1be4300fb85fb53c40060668e548a'
state=dict(schema_version='isolated-cpython-build-1',status='starting',scope=__doc__,coordinator_pid=os.getpid(),phases=[],downloads={},global_runtime_mutated=False,queued_jobs_modified=False,gpu_work=False,root_cause_identified=False,repair_established=False,full_software_qualified=False)
def sha(path):
 h=hashlib.sha256()
 with Path(path).open('rb')as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
def save():
 p=OUT/'build.tmp';p.write_text(json.dumps(state,indent=2,allow_nan=False)+'\n');p.replace(OUT/'build.json')
def observe(pid,command,cwd):
 p=Path('/proc')/str(pid);a=(p/'stat').read_text();args=(p/'cmdline').read_bytes().rstrip(b'\0').decode().split('\0');directory=os.readlink(p/'cwd');b=(p/'stat').read_text();aa=a.rsplit(')',1)[1].split();bb=b.rsplit(')',1)[1].split()
 if args!=command or aa[19]!=bb[19]or aa[0]in('Z','X')or bb[0]in('Z','X')or directory!=str(cwd)or int(aa[1])!=os.getpid()or int(bb[1])!=os.getpid():raise RuntimeError('Build phase generation differs')
 return dict(pid=pid,start_ticks=int(aa[19]),command=args,cwd=directory,stat_before=a,stat_after=b)
def phase(name,command,cwd,env=None):
 folder=OUT/name;folder.mkdir(exist_ok=False);row=dict(name=name,command=command,cwd=str(cwd),status='starting',started_unix=time.time());state['phases'].append(row);state['status']='running:'+name;save()
 with(folder/'stdout-stderr.log').open('wb')as log:
  p=subprocess.Popen(command,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
  row['pid']=p.pid
  for _ in range(50):
   try:row['preterminal']=observe(p.pid,command,cwd);break
   except(OSError,RuntimeError):time.sleep(.01)
  save()
  def interrupt(sig,frame):
   row['interruption_signal']=sig;save()
   if p.poll()is None:os.killpg(p.pid,sig)
  old={s:signal.signal(s,interrupt)for s in(signal.SIGINT,signal.SIGTERM)}
  try:
   while p.poll()is None:
    row['observed_elapsed_seconds']=time.time()-row['started_unix'];save();time.sleep(1)
   code=p.wait()
  finally:
   for s,h in old.items():signal.signal(s,h)
 row.update(status='exited',returncode=code,stopped=True,termination_signal=-code if code<0 else None,finished_unix=time.time());(folder/'owner.json').write_text(json.dumps(row,indent=2)+'\n');save()
 if code:raise RuntimeError('Build phase failed:'+name+':'+str(code))
 return folder/'stdout-stderr.log'
def download(name,url):
 path=DOWNLOAD/name
 if path.exists():raise ValueError('Fresh download target already exists:'+str(path))
 request=urllib.request.Request(url,headers={'User-Agent':'Autolab isolated runtime validation'})
 with urllib.request.urlopen(request,timeout=90)as response:
  raw=response.read();metadata=dict(url=url,final_url=response.geturl(),headers=dict(response.headers),size_bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 path.write_bytes(raw);state['downloads'][name]=metadata;save();return path
try:
 prior=ROOT/'reports/python-stability-build-001/build.json';previous=json.loads(prior.read_bytes())
 state['previous_attempt']=dict(path=str(prior.relative_to(ROOT)),sha256=sha(prior),status=previous['status'],error=previous['error'])
 if previous.get('official_sha256_verified') is not True or previous.get('gpg_signature_verified') is not True or sha(DOWNLOAD/'Python-3.12.14.tar.xz')!=EXPECTED:raise ValueError('Original verified source identity changed')
 tree=CACHE/'sources/Python-3.12.14'
 if sha(tree/'configure')!=previous['source_configure_sha256']:raise ValueError('Official configure source changed')
 state.update(official_sha256_verified=True,gpg_signature_verified=True,source_tree=str(tree),source_tarball_sha256=EXPECTED,signing_primary_fingerprint=previous['signing_primary_fingerprint'],isolated_header_layout_correction='Explicit private uuid header directory; no CPython source edits',original_dependency_package_sha256=previous['development_packages'])
 linkdir=DEPS/'runtime-links'
 env={**os.environ,'CC':'/usr/bin/gcc','CXX':'/usr/bin/g++','CFLAGS':'-O2 -g -fno-omit-frame-pointer','CPPFLAGS':'-I'+str(DEPS/'usr/include')+' -I'+str(DEPS/'usr/include/x86_64-linux-gnu')+' -I'+str(DEPS/'usr/include/uuid'),'LDFLAGS':'-L'+str(linkdir),'PKG_CONFIG_PATH':str(DEPS/'usr/lib/x86_64-linux-gnu/pkgconfig'),'PYTHONPATH':'','CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
 for key in('PYTHONHOME','PYTHONMALLOC','AUTOLAB_OWNED_COMMAND_PARENT_PID','BOLT_APPLY_FLAGS','BOLT_COMMON_FLAGS','PROFILE_TASK','PYTHON_CONFIGURE_OPTS'):env.pop(key,None)
 state['build_environment']={k:env[k]for k in('CC','CXX','CFLAGS','CPPFLAGS','LDFLAGS','PKG_CONFIG_PATH','PYTHONPATH','CUDA_VISIBLE_DEVICES')};save()
 configure=['/bin/bash',str(tree/'configure'),'--prefix='+str(INSTALL),'--disable-optimizations','--without-lto','--disable-bolt','--without-ensurepip']
 phase('configure',configure,BUILD,env)
 phase('compile',['/usr/bin/make','-j4'],BUILD,env)
 phase('install',['/usr/bin/make','-j4','altinstall'],BUILD,env)
 python=INSTALL/'bin/python3.12'
 report=phase('runtime-readback',[str(python),'-S','-c','import sys,sysconfig,json,ssl,zlib,bz2,lzma,ctypes,sqlite3;print(json.dumps(dict(version=sys.version,executable=sys.executable,config={k:sysconfig.get_config_var(k)for k in ("CONFIG_ARGS","CC","CFLAGS","LDFLAGS","PY_CFLAGS","PY_ENABLE_SHARED","Py_DEBUG","LLVM_PROFDATA","BOLT_INSTRUMENT_FLAGS","BOLT_APPLY_FLAGS")},ssl=ssl.OPENSSL_VERSION,sqlite=sqlite3.sqlite_version,zlib=zlib.ZLIB_RUNTIME_VERSION)))'],ROOT,env)
 state['runtime_readback']=json.loads(report.read_bytes());state['built_interpreter_sha256']=sha(python);state['status']='built_unassessed';state['build_succeeded']=True;save();print('BUILT',python,state['built_interpreter_sha256'],flush=True)
except BaseException as exc:
 state.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save();raise
