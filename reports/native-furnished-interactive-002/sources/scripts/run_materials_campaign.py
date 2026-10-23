"""Reference acquisition baseline; public observations and laboratory API only."""
import argparse,gzip,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.materials_campaign import MaterialsCampaign,RecordedMaterialsBackend
from labenv.baseline import run_policy

class PublicTrial:
 def __init__(self,c):self.c=c;self.values={}
 def observe(self):return self.c.observe()['laboratory']
 def step(self,a):
  _,info=self.c.step(dict(action='lab_action',command=a))
  r=info['laboratory_response']
  if 'result' in r[-1]:self.values.update(r[-1]['result'])
  return r

def main():
 p=argparse.ArgumentParser();p.add_argument('--physics',action='store_true');p.add_argument('--budget',type=int,default=8);p.add_argument('--split',default='development');p.add_argument('--seed',type=int,default=401);a=p.parse_args()
 if a.physics:
  from labenv.isaac_backend import IsaacBackend
  backend=IsaacBackend()
 else:backend=RecordedMaterialsBackend()
 c=MaterialsCampaign(backend,split=a.split,seed=a.seed,budget=a.budget);scores={}
 out=ROOT/'reports/campaigns'
 out.mkdir(parents=True,exist_ok=True)
 result={};error=None
 try:
  for candidate in c.observe()['candidates'][:a.budget]:
   c.step(dict(action='select',candidate=candidate['id']));trial=PublicTrial(c);run_policy(trial)
   scores[candidate['id']]=trial.values['author_reported_toughness_J']/trial.values['mass_kg']
   curve=trial.values['curve']
   c.step(dict(action='analyze',candidate=candidate['id'],peak_force_N=max(r[2] for r in curve),acquisition_duration_s=curve[-1][0]-curve[0][0]))
   print('Completed',candidate['id'],flush=True)
  best=max(scores,key=scores.get);_,result=c.step(dict(action='submit',candidate=best,score_J_per_kg=scores[best]));print(result)
 except Exception as exc:
  error=repr(exc)
 finally:
  report=c.report();report['reference_policy']='first candidates, no learned acquisition';report['result']=result;report['error']=error
  if error and c.env_ready:report['failed_trial']=c.env.evaluator_report()
  name=f'materials-{a.split}-{a.seed}-{"physics" if a.physics else "contract"}'
  with gzip.open(out/(name+'.json.gz'),'wt') as f:json.dump(report,f)
  summary={k:v for k,v in report.items() if k not in ('trials','trace')}
  summary['full_evidence']=name+'.json.gz'
  (out/(name+'.json')).write_text(json.dumps(summary,indent=2)+'\n')
  print('MATERIALS',result,error,flush=True)
  c.close()
if __name__=='__main__':main()
