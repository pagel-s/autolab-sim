"""Single entry point for a reproducible local lab experiment, with GPU ownership.

Starts its own pinned model service, runs optional independent rehearsal and the
actual lab, records provenance, then stops only the service it started. Refuses
to compete with a running validation queue. No presentation artifacts are built.
"""
import argparse,datetime,json,os,signal,subprocess,sys,time,urllib.request,fcntl,socket
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--scenario',choices=['materials','biology','mobile'],default='materials');p.add_argument('--rehearsal',choices=['none','contact','full_robot'],default='none');p.add_argument('--thinking',action='store_true');p.add_argument('--cosmos',action='store_true');p.add_argument('--support',choices=['clear','shared']);p.add_argument('--seed',type=int);p.add_argument('--swap-materials',action='store_true');p.add_argument('--dry-run',action='store_true');p.add_argument('--run-id');a=p.parse_args()
if a.swap_materials and a.scenario!='materials':p.error('--swap-materials applies only to the materials workflow')
if a.rehearsal!='none' and (a.scenario!='materials' or a.cosmos):p.error('Rehearsal is currently supported for Qwen materials runs only')
if a.cosmos and (a.thinking or a.scenario=='mobile'):p.error('Native Cosmos is currently supported for non-thinking fixed-cell runs')
# Defaults match the named engineering/development validation cases.
if a.seed is None:a.seed=631 if a.cosmos else 512 if a.scenario=='biology' else 901 if a.rehearsal=='full_robot' else 621
if a.support is None:a.support='shared' if a.cosmos or a.rehearsal=='full_robot' else 'clear'
runid=a.run_id or 'lab-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
if not runid or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in runid):p.error('Run ID must contain only letters, digits, underscores and hyphens')
management=ROOT/'reports/launches'/runid;resultdir=ROOT/'reports/runs'/runid;serverdir=ROOT/'reports/deployments'/runid
revision='344d602b128d1bbdacb43b08d0a3626f46343e29' if a.cosmos else '40c069824f4251a91eefaf281ebe4c544efd3e18'
modelid='cosmos3-edge-native' if a.cosmos else 'qwen3-14b-nf4-thinking' if a.thinking else 'qwen3-14b-nf4'
repo='models--nvidia--Cosmos3-Edge' if a.cosmos else 'models--Qwen--Qwen3-14B';checkpoint=ROOT/'.cache/models'/repo/'snapshots'/revision
port=8792 if a.cosmos else 8790;endpoint=f'http://127.0.0.1:{port}/v1';python=ROOT/'vendor/IsaacLab/.venv/bin/python'
server=[ROOT/'.venv-cosmos3/bin/python','-u',ROOT/'scripts'/('serve_native_visual_agent.py' if a.cosmos else 'serve_local_quantized_agent.py'),'--model-path',checkpoint,'--model-id',modelid,'--revision',revision,'--port',str(port),'--output',serverdir]
if a.thinking:server+=['--thinking','--thought-token-cap','256']
plan=management/'planning';planner=None
if a.rehearsal!='none':
 planner=[python,'-u',ROOT/'scripts'/('plan_with_full_robot_rehearsal.py' if a.rehearsal=='full_robot' else 'plan_with_gpu_rehearsal.py'),'--model-endpoint',endpoint,'--remote-model',modelid,'--output',plan]
 if a.rehearsal=='contact':planner+=['--remote-model-revision',revision,'--condition','rehearsal','--max-calls','3']
if a.scenario=='mobile':
 execution=[python,'-u',ROOT/'scripts/qualify_mobile_base.py','--arm','--dock','--pickup','--scientific-process','--config',ROOT/'benchmarks/mobile-manipulation-v1.json','--agent-endpoint',endpoint,'--agent-model',modelid,'--agent-revision',revision,'--output',resultdir]
else:
 execution=[python,'-u',ROOT/'scripts'/('run_full_cell_visual_agent.py' if a.cosmos else 'run_full_cell_agent.py'),'--domain',a.scenario,'--model-endpoint',endpoint,'--remote-model',modelid,'--remote-model-revision',revision,'--seed',str(a.seed),'--public-affordances','--constrained-choices','--evidence-history','--output-token-cap','512' if a.thinking else '192' if a.cosmos else '384','--output-dir',resultdir]
 if a.scenario=='materials':execution+=['--balance-support',a.support]
 if a.swap_materials:execution+=['--swap-materials']
 if a.cosmos:execution+=['--visual']
 if planner:execution+=['--planning-record',plan/'public-planning.json']
