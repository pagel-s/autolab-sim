"""Serialize final native provenance, coupled process and repaired-controller study."""
import argparse,fcntl,hashlib,json,os,signal,subprocess,sys,time,urllib.request
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
sources={str(x.relative_to(ROOT)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [*ROOT.glob('labenv/*.py'),*ROOT.glob('scripts/*.py'),*ROOT.glob('configs/**/*.json'),*ROOT.glob('benchmarks/*.json')]}
state=dict(status='running',started_at_utc=datetime.now(timezone.utc).isoformat(),source_sha256=sources,jobs=[])
def save():
 t=out/'status.tmp';t.write_text(json.dumps(state,indent=2)+'\n');t.replace(out/'status.json')
def run(name,cmd,timeout=7200):
 if any(hashlib.sha256((ROOT/k).read_bytes()).hexdigest()!=v for k,v in sources.items()):raise RuntimeError('Final validation source changed')
 job=dict(name=name,command=list(map(str,cmd)),status='running');state['jobs'].append(job);save()
 with (out/(name+'.log')).open('w') as log:r=subprocess.run(cmd,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'},stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
 job.update(returncode=r.returncode,status='completed' if r.returncode==0 else 'failed');save()
 if r.returncode:raise RuntimeError(name+' failed; inspect retained evidence')
save();server=None;lock=None
try:
 run('cosmos-provenance',[sys.executable,ROOT/'scripts/run_lab_experiment.py','--scenario','materials','--cosmos','--run-id','cosmos-provenance-qualification-003'])
 sidecar=ROOT/'reports/runs/cosmos-provenance-qualification-003/visual-adapter.json'
 metadata=json.loads(sidecar.read_text())
 if metadata['source_sha256']!=sources['scripts/run_full_cell_visual_agent.py'] or not metadata['visual']:raise RuntimeError('Native adapter provenance does not match executed source')
 lock=(ROOT/'reports/.lab-gpu-owner.lock').open('a');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 run('pickup-final-controller',[ROOT/'vendor/IsaacLab/.venv/bin/python',ROOT/'scripts/qualify_motion_recovery.py','--recorded-run',ROOT/'reports/runs/full-cell-qwen14b-thinking-remaining-b-20261021-v1-clear-b-rehearsal','--output',ROOT/'reports/motion-recovery-applied-003','--current-controller','--placement-retries','1'])
 regression=json.loads((ROOT/'reports/motion-recovery-applied-003/qualification.json').read_text())
 if regression['status']!='passed':raise RuntimeError('Final pickup regression did not qualify')
 run('elastic-final-controller',[ROOT/'vendor/IsaacLab/.venv/bin/python',ROOT/'scripts/qualify_elastic_cell.py','--output',ROOT/'reports/runs/full-cell-elastic-reference-006'])
 elastic=json.loads((ROOT/'reports/runs/full-cell-elastic-reference-006/results.json').read_text())
 if not elastic['episodes'][0]['score']['scientifically_valid']:raise RuntimeError('Final coupled elastic workflow did not qualify')
 revision='40c069824f4251a91eefaf281ebe4c544efd3e18';model='qwen3-14b-nf4-thinking'
 with (out/'model.log').open('w') as log:
  server=subprocess.Popen([ROOT/'.venv-cosmos3/bin/python','-u',ROOT/'scripts/serve_local_quantized_agent.py','--thinking','--thought-token-cap','256','--model-id',model,'--revision',revision,'--model-path',ROOT/'.cache/models/models--Qwen--Qwen3-14B/snapshots'/revision,'--output',ROOT/'reports/agent-14b-server-final-002'],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 state['owned_model_pid']=server.pid;save()
 for _ in range(180):
  if server.poll() is not None:raise RuntimeError('Final model deployment failed')
  try:
   with urllib.request.urlopen('http://127.0.0.1:8790/health',timeout=2) as response:health=json.load(response)
   if health['status']=='ready' and health['model']==model:break
  except (OSError,ValueError):pass
  time.sleep(2)
 else:raise TimeoutError('Model readiness timeout')
 state['deployment']=health;save()
 run('final-controller-comparison',[sys.executable,ROOT/'scripts/run_expansion_batch.py','--model-endpoint','http://127.0.0.1:8790/v1','--remote-model',model,'--remote-model-revision',revision,'--spec',ROOT/'benchmarks/full-cell-final-controller-20261021-v2.json','--batch-id','final-controller-20261021-v2','--skip-qualifications'])
 comparison=ROOT/'reports/expansion/final-controller-20261021-v2/status.json'
 data=json.loads(comparison.read_text())
 if data['status']!='completed' or len(data['comparisons'])!=12:raise RuntimeError('Final comparison incomplete')
 run('scientific-failure-audit',[sys.executable,ROOT/'scripts/audit_study_outcomes.py',comparison,'--output',ROOT/'reports/expansion/final-controller-20261021-v2/failure-audit.json'])
 state['status']='completed'
except BaseException as exc:state.update(status='interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed',error=repr(exc));raise
finally:
 if server is not None and server.poll() is None:
  server.send_signal(signal.SIGINT)
  try:server.wait(timeout=60)
  except subprocess.TimeoutExpired:server.terminate();server.wait(timeout=15)
 if server is not None:state['owned_model_shutdown']=dict(stopped=server.poll() is not None,returncode=server.poll())
 if lock is not None:lock.close()
 state['finished_at_utc']=datetime.now(timezone.utc).isoformat();save()
 subprocess.run([sys.executable,ROOT/'scripts/check_lab_readiness.py','--local'],cwd=ROOT,check=False)
