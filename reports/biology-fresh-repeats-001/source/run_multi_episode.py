"""Physical multi-sample acceptance through the public API; no sample teleporting."""
import argparse,faulthandler,gzip,json,sys,traceback
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.provenance import source_manifest

def policy(env):
 def act(**a):
  r=env.step(a)
  if r[-1]['outcome']!='accepted':raise RuntimeError(str(r[-1]))
  return r[-1]
 obs=env.observe()
 for sample in obs['samples']:
  h=sample['handle'];act(action='inspect',sample=h)
  for step in obs['task']['steps']:
   if 'capability' in step:
    device=obs['task']['capability_bindings'][step['capability']][0]
    act(action='pick',sample=h);act(action='place',sample=h,destination=device)
    j=act(action='start_job',sample=h,step=step['id'],device=device)['job_id']
    act(action='await_job',job=j);act(action='read_result',job=j)
   elif step.get('skill')=='place':
    act(action='pick',sample=h);act(action='place',sample=h,destination=sample['archive_destination'])

def main():
 faulthandler.dump_traceback_later(600,repeat=True)
 p=argparse.ArgumentParser();p.add_argument('--config',default='configs/materials.multi.environment.json');p.add_argument('--seed',type=int,default=301);a=p.parse_args()
 c=load_scenario(a.config);out=ROOT/'reports/campaign-physics'/f'{Path(a.config).stem}-{a.seed}';out.mkdir(parents=True,exist_ok=True)
 manifest=source_manifest()
 from labenv.isaac_backend import IsaacBackend
 if c['samples'][0]['type']=='plate384_carrier':
  from labenv.biology_backend import BiologyBackend as IsaacBackend
 env=LabEnvironment(c,IsaacBackend(render_dir=out));report={'status':'running'}
 (out/'episode.json').write_text(json.dumps(report))
 try:
  env.reset(seed=a.seed);policy(env);report=env.evaluator_report();report['status']='passed' if report['success'] else 'failed'
 except Exception as exc:
  traceback.print_exc()
  try:report=env.evaluator_report()
  except Exception:pass
  report.update(status='failed',harness_error=repr(exc))
 finally:
  report['provenance']=manifest;report['configuration']=c
  with gzip.open(out/'episode.json.gz','wt') as f:json.dump(report,f)
  summary={k:v for k,v in report.items() if k not in ('results','agent_trace')}
  summary['full_evidence']='episode.json.gz'
  (out/'episode.json').write_text(json.dumps(summary,indent=2)+'\n')
  faulthandler.cancel_dump_traceback_later()
  print('MULTI',report['status'],flush=True);env.close()
if __name__=='__main__':main()
