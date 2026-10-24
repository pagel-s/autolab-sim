"""Continue the isolated standard CPython build after a missing local linker alias."""
import hashlib,json,os,subprocess,time,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
CACHE=ROOT/'.cache/python-stability-001';BUILD=CACHE/'build-002';INSTALL=CACHE/'install'
prior=json.loads((ROOT/'reports/python-stability-build-002/build.json').read_text())
state=dict(status='starting',scope=__doc__,previous_attempt='reports/python-stability-build-002/build.json',phases=[],global_runtime_mutated=False,queued_jobs_modified=False,GPU_used=False,root_cause_identified=False,repair_established=False)
def sha(p):
 with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save():
 p=OUT/'build.tmp';p.write_text(json.dumps(state,indent=2)+'\n');p.replace(OUT/'build.json')
def phase(name,command,cwd,env):
 folder=OUT/name;folder.mkdir(exist_ok=False)
 row=dict(command=command,cwd=str(cwd),started_unix=time.time(),status='starting');state['phases'].append(row);save()
 with(folder/'stdout-stderr.log').open('wb')as log:
  process=subprocess.Popen(command,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True,stdin=subprocess.DEVNULL)
  row['pid']=process.pid
  for attempt in range(30):
   try:
    proc=Path('/proc')/str(process.pid);a=(proc/'stat').read_text();argv=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v];directory=str((proc/'cwd').resolve());b=(proc/'stat').read_text();parts=b.rsplit(')',1)[1].split()
    if argv==command and directory==str(cwd)and int(parts[1])==os.getpid()and parts[0]not in('Z','X'):
     row['preterminal']=dict(pid=process.pid,start_ticks=int(parts[19]),argv=argv,cwd=directory,ppid=int(parts[1]),stat_before=a,stat_after=b);break
   except OSError:pass
   time.sleep(.01)
  save();result=process.wait()
 row.update(status='exited',returncode=result,stopped=True,termination_signal=-result if result<0 else None,finished_unix=time.time());(folder/'owner.json').write_text(json.dumps(row,indent=2)+'\n');save()
 if result:raise RuntimeError(name+' failed:'+str(result))
 return folder/'stdout-stderr.log'
try:
 if prior.get('official_sha256_verified')is not True or prior.get('gpg_signature_verified')is not True:raise ValueError('Previously verified official source required')
 tarball=CACHE/'downloads/Python-3.12.14.tar.xz'
 if sha(tarball)!=prior['source_tarball_sha256']:raise ValueError('Official tarball changed')
 state['source_tarball_sha256']=sha(tarball);state['verified_gpg_primary_fingerprint']=prior['signing_primary_fingerprint']
 runtime=Path('/usr/lib/x86_64-linux-gnu/libpanelw.so.6.6');alias=CACHE/'dependencies/runtime-links/libpanelw.so'
 if alias.exists()or alias.is_symlink():raise ValueError('Do not overwrite an existing private linker alias')
 alias.symlink_to(runtime);state['added_private_linker_alias']=dict(path=str(alias),provider=str(runtime),sha256=sha(runtime))
 env={**os.environ,**prior['build_environment'],'OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
 for key in('PYTHONHOME','PYTHONMALLOC','AUTOLAB_OWNED_COMMAND_PARENT_PID','BOLT_APPLY_FLAGS','BOLT_COMMON_FLAGS','PROFILE_TASK','PYTHON_CONFIGURE_OPTS'):env.pop(key,None)
 state['build_environment']=prior['build_environment'];state['status']='compiling';save()
 phase('compile',['/usr/bin/make','-j4'],BUILD,env)
 state['status']='installing';save();phase('install',['/usr/bin/make','-j4','altinstall'],BUILD,env)
 python=INSTALL/'bin/python3.12'
 text=phase('runtime-readback',[str(python),'-S','-c','import sys,sysconfig,json,ssl,zlib,bz2,lzma,ctypes,sqlite3,uuid;print(json.dumps(dict(version=sys.version,executable=sys.executable,config={k:sysconfig.get_config_var(k)for k in ("CONFIG_ARGS","CC","CFLAGS","LDFLAGS","PY_ENABLE_SHARED")},ssl=ssl.OPENSSL_VERSION,sqlite=sqlite3.sqlite_version,zlib=zlib.ZLIB_RUNTIME_VERSION)))'],ROOT,env)
 state.update(status='built_unassessed',runtime_readback=json.loads(text.read_text()),built_interpreter_sha256=sha(python),build_succeeded=True);save();print(state['status'],python,flush=True)
except BaseException as error:
 state.update(status='failed',error=repr(error),traceback=traceback.format_exc());save();raise
