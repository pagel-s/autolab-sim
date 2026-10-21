"""Sequential GPU ownership for biology, mobile qualification and frozen comparison."""
import argparse,hashlib,json,os,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--model-path');p.add_argument('--model-endpoint');p.add_argument('--remote-model');p.add_argument('--remote-model-revision');p.add_argument('--spec',type=Path,default=ROOT/'benchmarks/full-cell-planning-transfer-v1.json');p.add_argument('--batch-id',required=True);p.add_argument('--skip-qualifications',action='store_true');p.add_argument('--skip-mobile',action='store_true');a=p.parse_args()
if bool(a.model_path)==bool(a.model_endpoint):p.error('Select exactly one model path or endpoint')
if a.model_endpoint and not (a.remote_model and a.remote_model_revision):p.error('Remote model and revision required')
model_args=['--model-path',a.model_path] if a.model_path else ['--model-endpoint',a.model_endpoint,'--remote-model',a.remote_model,'--remote-model-revision',a.remote_model_revision]
python=ROOT/'vendor/IsaacLab/.venv/bin/python'
out=ROOT/'reports/expansion'/a.batch_id;out.mkdir(parents=True,exist_ok=False)
spec=json.loads(a.spec.read_text());report=dict(status='running',started_at_utc=datetime.now(timezone.utc).isoformat(),spec=spec,spec_sha256=hashlib.sha256(a.spec.read_bytes()).hexdigest(),jobs=[],comparisons=[])
runtime_scripts=['run_expansion_batch.py','run_full_cell_agent.py','plan_with_gpu_rehearsal.py','workflow_runtime.py','recorded_materials.py','recorded_biology.py','recorded_biology_controls.py']
frozen_paths=sorted({*(ROOT/'scripts'/name for name in runtime_scripts),*ROOT.glob('labenv/*.py'),*ROOT.glob('configs/**/*.json'),a.spec.resolve()})
frozen_sources={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in frozen_paths}
report['runtime_source_sha256']={str(Path(path).relative_to(ROOT)) if Path(path).is_relative_to(ROOT) else path:digest for path,digest in frozen_sources.items()}
def assert_sources_frozen():
    changed=[path for path,digest in frozen_sources.items() if not Path(path).exists() or hashlib.sha256(Path(path).read_bytes()).hexdigest()!=digest]
    if changed:raise RuntimeError('Frozen experiment source changed during batch: '+', '.join(changed))
environment={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'}
def save():
    tmp=out/'status.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'status.json')
def run(name,script,args):
    assert_sources_frozen()
    command=[str(python),'-u',str(ROOT/'scripts'/script),*map(str,args)]
    entry=dict(name=name,command=command,status='running');report['jobs'].append(entry);save();start=time.monotonic()
    with (out/(name+'.log')).open('w') as log:
        try:
            result=subprocess.run(command,cwd=ROOT,env=environment,stdout=log,stderr=subprocess.STDOUT,timeout=1800)
            entry.update(status='completed' if result.returncode==0 else 'failed',returncode=result.returncode)
        except subprocess.TimeoutExpired:entry.update(status='failed',error='30-minute timeout')
    entry['wall_seconds']=time.monotonic()-start;save();print(name,entry['status'],flush=True)
    return entry
save()
try:
    if not a.skip_qualifications:
        if not a.skip_mobile:run('mobile','qualify_mobile_base.py',[])
        run('biology','run_full_cell_agent.py',['--domain','biology',*model_args,'--seed','511','--public-affordances','--constrained-choices','--output-dir',ROOT/'reports/runs'/('full-cell-biology-'+a.batch_id)])
    # Greedy specs keep one repetition; sampled specs repeat every case/condition once per seed.
    seeds=spec.get('sample_seeds',[None])
    if (spec.get('planning_temperature',0) or spec.get('execution_temperature',0)) and None in seeds:
        raise ValueError('Sampled decoding requires explicit sample_seeds')
    for case in spec['cases']:
        for condition in spec['conditions']:
            for seed in seeds:
                name=case['id']+'-'+condition+('' if seed is None else f'-s{seed}');plan=out/name
                sampling=lambda temperature:['--temperature',temperature,'--sample-seed',seed] if temperature else []
                job=run(name+'-planning','plan_with_gpu_rehearsal.py',[*model_args,'--condition',condition,'--max-calls',spec['planning_call_cap'],'--output',plan,*sampling(spec.get('planning_temperature',0))])
                plan_file=plan/'planning-evaluation.json'
                if job['status']!='completed' or not plan_file.exists():continue
                planning=json.loads(plan_file.read_text())
                if planning['status']!='completed':
                    job['status']='failed';job['artifact_status']=planning['status'];save();continue
                consumed=len(planning['calls'])
                destination=ROOT/'reports/runs'/('full-cell-'+a.batch_id+'-'+name)
                args=['--domain','materials',*model_args,'--seed',case['seed'],'--fault',case['fault'],'--public-affordances','--constrained-choices','--max-calls',spec['model_call_cap_total']-consumed,'--output-token-cap',spec['output_token_cap_per_call'],'--planning-record',plan/'public-planning.json','--output-dir',destination]
                if case['swap_materials']:args+=['--swap-materials']
                if spec.get('evidence_history',False):args+=['--evidence-history']
                if case.get('balance_support'):args+=['--balance-support',case['balance_support']]
                if case.get('weigh_all_first',spec.get('weigh_all_first',False)):args+=['--weigh-all-first']
                args+=sampling(spec.get('execution_temperature',0))
                execution=run(name+'-execution','run_full_cell_agent.py',args)
                if not (destination/'results.json').exists():continue
                result=json.loads((destination/'results.json').read_text())
                if result['status']!='completed':execution['status']='failed';execution['artifact_status']=result['status']
                episodes=result.get('episodes',[]);ep=episodes[0] if episodes else {};calls=planning['calls']+ep.get('calls',[])
                report['comparisons'].append(dict(case=case['id'],condition=condition,sample_seed=seed,run=str(destination.relative_to(ROOT)),status=result['status'],score=ep.get('score'),model_calls_total=len(calls),input_tokens_total=sum(c['input_tokens'] for c in calls),output_tokens_total=sum(c['output_tokens'] for c in calls),inference_seconds_total=sum(c['seconds'] for c in calls),rehearsal_batches=planning.get('rehearsal_batches',0),rehearsal_wall_seconds=planning['wall_seconds'],execution_wall_seconds=execution['wall_seconds']))
                save()
    report['status']='completed' if all(j['status']=='completed' for j in report['jobs']) else 'completed_with_failures'
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    report['finished_at_utc']=datetime.now(timezone.utc).isoformat();save()
    subprocess.run([str(python),str(ROOT/'scripts/summarize_expansion.py'),str(out/'status.json')],cwd=ROOT,check=False)
