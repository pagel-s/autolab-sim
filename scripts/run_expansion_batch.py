"""GPU-owned batch runner for biology, mobile qualification and frozen comparisons.

By default one worker runs every job sequentially. Each repeated --worker GPU=ENDPOINT
adds a concurrent worker that owns one GPU and its own model server, so seeded
sampling stays reproducible and no lab waits on another lab's inference.
"""
import argparse,hashlib,json,os,queue,subprocess,sys,threading,time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--model-path');p.add_argument('--model-endpoint');p.add_argument('--remote-model');p.add_argument('--remote-model-revision');p.add_argument('--spec',type=Path,default=ROOT/'benchmarks/full-cell-planning-transfer-v1.json');p.add_argument('--batch-id',required=True);p.add_argument('--skip-qualifications',action='store_true');p.add_argument('--skip-mobile',action='store_true')
p.add_argument('--worker',action='append',default=[],metavar='GPU=ENDPOINT',help='Concurrent worker: physical GPU index and its model server URL ending /v1; repeat per GPU')
a=p.parse_args()
if a.worker:
    if a.model_path or a.model_endpoint:p.error('--worker replaces --model-path and --model-endpoint')
    if not (a.remote_model and a.remote_model_revision):p.error('Remote model and revision required')
    try:workers=[dict(gpu=str(int(gpu)),endpoint=endpoint) for gpu,endpoint in (w.split('=',1) for w in a.worker)]
    except ValueError:p.error('--worker must be GPU=ENDPOINT, e.g. 1=http://127.0.0.1:8791/v1')
    if len({w['gpu'] for w in workers})!=len(workers) or len({w['endpoint'] for w in workers})!=len(workers):p.error('Each worker needs its own GPU and model server')
else:
    if bool(a.model_path)==bool(a.model_endpoint):p.error('Select exactly one model path or endpoint')
    if a.model_endpoint and not (a.remote_model and a.remote_model_revision):p.error('Remote model and revision required')
    workers=[dict(gpu=None,endpoint=a.model_endpoint)]
def model_args(worker):
    return ['--model-path',a.model_path] if a.model_path else ['--model-endpoint',worker['endpoint'],'--remote-model',a.remote_model,'--remote-model-revision',a.remote_model_revision]
python=Path(os.environ.get('AUTOLAB_ISAAC_PYTHON',ROOT/'vendor/IsaacLab/.venv/bin/python'))
out=ROOT/'reports/expansion'/a.batch_id;out.mkdir(parents=True,exist_ok=False)
spec=json.loads(a.spec.read_text());report=dict(status='running',started_at_utc=datetime.now(timezone.utc).isoformat(),spec=spec,workers=workers,spec_sha256=hashlib.sha256(a.spec.read_bytes()).hexdigest(),jobs=[],comparisons=[])
runtime_scripts=['run_expansion_batch.py','run_full_cell_agent.py','plan_with_gpu_rehearsal.py','workflow_runtime.py','recorded_materials.py','recorded_biology.py','recorded_biology_controls.py']
frozen_paths=sorted({*(ROOT/'scripts'/name for name in runtime_scripts),*ROOT.glob('labenv/*.py'),*ROOT.glob('configs/**/*.json'),a.spec.resolve()})
frozen_sources={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in frozen_paths}
report['runtime_source_sha256']={str(Path(path).relative_to(ROOT)) if Path(path).is_relative_to(ROOT) else path:digest for path,digest in frozen_sources.items()}
def assert_sources_frozen():
    changed=[path for path,digest in frozen_sources.items() if not Path(path).exists() or hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest]
    if changed:raise RuntimeError('Frozen experiment source changed during batch: '+', '.join(changed))
