"""Sequential, artifact-checked follow-ups; never overlap two Isaac applications."""
import argparse,hashlib,json,os,signal,subprocess,sys,time,urllib.request
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--service-pid',type=int,required=True);p.add_argument('--predecessor',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
rev='40c069824f4251a91eefaf281ebe4c544efd3e18';modelpath=ROOT/'.cache/models/models--Qwen--Qwen3-14B/snapshots'/rev
pidpath=Path('/proc')/str(a.service_pid);original_cmd=(pidpath/'cmdline').read_bytes();original_stat=(pidpath/'stat').read_text().split()[21]
if b'serve_local_quantized_agent.py' not in original_cmd or b'reports/agent-14b-server-001' not in original_cmd:raise RuntimeError('Unexpected predecessor model service')
paths=[ROOT/'scripts'/n for n in ('qualify_mobile_base.py','serve_local_quantized_agent.py','run_followup_queue.py','serve_native_visual_agent.py','run_full_cell_visual_agent.py','qualify_elastic_cell.py','plan_with_full_robot_rehearsal.py','run_support_reference.py')]+[ROOT/'labenv'/n for n in ('mobile_agent.py','choice_reasoning.py','mobile_science.py','elastic_process.py','elastic_instrument_backend.py')]+[ROOT/'benchmarks/full-cell-measurement-validity-qwen14b-thinking-v1.json']
paths += [ROOT/'integrations/arena'/n for n in ('scientific_interface.py','qualify_balance.py','balance_task.py')]
frozen={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths}
r=dict(status='waiting',started_at_utc=datetime.now(timezone.utc).isoformat(),predecessor=str(a.predecessor),source_sha256=frozen,jobs=[])
def save():
 t=out/'status.tmp';t.write_text(json.dumps(r,indent=2)+'\n');t.replace(out/'status.json')
def check():
 if any(hashlib.sha256(Path(x).read_bytes()).hexdigest()!=h for x,h in frozen.items()):raise RuntimeError('Queued follow-up implementation changed')
