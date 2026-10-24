"""Fresh-process pure-stdlib diagnostic; captures actual host generations."""
import os,sys,json,time,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
def save(path,value):path.write_text(json.dumps(value,indent=2)+'\n')
def observe(pid,expected,parent=None):
    proc=Path('/proc')/str(pid);before=(proc/'stat').read_text();argv=(proc/'cmdline').read_bytes().rstrip(b'\0').decode().split('\0');cwd=os.readlink(proc/'cwd');after=(proc/'stat').read_text()
    a,b=before.rsplit(')',1)[1].split(),after.rsplit(')',1)[1].split()
    if argv!=expected or a[19]!=b[19]or a[0]in('Z','X')or b[0]in('Z','X')or cwd!=str(ROOT)or(parent is not None and(int(a[1])!=parent or int(b[1])!=parent)):raise RuntimeError('Exact diagnostic generation differs')
    return dict(pid=pid,start_ticks=int(a[19]),command=argv,cwd=cwd,stat_before=before,stat_after=after)
conditions=[('installed-debug',ROOT/'vendor/IsaacLab/.venv/bin/python',True),('installed-default',ROOT/'vendor/IsaacLab/.venv/bin/python',False),('system-debug',Path('/usr/bin/python3'),True)]
jobs=[]
for name,python,debug in conditions:
    out=OUT/name;out.mkdir(exist_ok=False);command=[str(python),'-S','-X','faulthandler','-u',str(OUT/'driver.py'),str(out),'20']
    env={**os.environ,'PYTHONPATH':'','CUDA_VISIBLE_DEVICES':'','MALLOC_CHECK_':'3','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'}
    env.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID',None)
    if debug:env['PYTHONMALLOC']='debug'
    else:env.pop('PYTHONMALLOC',None)
    log=(out/'stdout-stderr.log').open('wb');process=subprocess.Popen(command,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    row=dict(name=name,pid=process.pid,command=command,environment={k:env.get(k)for k in('PYTHONMALLOC','PYTHONPATH','MALLOC_CHECK_','CUDA_VISIBLE_DEVICES')})
    for _ in range(50):
        try:row['preterminal']=observe(process.pid,command,os.getpid());break
        except (OSError,RuntimeError):time.sleep(.01)
    save(out/'launch.json',row);jobs.append((out,row,process,log))
save(OUT/'launch.json',dict(coordinator_pid=os.getpid(),jobs=[row for _,row,_,_ in jobs],scope=__doc__))
results=[]
for out,row,process,log in jobs:
    try:code=process.wait(timeout=35)
    except subprocess.TimeoutExpired:
        process.terminate()
        try:code=process.wait(timeout=5)
        except subprocess.TimeoutExpired:process.kill();code=process.wait(timeout=5)
        row['diagnostic_wall_timeout']=True
    log.close();row.update(status='exited',returncode=code,stopped=True,termination_signal=-code if code<0 else None)
    if(out/'diagnostic.json').exists():
        d=json.loads((out/'diagnostic.json').read_bytes());row['diagnostic_status']=d['status'];row['iterations']=d.get('iterations');row['actual_stdlib_only']=d.get('actual_stdlib_only',False)
    save(out/'owner.json',row);results.append(row)
save(OUT/'summary.json',dict(status='diagnostic_complete',conditions=results,root_cause_identified=False,
    interpreter_bug_established=False,repair_established=False,full_software_qualified=False,
    scope='Three bounded pure-stdlib fresh-process deepcopy stress conditions; any passing condition only fails to reproduce the crash. No application/test source changed.'))
print(json.dumps([{k:r.get(k)for k in('name','returncode','diagnostic_status','iterations','actual_stdlib_only')}for r in results]))
