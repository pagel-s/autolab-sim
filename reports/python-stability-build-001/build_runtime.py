"""Isolated official CPython3.12.14 GCC build; no global/venv mutation or GPU work."""
import os,sys,json,time,hashlib,subprocess,tarfile,urllib.request,signal,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;CACHE=ROOT/'.cache/python-stability-001';DOWNLOAD=CACHE/'downloads';BUILD=CACHE/'build';INSTALL=CACHE/'install';DEPS=CACHE/'dependencies'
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
 for path in(DOWNLOAD,BUILD,INSTALL,DEPS):path.mkdir(parents=True,exist_ok=True)
 save()
 source=download('Python-3.12.14.tar.xz','https://www.python.org/ftp/python/3.12.14/Python-3.12.14.tar.xz')
 if sha(source)!=EXPECTED:raise ValueError('Official release-page SHA256 mismatch')
 state['official_sha256_verified']=True;state['official_release_url']='https://www.python.org/downloads/release/python-31214/';save()
 signature=download('Python-3.12.14.tar.xz.asc','https://www.python.org/ftp/python/3.12.14/Python-3.12.14.tar.xz.asc')
 download('Python-3.12.14.tar.xz.sigstore','https://www.python.org/ftp/python/3.12.14/Python-3.12.14.tar.xz.sigstore')
 key=download('Thomas-Wouters.gpg','https://github.com/Yhg1s.gpg');state['official_key_mapping_url']='https://www.python.org/downloads/metadata/pgp/';save()
 gnupg=CACHE/'gnupg';gnupg.mkdir(mode=0o700,exist_ok=False)
 phase('gpg-import',['/usr/bin/gpg','--homedir',str(gnupg),'--batch','--import',str(key)],ROOT)
 verify=phase('gpg-verify',['/usr/bin/gpg','--homedir',str(gnupg),'--batch','--status-fd','1','--verify',str(signature),str(source)],ROOT)
 status=verify.read_text();valid=[line.split()for line in status.splitlines()if line.startswith('[GNUPG:] VALIDSIG ')]
 if len(valid)!=1 or not valid[0][-1].endswith('A821E680E5FA6305'):raise ValueError('Expected official3.12 release signing key required')
 state['gpg_signature_verified']=True;state['signing_primary_fingerprint']=valid[0][-1];state['signing_fingerprint']=valid[0][2];save()
 packages=['zlib1g-dev','libffi-dev','libsqlite3-dev','libbz2-dev','liblzma-dev','libreadline-dev','libncurses-dev','libgdbm-dev','uuid-dev']
 phase('dependency-download',['/usr/bin/apt-get','download',*packages],DOWNLOAD)
 state['development_packages']={}
 for index,deb in enumerate(sorted(DOWNLOAD.glob('*.deb'))):
  state['development_packages'][deb.name]=dict(sha256=sha(deb),bytes=deb.stat().st_size)
  phase(f'dependency-extract-{index:02d}',['/usr/bin/dpkg-deb','-x',str(deb),str(DEPS)],ROOT)
 state['no_development_packages_installed_globally']=True
 linkdir=DEPS/'runtime-links';linkdir.mkdir(exist_ok=False);state['dependency_runtime_libraries']={}
 for name,target in {'z':'libz.so.1','ffi':'libffi.so.8','sqlite3':'libsqlite3.so.0','bz2':'libbz2.so.1','lzma':'liblzma.so.5','readline':'libreadline.so.8','ncursesw':'libncursesw.so.6','tinfo':'libtinfo.so.6','gdbm':'libgdbm.so.6','uuid':'libuuid.so.1'}.items():
  original=Path('/usr/lib/x86_64-linux-gnu')/target
  if original.is_file():
   (linkdir/('lib'+name+'.so')).symlink_to(original);state['dependency_runtime_libraries'][str(original.resolve())]=sha(original)
 save()
 sources=CACHE/'sources';sources.mkdir(exist_ok=False)
 with tarfile.open(source)as archive:archive.extractall(sources,filter='data')
 tree=sources/'Python-3.12.14';state['source_tree']=str(tree);state['source_configure_sha256']=sha(tree/'configure');save()
 env={**os.environ,'CC':'/usr/bin/gcc','CXX':'/usr/bin/g++','CFLAGS':'-O2 -g -fno-omit-frame-pointer','CPPFLAGS':'-I'+str(DEPS/'usr/include')+' -I'+str(DEPS/'usr/include/x86_64-linux-gnu'),'LDFLAGS':'-L'+str(linkdir),'PKG_CONFIG_PATH':str(DEPS/'usr/lib/x86_64-linux-gnu/pkgconfig'),'PYTHONPATH':'','CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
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
