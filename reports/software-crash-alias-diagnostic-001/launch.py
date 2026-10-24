"""Own exact fixture capture and three fresh pure-stdlib CPU stress workers."""
import os,sys,json,time,hashlib,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;PYTHON=ROOT/'vendor/IsaacLab/.venv/bin/python'
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
def observe(pid,command):
    p=Path('/proc')/str(pid);a=(p/'stat').read_text();args=(p/'cmdline').read_bytes().rstrip(b'\0').decode().split('\0');cwd=os.readlink(p/'cwd');b=(p/'stat').read_text();aa=a.rsplit(')',1)[1].split();bb=b.rsplit(')',1)[1].split()
    if args!=command or aa[19]!=bb[19]or aa[0]in('Z','X')or bb[0]in('Z','X')or int(aa[1])!=os.getpid()or int(bb[1])!=os.getpid()or cwd!=str(ROOT):raise RuntimeError('Exact host diagnostic generation differs')
    return dict(pid=pid,start_ticks=int(aa[19]),command=args,cwd=cwd,stat_before=a,stat_after=b)
env={**os.environ,'PYTHONPATH':'','CUDA_VISIBLE_DEVICES':'','PYTHONMALLOC':'debug','MALLOC_CHECK_':'3','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1'};env.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID',None)
def start(folder,command):
    log=(folder/'stdout-stderr.log').open('wb');p=subprocess.Popen(command,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    row=dict(pid=p.pid,command=command,environment={k:env[k]for k in('PYTHONMALLOC','PYTHONPATH','MALLOC_CHECK_','CUDA_VISIBLE_DEVICES')})
    for _ in range(50):
        try:row['preterminal']=observe(p.pid,command);break
        except(OSError,RuntimeError):time.sleep(.01)
    save(folder/'launch.json',row);return folder,row,p,log,time.monotonic()
def finish(job,timeout):
    folder,row,p,log,started=job
    try:code=p.wait(timeout=max(1,timeout-(time.monotonic()-started)))
    except subprocess.TimeoutExpired:
        row['diagnostic_wall_timeout']=True;p.terminate()
        try:code=p.wait(timeout=5)
        except subprocess.TimeoutExpired:p.kill();code=p.wait(timeout=5)
    log.close();row.update(status='exited',returncode=code,stopped=True,termination_signal=-code if code<0 else None)
    save(folder/'owner.json',row);return row
capture_folder=OUT/'capture-process';capture_folder.mkdir(exist_ok=False)
capture=finish(start(capture_folder,[str(PYTHON),'-X','faulthandler','-u',str(OUT/'capture.py')]),60)
if capture['returncode']!=0:
    save(OUT/'summary.json',dict(status='capture_failed',capture=capture,root_cause_identified=False,repair_established=False,full_software_qualified=False));sys.exit(1)
jobs=[]
for i in range(3):
    folder=OUT/f'stdlib-debug-{i:03d}';folder.mkdir(exist_ok=False)
    jobs.append(start(folder,[str(PYTHON),'-S','-X','faulthandler','-u',str(OUT/'driver.py'),str(folder),'45']))
save(OUT/'launch.json',dict(coordinator_pid=os.getpid(),capture=capture,jobs=[r for _,r,_,_,_ in jobs],source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest()for p in OUT.glob('*.py')}))
results=[]
for job in jobs:
    row=finish(job,65);path=job[0]/'diagnostic.json'
    if path.exists():
        d=json.loads(path.read_bytes());row.update(diagnostic_status=d['status'],iterations=d.get('iterations'),error=d.get('error'),actual_stdlib_only=d.get('actual_stdlib_only',False));save(job[0]/'owner.json',row)
    results.append(row)
save(OUT/'summary.json',dict(status='diagnostic_complete',capture=capture,conditions=results,root_cause_identified=False,interpreter_bug_established=False,repair_established=False,full_software_qualified=False,scope=__doc__))
print(json.dumps([{k:r.get(k)for k in('pid','returncode','diagnostic_status','iterations','error')}for r in results]))
