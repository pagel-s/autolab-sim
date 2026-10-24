"""Serialize final native policy-runner and operator-launcher checks after the suite."""
import argparse,json,os,subprocess,sys,time,fcntl,hashlib
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--predecessor',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
paths=[Path(__file__),ROOT/'scripts/run_lab_experiment.py',*(ROOT/'integrations/arena'/n for n in ('qualify_policy_runner.py','instrument_actions.py','instrument_policy.py','scientific_interface.py','balance_task.py'))]
frozen={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}
r=dict(status='waiting',started_at_utc=datetime.now(timezone.utc).isoformat(),source_sha256=frozen,jobs=[])
def save():
 t=out/'status.tmp';t.write_text(json.dumps(r,indent=2)+'\n');t.replace(out/'status.json')
def run(name,cmd):
 if any(hashlib.sha256(Path(x).read_bytes()).hexdigest()!=h for x,h in frozen.items()):raise RuntimeError('Post-queue validation source changed')
 j=dict(name=name,status='running',command=list(map(str,cmd)));r['jobs'].append(j);save()
 with (out/(name+'.log')).open('w') as log:result=subprocess.run(cmd,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'},stdout=log,stderr=subprocess.STDOUT,timeout=2400)
 j['returncode']=result.returncode;return j
save()
try:
 deadline=time.monotonic()+8*3600
 while True:
  prior=json.loads(a.predecessor.read_text())
  if prior['status'] not in ('running','waiting'):break
  if time.monotonic()>deadline:raise TimeoutError('Eight-hour predecessor wait exceeded')
  time.sleep(10)
 if prior['status'] not in ('completed','completed_with_failures'):raise RuntimeError('Predecessor infrastructure did not finish; inspect it before further GPU work')
 for _ in range(90):
  active=[]
  for proc in Path('/proc').iterdir():
   if not proc.name.isdigit():continue
   try:cmd=(proc/'cmdline').read_bytes().split(b'\0');cwd=(proc/'cwd').resolve()
   except OSError:continue
   if cwd==ROOT and any(Path(x.decode(errors='replace')).name in ('run_followup_queue.py','serve_local_quantized_agent.py','serve_native_visual_agent.py') for x in cmd if x):active.append(proc.name)
  if not active:break
  time.sleep(2)
 else:raise RuntimeError('Previous GPU owners remain active: '+str(active))
 r['status']='running';save()
 lock=(ROOT/'reports/.lab-gpu-owner.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 native=ROOT/'reports/arena-policy-runner-001'
 try:j=run('arena-policy-runner',[ROOT/'vendor/IsaacLab-Arena/.venv/bin/python',ROOT/'integrations/arena/qualify_policy_runner.py','--num-envs','16','--output',native])
 finally:fcntl.flock(lock,fcntl.LOCK_UN);lock.close()
 artifact=native/'qualification.json';j['artifact_status']=json.loads(artifact.read_text()).get('status') if artifact.exists() else 'missing';j['status']='passed' if j['returncode']==0 and j['artifact_status']=='passed' else 'failed';save()
 j=run('operator-launcher',[sys.executable,ROOT/'scripts/run_lab_experiment.py','--scenario','materials','--run-id','lab-launcher-qualification-001'])
 artifact=ROOT/'reports/runs/lab-launcher-qualification-001/results.json';data=json.loads(artifact.read_text()) if artifact.exists() else {};j['artifact_status']=data.get('status','missing');j['scientifically_valid']=bool((data.get('episodes')or[{}])[0].get('score',{}).get('scientifically_valid'));j['status']='passed' if j['returncode']==0 and j['artifact_status']=='completed' and j['scientifically_valid'] else 'failed';save()
 r['status']='passed' if all(j['status']=='passed' for j in r['jobs']) else 'completed_with_failures'
except BaseException as exc:r.update(status='failed',error=repr(exc));raise
finally:
 r['finished_at_utc']=datetime.now(timezone.utc).isoformat();save();subprocess.run([sys.executable,ROOT/'scripts/check_lab_readiness.py'],cwd=ROOT,check=False)