def run(name,cmd,timeout=1800):
 check();j=dict(name=name,command=list(map(str,cmd)),status='running');r['jobs'].append(j);save()
 with (out/(name+'.log')).open('w') as log:result=subprocess.run(cmd,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'},stdout=log,stderr=subprocess.STDOUT,timeout=timeout)
 j.update(returncode=result.returncode,status='completed' if result.returncode==0 else 'failed');save();return j
save();server=None
try:
 deadline=time.monotonic()+4*3600
 while True:
  previous=json.loads(a.predecessor.read_text())
  if previous['status']!='running':break
  if time.monotonic()>deadline:raise TimeoutError('Predecessor exceeded four-hour wait')
  time.sleep(10)
 if previous['status'] not in ('completed','completed_with_failures'):raise RuntimeError('Predecessor infrastructure failed; inspect before proceeding')
 # Batch writes terminal status before summarization; its GPU child is already reaped.
 check();r['status']='running';save()
 reference=ROOT/'reports/mobile-scientific-reference-001'
 j=run('mobile-scientific-reference',[ROOT/'vendor/IsaacLab/.venv/bin/python','-u',ROOT/'scripts/qualify_mobile_base.py','--arm','--dock','--pickup','--scientific-process','--config',ROOT/'benchmarks/mobile-manipulation-v1.json','--output',reference])
 artifact=reference/'qualification.json';j['artifact_status']=json.loads(artifact.read_text()).get('status') if artifact.exists() else 'missing';save()
 mobile=ROOT/'reports/runs/full-cell-mobile-agent-001'
 j=run('mobile-agent',[ROOT/'vendor/IsaacLab/.venv/bin/python','-u',ROOT/'scripts/qualify_mobile_base.py','--arm','--dock','--pickup','--scientific-process','--config',ROOT/'benchmarks/mobile-manipulation-v1.json','--output',mobile,'--agent-endpoint','http://127.0.0.1:8790/v1','--agent-model','qwen3-14b-nf4','--agent-revision',rev])
 artifact=mobile/'qualification.json'
 if not artifact.exists():artifact=mobile/'results.json'
 j['artifact_status']=json.loads(artifact.read_text()).get('status') if artifact.exists() else 'missing';save()
 if (pidpath/'cmdline').read_bytes()!=original_cmd or (pidpath/'stat').read_text().split()[21]!=original_stat:raise RuntimeError('Model service identity changed; refusing signal')
 os.kill(a.service_pid,signal.SIGINT)
 for _ in range(60):
  if not pidpath.exists():break
  time.sleep(1)
 else:raise RuntimeError('Original service did not stop gracefully')
 check()
 elasticout=ROOT/'reports/runs/full-cell-elastic-reference-001'
 j=run('full-cell-elastic-process',[ROOT/'vendor/IsaacLab/.venv/bin/python','-u',ROOT/'scripts/qualify_elastic_cell.py','--output',elasticout])
 result=elasticout/'results.json';j['artifact_status']=json.loads(result.read_text())['status'] if result.exists() else 'missing';save()
 arenaout=ROOT/'reports/arena-scientific-isolation-001'
 j=run('arena-independent-worlds',[ROOT/'vendor/IsaacLab-Arena/.venv/bin/python',ROOT/'integrations/arena/qualify_balance.py','--num-envs','16','--scientific-interface','--isolation','--output',arenaout])
 j['artifact_status']=json.loads((arenaout/'qualification.json').read_text())['status'] if (arenaout/'qualification.json').exists() else 'missing';save()
 cosmosrev='344d602b128d1bbdacb43b08d0a3626f46343e29';cosmosout=ROOT/'reports/cosmos-full-cell-server-001'
 vlog=(out/'cosmos-server.log').open('w')
 server=subprocess.Popen([str(ROOT/'.venv-cosmos3/bin/python'),'-u',str(ROOT/'scripts/serve_native_visual_agent.py'),'--model-id','cosmos3-edge-native','--model-path',str(ROOT/'.cache/models/models--nvidia--Cosmos3-Edge/snapshots'/cosmosrev),'--revision',cosmosrev,'--output',str(cosmosout)],cwd=ROOT,stdout=vlog,stderr=subprocess.STDOUT)
 r['cosmos_server_pid']=server.pid;save()
 for _ in range(180):
  if server.poll() is not None:raise RuntimeError('Native visual service failed to start')
  try:
   with urllib.request.urlopen('http://127.0.0.1:8792/health',timeout=2) as response:health=json.load(response)
   if health['model']=='cosmos3-edge-native' and health['status']=='ready':break
  except (OSError,ValueError):pass
  time.sleep(2)
 else:raise TimeoutError('Native visual service readiness timeout')
 for modality in ('instrument','vision'):
  destination=ROOT/'reports/runs'/('full-cell-cosmos-'+modality+'-001')
  cmd=[ROOT/'vendor/IsaacLab/.venv/bin/python','-u',ROOT/'scripts/run_full_cell_visual_agent.py','--domain','materials','--model-endpoint','http://127.0.0.1:8792/v1','--remote-model','cosmos3-edge-native','--remote-model-revision',cosmosrev,'--seed','631','--balance-support','shared','--public-affordances','--constrained-choices','--evidence-history','--max-calls','64','--output-token-cap','192','--output-dir',destination]
  if modality=='vision':cmd.append('--visual')
  j=run('cosmos-full-cell-'+modality,cmd)
  result=destination/'results.json';j['artifact_status']=json.loads(result.read_text())['status'] if result.exists() else 'missing';save()
 server.send_signal(signal.SIGINT);server.wait(timeout=60);server=None
 check();serverout=ROOT/'reports/agent-14b-server-thinking-001'
 log=(out/'thinking-server.log').open('w')
 server=subprocess.Popen([str(ROOT/'.venv-cosmos3/bin/python'),'-u',str(ROOT/'scripts/serve_local_quantized_agent.py'),'--thinking','--thought-token-cap','256','--model-id','qwen3-14b-nf4-thinking','--model-path',str(modelpath),'--revision',rev,'--output',str(serverout)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
 r['thinking_server_pid']=server.pid;save()
 for _ in range(180):
  if server.poll() is not None:raise RuntimeError('Thinking service failed to start')
  try:
   with urllib.request.urlopen('http://127.0.0.1:8790/health',timeout=2) as response:health=json.load(response)
   if health['model']=='qwen3-14b-nf4-thinking' and health['status']=='ready':break
  except (OSError,ValueError):pass
  time.sleep(2)
 else:raise TimeoutError('Thinking service readiness timeout')
 sys.path.insert(0,str(ROOT));from labenv.remote_model import RemoteTextModel
 probe=RemoteTextModel('http://127.0.0.1:8790/v1','qwen3-14b-nf4-thinking').infer([dict(role='user',content='A measurement was taken while a specimen was partly supported off the balance. Choose the valid next step: 0 accept that mass; 1 remove external support and reweigh. Explain briefly internally, then select the numbered choice.')],max_tokens=256,allowed_outputs=['{"choice": 0}','{"choice": 1}'])
 (out/'thinking-probe.json').write_text(json.dumps(probe,indent=2)+'\n')
 if json.loads(probe['text']) not in ({'choice':0},{'choice':1}) or probe['provider_usage']['completion_tokens_details']['reasoning_tokens']<=0:raise RuntimeError('Thinking/choice inference probe did not qualify')
 biology=ROOT/'reports/runs/full-cell-biology-thinking-001'
 j=run('thinking-biology',[ROOT/'vendor/IsaacLab/.venv/bin/python','-u',ROOT/'scripts/run_full_cell_agent.py','--domain','biology','--model-endpoint','http://127.0.0.1:8790/v1','--remote-model','qwen3-14b-nf4-thinking','--remote-model-revision',rev,'--seed','512','--public-affordances','--constrained-choices','--evidence-history','--output-token-cap','512','--output-dir',biology])
 result=biology/'results.json';j['artifact_status']=json.loads(result.read_text())['status'] if result.exists() else 'missing';save()
 fullplan=ROOT/'reports/planning/full-robot-rehearsal-001'
 j=run('full-robot-planning',[sys.executable,'-u',ROOT/'scripts/plan_with_full_robot_rehearsal.py','--model-endpoint','http://127.0.0.1:8790/v1','--remote-model','qwen3-14b-nf4-thinking','--output',fullplan],timeout=3600)
 planresult=fullplan/'planning-evaluation.json';pdata=json.loads(planresult.read_text()) if planresult.exists() else {};j['artifact_status']=pdata.get('status','missing');save()
 if pdata.get('status')=='completed':
  final=ROOT/'reports/runs/full-cell-whole-robot-rehearsal-001'
  j=run('full-robot-independent-execution',[ROOT/'vendor/IsaacLab/.venv/bin/python','-u',ROOT/'scripts/run_full_cell_agent.py','--domain','materials','--model-endpoint','http://127.0.0.1:8790/v1','--remote-model','qwen3-14b-nf4-thinking','--remote-model-revision',rev,'--seed','901','--balance-support','shared','--public-affordances','--constrained-choices','--evidence-history','--planning-record',fullplan/'public-planning.json','--output-token-cap','512','--max-calls',str(64-len(pdata['calls'])),'--output-dir',final])
  result=final/'results.json';j['artifact_status']=json.loads(result.read_text())['status'] if result.exists() else 'missing';save()
 j=run('thinking-comparison',[sys.executable,'-u',ROOT/'scripts/run_expansion_batch.py','--model-endpoint','http://127.0.0.1:8790/v1','--remote-model','qwen3-14b-nf4-thinking','--remote-model-revision',rev,'--spec',ROOT/'benchmarks/full-cell-measurement-validity-qwen14b-thinking-v1.json','--batch-id','qwen14b-thinking-20261020-v1','--skip-qualifications'],timeout=4*3600)
 result=ROOT/'reports/expansion/qwen14b-thinking-20261020-v1/status.json';j['artifact_status']=json.loads(result.read_text())['status'] if result.exists() else 'missing'
 r['status']='completed' if all(x.get('artifact_status') in ('passed','completed') and x['status']=='completed' for x in r['jobs']) else 'completed_with_failures'
except BaseException as exc:r.update(status='interrupted' if isinstance(exc,KeyboardInterrupt) else 'failed',error=repr(exc));raise
finally:
 r['finished_at_utc']=datetime.now(timezone.utc).isoformat();save()
 if server is not None and server.poll() is None:
  server.send_signal(signal.SIGINT)
  try:server.wait(timeout=30)
  except subprocess.TimeoutExpired:r['server_shutdown']='still_running';save()
