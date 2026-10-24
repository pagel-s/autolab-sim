"""ONE fresh owned module diagnostic; no retries or signals."""
from pathlib import Path
import hashlib,json,os,subprocess,time
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
py=str(ROOT/'.cache/python-stability-001/install/bin/python3.12');bootstrap=ROOT/'.cache/python-stability-001/bootstrap';packages=ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'
command=[py,'-X','faulthandler','-u',str(OUT/'worker.py')]
outer=[py,'-X','faulthandler','-u',str(ROOT/'scripts/run_owned_command.py'),'--output',str(OUT/'command'),'--cwd',str(ROOT),'--',*command]
env={**os.environ,'PYTHONPATH':str(bootstrap)+os.pathsep+str(packages),'CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'}
for n in ('PYTHONHOME','PYTHONMALLOC','AUTOLAB_OWNED_COMMAND_PARENT_PID'):env.pop(n,None)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
record={'status':'prepared','created_utc':datetime.now(timezone.utc).isoformat(),'command':outer,'environment':{n:env.get(n) for n in ['PYTHONPATH','PYTHONNOUSERSITE','CUDA_VISIBLE_DEVICES','OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS']},'runtime_sha256':sha(py),'software_bootstrap_sha256':sha(bootstrap/'sitecustomize.py'),'source_sha256':{'worker.py':sha(OUT/'worker.py'),'launch.py':sha(__file__)},'original_failure_sha256':{n:sha(ROOT/n) for n in ['reports/software-qualification-171/qualification.json','reports/software-qualification-171/worker/owner.json','reports/software-qualification-171/worker/stdout-stderr.log','reports/software-qualification-171/unittest.log']},'sdk_calls':0,'qualification':False,'no_retry':True}
frames=[];seen=set()
def save(): (OUT/'launch.json').write_text(json.dumps(record,indent=2)+'\n')
def capture(pid,ticks,role):
    p=Path('/proc')/str(pid);start=datetime.now(timezone.utc).isoformat();a=(p/'stat').read_text();af=a.rsplit(')',1)[1].split();argv=[x.decode() for x in (p/'cmdline').read_bytes().split(b'\0') if x];cwd=str((p/'cwd').resolve());exe=str((p/'exe').resolve());b=(p/'stat').read_text();bf=b.rsplit(')',1)[1].split()
    if int(af[19])!=ticks or int(bf[19])!=ticks or af[0] in ('Z','X','x') or bf[0] in ('Z','X','x'):raise ValueError('Not live exact generation')
    frame={'role':role,'pid':pid,'start_ticks':ticks,'argv':argv,'cwd':cwd,'executable':exe,'executable_sha256':sha(exe),'stat_before':a,'stat_after':b,'observed_utc_start':start,'observed_utc_end':datetime.now(timezone.utc).isoformat()};frames.append(frame);return frame
save()
with (OUT/'outer.log').open('w') as stream:
    proc=subprocess.Popen(outer,cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,start_new_session=True)
    record.update(pid=proc.pid,start_ticks=int(Path(f'/proc/{proc.pid}/stat').read_text().rsplit(')',1)[1].split()[19]),status='running');save()
    while proc.poll() is None:
        try:
            if 'outer' not in seen:
                f=capture(proc.pid,record['start_ticks'],'outer')
                if f['argv']==outer and f['cwd']==str(ROOT):seen.add('outer')
            p=OUT/'command/owner.json'
            if 'worker' not in seen and p.exists():
                own=json.loads(p.read_text());f=capture(own['owned_pid'],own['owned_start_ticks'],'worker')
                if f['argv']==command and f['cwd']==str(ROOT):seen.add('worker');record['observed_worker']={'pid':f['pid'],'start_ticks':f['start_ticks']};save()
        except (OSError,KeyError,ValueError,json.JSONDecodeError):pass
        time.sleep(.005)
    code=proc.wait()
record.update(status='exited',returncode=code,finished_utc=datetime.now(timezone.utc).isoformat(),observed_roles=sorted(seen));save()
(OUT/'host-observations.json').write_text(json.dumps({'reviewer_host_pid':os.getpid(),'processes':frames,'observed_utc':datetime.now(timezone.utc).isoformat()},indent=2)+'\n')
print(json.dumps({k:record[k] for k in ['status','pid','start_ticks','returncode','observed_roles']}),flush=True)
raise SystemExit(0 if code==0 and seen=={'outer','worker'} else 1)
