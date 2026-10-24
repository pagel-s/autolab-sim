"""Fresh host-process import/deepcopy diagnostic; no application import, worker, or GPU operation."""
import os,sys,json,time,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
PYTHON=ROOT/'vendor/IsaacLab/.venv/bin/python';SITE=ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def observe(pid,expected,parent):
    p=Path('/proc')/str(pid);a=(p/'stat').read_text();argv=(p/'cmdline').read_bytes().rstrip(b'\0').decode().split('\0');cwd=os.readlink(p/'cwd');b=(p/'stat').read_text();aa=a.rsplit(')',1)[1].split();bb=b.rsplit(')',1)[1].split()
    if argv!=expected or aa[19]!=bb[19]or aa[0]in('Z','X')or bb[0]in('Z','X')or cwd!=str(ROOT)or int(aa[1])!=parent or int(bb[1])!=parent:raise RuntimeError('Diagnostic host generation mismatch')
    return dict(pid=pid,start_ticks=int(aa[19]),command=argv,cwd=cwd,stat_before=a,stat_after=b)
jobs=[]
for group in('numpy','torch','usd','numpy-torch-usd'):
    out=OUT/group;out.mkdir(exist_ok=False)
    command=[str(PYTHON),'-S','-X','faulthandler','-u',str(OUT/'driver.py'),str(out),'20',group,str(SITE)]
    env={**os.environ,'PYTHONPATH':'','CUDA_VISIBLE_DEVICES':'','PYTHONMALLOC':'debug','MALLOC_CHECK_':'3','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'};env.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID',None)
    log=(out/'stdout-stderr.log').open('wb');p=subprocess.Popen(command,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    row=dict(group=group,pid=p.pid,command=command,environment={k:env.get(k)for k in('PYTHONMALLOC','PYTHONPATH','MALLOC_CHECK_','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS')})
    for _ in range(50):
        try:row['preterminal']=observe(p.pid,command,os.getpid());break
        except(OSError,RuntimeError):time.sleep(.01)
    save(out/'launch.json',row);jobs.append((out,row,p,log,time.monotonic()))
save(OUT/'launch.json',dict(coordinator_pid=os.getpid(),jobs=[r for _,r,_,_,_ in jobs],driver_sha256=hashlib.sha256((OUT/'driver.py').read_bytes()).hexdigest(),launcher_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__))
results=[]
for out,row,p,log,started in jobs:
    try:code=p.wait(timeout=max(1,150-(time.monotonic()-started)))
    except subprocess.TimeoutExpired:
        p.terminate()
        try:code=p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();code=p.wait(timeout=5)
        row['diagnostic_wall_timeout']=True
    log.close();row.update(status='exited',returncode=code,stopped=True,termination_signal=-code if code<0 else None)
    if(out/'diagnostic.json').exists():
        d=json.loads((out/'diagnostic.json').read_bytes());row.update(diagnostic_status=d['status'],iterations=d.get('iterations'),deepcopy_calls=d.get('deepcopy_calls'),error=d.get('error'))
    save(out/'owner.json',row);results.append(row)
save(OUT/'summary.json',dict(status='diagnostic_complete',conditions=results,root_cause_identified=False,interpreter_bug_established=False,repair_established=False,full_software_qualified=False,scope='Import-only groups, no application source imports, fixed actual JSON/plain container deepcopy stress. No non-reproduction establishes a repair.'))
print(json.dumps([{k:r.get(k)for k in('group','returncode','diagnostic_status','iterations','error')}for r in results]))
