"""Prepared-plate campaign: observation-only transport and global normalization.

Contract mode tests orchestration; --physics selects actual contact execution.
Repeated reads are never counted as new biological replicates.
"""
import argparse,gzip,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.symbolic_backend import SymbolicBackend
from recorded_biology_controls import ControlledPlate,normalize
from labenv.provenance import source_manifest
from labenv.biology_scoring import score_submission

class ControlledBiologyBackend(SymbolicBackend):
 def reset(self,c,seed,fault,advance,record):
  super().reset(c,seed,fault,advance,record)
  self.sources={s['id']:ControlledPlate(s.get('providers',{}).get('read',c['providers']['read'])['lysate']) for s in c['samples']}
 def result(self,sid,step,jid,device):
  if step=='read':return self.sources[sid].result(sid,jid)
  return dict(sample_id=sid,job_id=jid,provenance='synthetic_debug',programmed_duration_s=self.config['providers'][step]['duration_s'])

def campaign_policy(env):
 results=[];waits=0;placement_recoveries=0
 def act(**a):
  nonlocal placement_recoveries
  r=env.step(a)
  for _ in range(2):
   if a['action']!='place' or r[-1].get('code')!='physical placement unverified':break
   pick=env.step(dict(action='pick',sample=a['sample']))
   if pick[-1]['outcome']!='accepted':raise RuntimeError(pick[-1])
   placement_recoveries+=1;r=env.step(a)
  if r[-1]['outcome']!='accepted':raise RuntimeError(r[-1])
  return r[-1]
 for sample in env.observe()['samples']:
  h=sample['handle'];act(action='inspect',sample=h)
  for step in env.observe()['task']['steps']:
   if 'capability' in step:
    d=env.observe()['task']['capability_bindings'][step['capability']][0]
    act(action='pick',sample=h);act(action='place',sample=h,destination=d)
    while env.observe()['devices'][d]['status']=='unavailable':
     now=env.observe()['elapsed_s']
     end=next(b for a,b in env.observe()['devices'][d]['availability_windows'] if a<=now<b)
     act(action='wait',seconds=min(3600,end-now));waits+=1
    jid=act(action='start_job',sample=h,step=step['id'],device=d)['job_id']
    act(action='await_job',job=jid)
    data=act(action='read_result',job=jid)['result']
    if 'formulations' in data:results.append(data)
   elif step.get('skill')=='place':
    act(action='pick',sample=h);act(action='place',sample=h,destination=sample['archive_destination'])
 # Only public completed measurements enter this analysis.
 def vals(row):return [r['fluorescence_au'] for r in row['readings'] if r['quality']=='reported']
 ori=next(p for p in results if p['lysate']=='ORI')
 reference=vals(next(r for r in ori['formulations'] if r['role']=='reference'))
 ref_bg=vals(next(r for r in ori['formulations'] if r['role']=='background'))
 ranking=[]
 for plate in results:
  background=vals(next(r for r in plate['formulations'] if r['role']=='background'))
  for row in plate['formulations']:
   if row['role']!='formulation':continue
   ranking.append(dict(formulation=row['id'],lysate=plate['lysate'],**normalize(vals(row),background,reference,ref_bg,shared_background=plate['lysate']=='ORI')))
 return dict(ranking=sorted(ranking,key=lambda r:r['mean'],reverse=True),wait_actions=waits,placement_recoveries=placement_recoveries,
             normalization='global ORI denominator; local lysate background',
             limitation='Sequential baseline; no independent repeat generation or optimization of makespan.')

def main():
 p=argparse.ArgumentParser();p.add_argument('--physics',action='store_true');p.add_argument('--seed',type=int,default=501);p.add_argument('--config',default='configs/biology.multi.environment.json');a=p.parse_args()
 c=load_scenario(ROOT/a.config)
 manifest=source_manifest()
 if a.physics:
  from labenv.biology_backend import BiologyBackend
  backend=BiologyBackend(render_dir=ROOT/'reports/campaign-physics'/f'biology-{a.seed}-{Path(a.config).stem}')
 else:backend=ControlledBiologyBackend()
 env=LabEnvironment(c,backend);out=ROOT/'reports/campaigns';out.mkdir(exist_ok=True,parents=True)
 variant='' if Path(a.config).name=='biology.multi.environment.json' else '-'+Path(a.config).stem
 name=f'biology-{a.seed}{variant}-{"physics" if a.physics else "contract"}'
 analysis={};report={'success':False};error=None
 try:
  env.reset(seed=a.seed);analysis=campaign_policy(env);report=env.evaluator_report()
  ranking=analysis['ranking']
  submission=dict(ranking=[r['formulation'] for r in ranking],mean_yields={r['formulation']:r['mean'] for r in ranking},
      mean_standard_errors={r['formulation']:r['mean_standard_error'] for r in ranking},independent_repeat_requests=[r['formulation'] for r in ranking if r['n']<3])
  released=[t['response'][-1]['result'] for t in report['agent_trace'] if 'result' in t['response'][-1]]
  analysis['submission']=submission;analysis['scientific_score']=score_submission(released,submission)
 except Exception as exc:
  error=repr(exc)
  try:report=env.evaluator_report()
  except Exception:pass
 finally:
  with gzip.open(out/(name+'.json.gz'),'wt') as f:json.dump(dict(episode=report,analysis=analysis,configuration=c,provenance=manifest),f)
  summary=dict(success=report['success'],error=error,backend=backend.evidence_mode,full_evidence=name+'.json.gz',**analysis)
  (out/(name+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
  print(dict(success=report['success'],error=error,ranked=len(analysis.get('ranking',[])),wait_actions=analysis.get('wait_actions')),flush=True)
  env.close()
if __name__=='__main__':main()
