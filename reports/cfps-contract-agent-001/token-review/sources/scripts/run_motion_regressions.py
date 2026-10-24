"""Qualify an authored local approach after the frozen agent study releases GPU."""
import argparse,fcntl,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--predecessor',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
paths=[Path(__file__),ROOT/'scripts/qualify_motion_recovery.py',ROOT/'labenv/isaac_backend.py',ROOT/'labenv/environment.py']
hashes={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}
report=dict(status='waiting',source_sha256=hashes,jobs=[])
def save():
 t=a.output/'status.tmp';t.write_text(json.dumps(report,indent=2)+'\n');t.replace(a.output/'status.json')
save()
try:
 deadline=time.monotonic()+4*3600
 while True:
  prior=json.loads(a.predecessor.read_text())
  if prior['status'] not in ('running','waiting'):break
  if time.monotonic()>deadline:raise TimeoutError('Predecessor did not finish')
  time.sleep(10)
 if prior['status']!='completed' or prior.get('shutdown_error'):raise RuntimeError('Predecessor did not finish cleanly')
 with (ROOT/'reports/.lab-gpu-owner.lock').open('a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
  report['status']='running';save()
  cases=['clear-b-direct','clear-a-extra_reasoning','clear-a-rehearsal']
  for name,local in [(cases[0],False),*[(case,True) for case in cases]]:
   if any(hashlib.sha256(Path(x).read_bytes()).hexdigest()!=h for x,h in hashes.items()):raise RuntimeError('Motion regression source changed')
   trial=a.output/(name+('-local' if local else '-original'))
   job=dict(name=trial.name,status='running',local_approach=local);report['jobs'].append(job);save()
   command=[ROOT/'vendor/IsaacLab/.venv/bin/python',ROOT/'scripts/qualify_motion_recovery.py','--recorded-run',ROOT/'reports/runs'/('full-cell-qwen14b-validity-20261020-v1-'+name),'--output',trial]
   if local:command.append('--local-approach')
   with (a.output/(trial.name+'.log')).open('w') as log:r=subprocess.run(command,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'},stdout=log,stderr=subprocess.STDOUT,timeout=1200)
   artifact=trial/'qualification.json';data=json.loads(artifact.read_text()) if artifact.exists() else {}
   job.update(status=data.get('status','missing'),returncode=r.returncode,error=data.get('physical_error') or data.get('error'),max_tracking_error_m=data.get('max_tracking_error_m'));save()
  candidate=[j for j in report['jobs'] if j['local_approach']]
  report['original_failure_reproduced']='blocked motion' in str(report['jobs'][0].get('error'))
  report['status']='candidate_qualified' if all(j['status']=='passed' and j['returncode']==0 for j in candidate) else 'candidate_failed'
  report['implementation_applied']=False
except BaseException as exc:report.update(status='failed',error=repr(exc));raise
finally:save()
