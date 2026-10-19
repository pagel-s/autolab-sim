"""Public-observation baseline for finite recorded-position mapping."""
import argparse,gzip,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.semiconductor_campaign import SemiconductorCampaign
from labenv.provenance import source_manifest

def policy(env):
 def act(**a):
  o,i=env.step(a)
  if i['outcome']!='accepted':raise RuntimeError(i)
  return o,i
 points=env.observe()['positions'];films=sorted({p['film'] for p in points.values()})
 # Sample evenly spaced source rows, not by hidden gain.
 per_film=env.observe()['remaining_measurements']//len(films)
 for f in films:
  ids=[k for k,p in points.items() if p['film']==f]
  for j in range(per_film):
   k=ids[j*(len(ids)-1)//max(1,per_film-1)]
   act(action='position',pose=k)
   _,i=env.step(dict(action='contact'))
   if i['outcome']!='accepted':
    act(action='position',pose=k);act(action='contact')
   act(action='illumination',enabled=False);act(action='acquire')
   act(action='illumination',enabled=True);act(action='acquire');act(action='read_result')
 obs=env.observe();pred={}
 for k,p in points.items():
  available=[m for m in obs['measurements'] if points[m]['film']==p['film']]
  # Geometry uses raw source XY coordinates only, without physical-unit claims.
  nearest=min(available,key=lambda m:sum((points[m]['source_pose'][d]-p['source_pose'][d])**2 for d in ('X Pose','Y Pose')))
  pred[k]=obs['measurements'][nearest]
 return act(action='submit',predictions=pred)[1]

def main():
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=701);p.add_argument('--contact-fault',action='store_true');p.add_argument('--physics',action='store_true');a=p.parse_args()
 backend=None
 manifest=source_manifest()
 if a.physics:
  from labenv.probe_backend import ProbeBackend
  backend=ProbeBackend(contact_fault=a.contact_fault)
 env=SemiconductorCampaign(seed=a.seed,contact_fault=a.contact_fault and backend is None,backend=backend)
 result={};error=None
 try:result=policy(env)
 except Exception as exc:error=repr(exc)
 finally:
  out=ROOT/'reports/campaigns';out.mkdir(exist_ok=True,parents=True);name=f'semiconductor-{a.seed}-{"recovery" if a.contact_fault else "nominal"}-{"physics" if a.physics else "contract"}'
  with gzip.open(out/(name+'.json.gz'),'wt') as f:json.dump(dict(trace=env.trace,result=result,backend=backend.report() if backend else None,error=error,backend_errors=env.backend_errors,provenance=manifest),f)
  (out/(name+'.json')).write_text(json.dumps(dict(evidence_mode='isaac_contact' if a.physics else 'contract_test',error=error,full_evidence=name+'.json.gz',**result),indent=2)+'\n')
  print(result,error,flush=True)
  if backend:backend.close()
if __name__=='__main__':main()