manifest=dict(status='planned',scenario=a.scenario,rehearsal=a.rehearsal,seed=None if a.scenario=='mobile' else a.seed,model=modelid,revision=revision,server=list(map(str,server)),planner=list(map(str,planner)) if planner else None,execution=list(map(str,execution)),replay=f'http://127.0.0.1:8785/?run={runid}')
manifest['candidate_order_swapped']=a.swap_materials
if a.dry_run:print(json.dumps(manifest,indent=2));raise SystemExit(0)
# Hold a launcher lock to prevent two simultaneous operator launches.
lock=(ROOT/'reports/.lab-gpu-owner.lock').open('a')
try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError:raise SystemExit('Another experiment launcher owns the lab GPU')
# Also detect the running validation queue and directly started lab services.
conflicts=[]
for proc in Path('/proc').iterdir():
 if not proc.name.isdigit() or int(proc.name)==os.getpid():continue
 try:
  cmd=(proc/'cmdline').read_bytes().split(b'\0');cwd=(proc/'cwd').resolve()
 except OSError:continue
 if cwd!=ROOT:continue
 if any(Path(x.decode(errors='replace')).name in ('run_followup_queue.py','run_expansion_batch.py','run_lab_experiment.py','run_full_cell_agent.py','run_full_cell_visual_agent.py','qualify_mobile_base.py','qualify_elastic_cell.py','qualify_policy_runner.py','qualify_balance.py','serve_local_quantized_agent.py','serve_native_visual_agent.py','serve_robot_cell.py') for x in cmd if x):conflicts.append(int(proc.name))
if conflicts:raise SystemExit('Lab GPU is owned by another lab process; wait or stop it explicitly. PIDs: '+str(conflicts))
with socket.socket() as probe:
 if probe.connect_ex(('127.0.0.1',port))==0:raise SystemExit('Model service port is occupied; refusing to attach to another deployment')
if not checkpoint.exists():raise SystemExit('Pinned local checkpoint is missing: '+str(checkpoint))
if any(x.exists() for x in (management,resultdir,serverdir)):raise SystemExit('Run ID already exists; choose a fresh ID')
management.mkdir(parents=True);serverdir.parent.mkdir(parents=True,exist_ok=True)
def save():(management/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
save();model=None
def owned_options():
 return dict(pass_fds=(lock.fileno(),),env={**os.environ,'AUTOLAB_GPU_LEASE_FD':str(lock.fileno()),'AUTOLAB_GPU_PARENT_PID':str(os.getpid()),'OMNI_KIT_ACCEPT_EULA':'yes'})
try:
 log=(management/'model.log').open('w');model=subprocess.Popen(server,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,**owned_options());manifest['status']='loading_model';save()
 for _ in range(180):
  if model.poll() is not None:raise RuntimeError('Model service failed; inspect model.log')
  try:
   with urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=2) as response:health=json.load(response)
   if health['status']=='ready' and health['model']==modelid:break
  except (OSError,ValueError):pass
  time.sleep(2)
 else:raise TimeoutError('Model readiness timeout')
 def run(name,cmd,timeout=3600):
  manifest['status']=name;save()
  with (management/(name+'.log')).open('w') as log:result=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=timeout,**owned_options())
  if result.returncode:raise RuntimeError(name+' failed; inspect its log and retained report')
 if planner:
  run('rehearsal',planner)
  evaluation=json.loads((plan/'planning-evaluation.json').read_text())
  if evaluation['status']!='completed':raise RuntimeError('Rehearsal artifact is incomplete')
  execution+=['--max-calls',str(64-len(evaluation['calls']))];manifest['execution']=list(map(str,execution))
 run('execution',execution)
 artifact=resultdir/'results.json';report=json.loads(artifact.read_text())
 manifest.update(status='completed' if report['status']=='completed' else 'completed_with_agent_or_physical_failure',result=str(artifact),scores=[e.get('score') for e in report.get('episodes',[])])
except BaseException as exc:manifest.update(status='failed',error=repr(exc));raise
finally:
 if model is not None and model.poll() is None:
  model.send_signal(signal.SIGINT)
  try:model.wait(timeout=60)
  except subprocess.TimeoutExpired:
   model.terminate()
   try:model.wait(timeout=15)
   except subprocess.TimeoutExpired:model.kill();model.wait(timeout=15)
 if model is not None:
  manifest['model_shutdown']={'status':'stopped' if model.poll() is not None else 'running','returncode':model.poll()}
 save();print(json.dumps(manifest,indent=2))
