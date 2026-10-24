"""Run isolated, sequential physical qualifications in prepared native runtimes.

This does not install software or prove cross-machine reproduction by itself.
Each job must both exit cleanly and write a passing result artifact: Isaac shutdown
can otherwise mask exceptions. Existing reports are never overwritten.
"""
import argparse,datetime,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--full-cell',action='store_true');p.add_argument('--dry-run',action='store_true');a=p.parse_args()
a.output=a.output.resolve()
if a.full_cell and not a.output.is_relative_to(ROOT):p.error('Full-cell replay output must be inside this repository')
a.output.mkdir(parents=True,exist_ok=False)
arena=ROOT/'vendor/IsaacLab-Arena/.venv/bin/python';cell=ROOT/'vendor/IsaacLab/.venv/bin/python'
jobs=[('arena-contact',arena,'integrations/arena/qualify_balance.py',['--num-envs','4'],'qualification.json'),('arena-scientific',arena,'integrations/arena/qualify_balance.py',['--num-envs','16','--scientific-interface'],'qualification.json'),('parallel-arms',arena,'scripts/qualify_parallel_arms.py',['--num-envs','4'],'qualification.json')]
if a.full_cell:jobs.append(('reference-cell',cell,'scripts/run_support_reference.py',[],'results.json'))
report=dict(status='dry_run' if a.dry_run else 'running',started_at_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),scope='Physical engineering controls, not an LLM comparison',jobs=[])
def save():
 t=a.output/'manifest.tmp';t.write_text(json.dumps(report,indent=2)+'\n');t.replace(a.output/'manifest.json')
try:
 for name,python,script,options,result_file in jobs:
  destination=a.output/name;command=[str(python),'-u',str(ROOT/script),*options,'--output',str(destination)]
  job=dict(name=name,command=command,source_sha256=hashlib.sha256((ROOT/script).read_bytes()).hexdigest(),runtime_present=python.exists());report['jobs'].append(job);save()
  if a.dry_run:continue
  if not python.exists():job.update(status='failed',error='Prepared native runtime missing');continue
  started=time.monotonic()
  try:
   with (a.output/(name+'.log')).open('w') as log:
    result=subprocess.run(command,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes','ACCEPT_EULA':'Y'},stdout=log,stderr=subprocess.STDOUT,timeout=1800)
   artifact=json.loads((destination/result_file).read_text())
   passed=artifact['status']=='passed'
   if result_file=='results.json':passed=artifact['status']=='completed' and all(e.get('score',{}).get('scientifically_valid',False) for e in artifact.get('episodes',[])) and bool(artifact.get('episodes'))
   job.update(status='passed' if result.returncode==0 and passed else 'failed',returncode=result.returncode,artifact_status=artifact['status'])
  except Exception as exc:job.update(status='failed',error=repr(exc))
  job['wall_seconds']=time.monotonic()-started;save()
 if not a.dry_run:report['status']='passed' if all(j.get('status')=='passed' for j in report['jobs']) else 'failed'
finally:
 report['finished_at_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();save()
print(report['status'],a.output)
sys.exit(1 if report['status']=='failed' else 0)
