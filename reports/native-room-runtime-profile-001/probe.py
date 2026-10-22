"""Bounded observation of an existing live process, not a throughput benchmark."""
from pathlib import Path
import datetime,hashlib,json,os,subprocess,time
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
physical=ROOT/'reports/native-room-probe-transfer-003/execution/session/physical'
session=json.loads((physical.parent/'session.json').read_text());pid=session['owned_pid'];proc=Path('/proc')/str(pid)
initial=(proc/'stat').read_text().rsplit(')',1)[1].split();ticks=int(initial[19]);hz=os.sysconf('SC_CLK_TCK')
report=dict(status='sampling',scope=__doc__,native_pid=pid,native_start_ticks=ticks,actual_cpu_affinity=sorted(os.sched_getaffinity(pid)),clock_ticks_per_s=hz,
    limits=['One bounded running segment, not whole-workflow or larger-scale throughput','Device GPU readings include every GPU user; no per-process GPU utilization attribution','CPU affinity is an explicit runtime diagnostic, not an established crash repair','No simulation state, action or acceptance criteria changed'],samples=[],owner_session_id=session['session_id'],source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
start=time.monotonic()
try:
 for i in range(30):
  before=time.monotonic();s=(proc/'stat').read_text().rsplit(')',1)[1].split()
  if int(s[19])!=ticks:raise RuntimeError('Native process generation changed')
  raw=(physical/'progress.json').read_bytes();progress=json.loads(raw);name=f'progress-{i:03d}.json';(OUT/name).write_bytes(raw)
  gpu=subprocess.run(['nvidia-smi','--query-gpu=index,utilization.gpu,memory.used,memory.total,power.draw','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=5)
  report['samples'].append(dict(index=i,observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),elapsed_s=before-start,steps=progress['steps'],
    progress=name,progress_sha256=hashlib.sha256(raw).hexdigest(),world_count=len(progress['worlds']),native_cpu_ticks=int(s[11])+int(s[12]),
    gpu_query_returncode=gpu.returncode,gpu_device_csv=gpu.stdout.strip(),gpu_query_error=gpu.stderr.strip()))
  (OUT/'observation.json').write_text(json.dumps(report,indent=2)+'\n')
  time.sleep(max(0.,1.-(time.monotonic()-before)))
 report['status']='observed_segment';a,b=report['samples'][0],report['samples'][-1];seconds=b['elapsed_s']-a['elapsed_s']
 report['segment_summary']=dict(sample_count=len(report['samples']),wall_seconds=seconds,shared_physics_step_delta=b['steps']-a['steps'],
    shared_physics_steps_per_wall_s=(b['steps']-a['steps'])/seconds,
    native_process_cpu_seconds=(b['native_cpu_ticks']-a['native_cpu_ticks'])/hz,
    native_process_cpu_core_equivalents=(b['native_cpu_ticks']-a['native_cpu_ticks'])/hz/seconds,
    entire_workflow_throughput_established=False)
except BaseException as exc:report.update(status='observation_failed',error=repr(exc));raise
finally:
 report['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(OUT/'observation.json').write_text(json.dumps(report,indent=2)+'\n')
 print(report['status'],report.get('segment_summary'),flush=True)