environment={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'}
lock=threading.RLock()
def save():
    with lock:
        tmp=out/'status.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'status.json')
def run(name,script,args,worker):
    assert_sources_frozen()
    command=[str(python),'-u',str(ROOT/'scripts'/script),*map(str,args)]
    entry=dict(name=name,command=command,gpu=worker['gpu'],status='running')
    with lock:report['jobs'].append(entry);save()
    start=time.monotonic()
    env=environment if worker['gpu'] is None else {**environment,'CUDA_VISIBLE_DEVICES':worker['gpu'],'AUTOLAB_GPU':worker['gpu']}
    with (out/(name+'.log')).open('w') as log:
        try:
            result=subprocess.run(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,timeout=1800)
            entry.update(status='completed' if result.returncode==0 else 'failed',returncode=result.returncode)
        except subprocess.TimeoutExpired:entry.update(status='failed',error='30-minute timeout')
    entry['wall_seconds']=time.monotonic()-start;save();print(name,entry['status'],flush=True)
    return entry
def run_case(case,condition,seed,worker):
    name=case['id']+'-'+condition+('' if seed is None else f'-s{seed}');plan=out/name
    sampling=lambda temperature:['--temperature',temperature,'--sample-seed',seed] if temperature else []
    job=run(name+'-planning','plan_with_gpu_rehearsal.py',[*model_args(worker),'--condition',condition,'--max-calls',spec['planning_call_cap'],'--output',plan,*sampling(spec.get('planning_temperature',0))],worker)
    plan_file=plan/'planning-evaluation.json'
    if job['status']!='completed' or not plan_file.exists():return
    planning=json.loads(plan_file.read_text())
    if planning['status']!='completed':
        job['status']='failed';job['artifact_status']=planning['status'];save();return
    consumed=len(planning['calls'])
    destination=ROOT/'reports/runs'/('full-cell-'+a.batch_id+'-'+name)
    args=['--domain','materials',*model_args(worker),'--seed',case['seed'],'--fault',case['fault'],'--public-affordances','--constrained-choices','--max-calls',spec['model_call_cap_total']-consumed,'--output-token-cap',spec['output_token_cap_per_call'],'--planning-record',plan/'public-planning.json','--output-dir',destination]
    if case['swap_materials']:args+=['--swap-materials']
    if spec.get('evidence_history',False):args+=['--evidence-history']
    if case.get('balance_support'):args+=['--balance-support',case['balance_support']]
    if case.get('weigh_all_first',spec.get('weigh_all_first',False)):args+=['--weigh-all-first']
    args+=sampling(spec.get('execution_temperature',0))
    execution=run(name+'-execution','run_full_cell_agent.py',args,worker)
    if not (destination/'results.json').exists():return
    result=json.loads((destination/'results.json').read_text())
    if result['status']!='completed':execution['status']='failed';execution['artifact_status']=result['status']
    episodes=result.get('episodes',[]);ep=episodes[0] if episodes else {};calls=planning['calls']+ep.get('calls',[])
    with lock:
        report['comparisons'].append(dict(case=case['id'],condition=condition,sample_seed=seed,gpu=worker['gpu'],run=str(destination.relative_to(ROOT)),status=result['status'],score=ep.get('score'),model_calls_total=len(calls),input_tokens_total=sum(c['input_tokens'] for c in calls),output_tokens_total=sum(c['output_tokens'] for c in calls),inference_seconds_total=sum(c['seconds'] for c in calls),rehearsal_batches=planning.get('rehearsal_batches',0),rehearsal_wall_seconds=planning['wall_seconds'],execution_wall_seconds=execution['wall_seconds']))
        save()
free=queue.Queue()
for worker in workers:free.put(worker)
def scheduled(task):
    worker=free.get()
    try:run_case(*task,worker)
    finally:free.put(worker)
save()
try:
    if not a.skip_qualifications:
        if not a.skip_mobile:run('mobile','qualify_mobile_base.py',[],workers[0])
        run('biology','run_full_cell_agent.py',['--domain','biology',*model_args(workers[0]),'--seed','511','--public-affordances','--constrained-choices','--output-dir',ROOT/'reports/runs'/('full-cell-biology-'+a.batch_id)],workers[0])
    # Greedy specs keep one repetition; sampled specs repeat every case/condition once per seed.
    seeds=spec.get('sample_seeds',[None])
    if (spec.get('planning_temperature',0) or spec.get('execution_temperature',0)) and None in seeds:
        raise ValueError('Sampled decoding requires explicit sample_seeds')
    tasks=[(case,condition,seed) for case in spec['cases'] for condition in spec['conditions'] for seed in seeds]
    pool=ThreadPoolExecutor(max_workers=len(workers))
    try:
        for future in [pool.submit(scheduled,task) for task in tasks]:future.result()
    except BaseException:
        pool.shutdown(cancel_futures=True);raise
    pool.shutdown()
    # Completion order depends on worker timing; record in specification order.
    order={(c['id'],k,s):i for i,(c,k,s) in enumerate(tasks)}
    with lock:report['comparisons'].sort(key=lambda r:order[(r['case'],r['condition'],r['sample_seed'])])
    report['status']='completed' if all(j['status']=='completed' for j in report['jobs']) else 'completed_with_failures'
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    report['finished_at_utc']=datetime.now(timezone.utc).isoformat();save()
    subprocess.run([str(python),str(ROOT/'scripts/summarize_expansion.py'),str(out/'status.json')],cwd=ROOT,check=False)
