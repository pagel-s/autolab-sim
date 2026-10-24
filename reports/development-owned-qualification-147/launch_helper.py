import hashlib,json,os,subprocess,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];import sys;sys.path.insert(0,str(ROOT))
from scripts.launch_native_source_workflow_v1 import observe
OWNER=Path(__file__).resolve().parent;OUT=ROOT/'reports/contact-cycle-observer-service-002'
python=ROOT/'.cache/python-stability-001/install/bin/python3.12'
if OUT.exists()or(OWNER/'launch.json').exists():raise ValueError('Existing service/owner refuses duplicate launch')
child=[str(python),'-X','faulthandler','-u',str(ROOT/'scripts/serve_contact_cycles_v2.py'),'--output',str(OUT),'--port','8811','--catalog',str(ROOT/'reports/contact-cycle-observer-catalog-001/catalog.json')]
command=[str(python),'-S','-u',str(ROOT/'scripts/run_owned_command.py'),'--output',str(OWNER/'command'),'--cwd',str(ROOT),'--',*child]
env={**os.environ,'PYTHONPATH':str(ROOT/'.cache/python-stability-001/bootstrap')+os.pathsep+str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages'),'PYTHONNOUSERSITE':'1','CUDA_VISIBLE_DEVICES':'','OMP_NUM_THREADS':'2','OPENBLAS_NUM_THREADS':'2'};env.pop('AUTOLAB_OWNED_COMMAND_PARENT_PID',None)
with(OWNER/'supervisor.log').open('xb')as stream:p=subprocess.Popen(command,cwd=ROOT,env=env,stdin=subprocess.DEVNULL,stdout=stream,stderr=subprocess.STDOUT,start_new_session=True)
until=time.monotonic()+20
while True:
 try:supervisor=observe(p.pid,command,ROOT);break
 except(OSError,RuntimeError):
  if p.poll()is not None or time.monotonic()>until:raise RuntimeError('No exact live supervisor; preserve owner/no retry')
  time.sleep(.02)
launch=dict(jobs=[{k:supervisor[k]for k in('pid','start_ticks','command')}],output=str(OUT),created_utc=datetime.now(timezone.utc).isoformat(),scope='Read-only exact recorded CPU material cycles; no SDK/model/instrument control and no existing service changes')
(OWNER/'launch.json').write_text(json.dumps(launch,indent=2)+'\n')
while True:
 try:
  raw=(OWNER/'command/owner.json').read_bytes();life=json.loads(raw)
  if life.get('status')=='running'and'owned_pid'in life and(OUT/'service.json').exists():
   actual=observe(life['owned_pid'],child,ROOT,parent=p.pid)
   if actual['start_ticks']!=life['owned_start_ticks']:raise RuntimeError('Child generation mismatch')
   proof=dict(observed_utc=datetime.now(timezone.utc).isoformat(),supervisor=observe(p.pid,command,ROOT),child=actual,child_owner=life,child_owner_sha256=hashlib.sha256(raw).hexdigest())
   (OWNER/'preterminal-live-generations.json').write_text(json.dumps(proof,indent=2)+'\n');break
 except(FileNotFoundError,KeyError,json.JSONDecodeError):pass
 if p.poll()is not None or time.monotonic()>until:raise RuntimeError('No exact live bound service; preserve owner/no retry')
 time.sleep(.05)
print(dict(status='actual_service_bound',port=8811,supervisor_pid=p.pid,child_pid=actual['pid'],source=(OUT/'service.json').relative_to(ROOT).as_posix()),flush=True)
