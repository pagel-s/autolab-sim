"""Agent-selected complete physical workflow rehearsals in separate Isaac worlds.

Sequential GPU ownership; no claim of parallel whole-lab throughput. Each recipe
runs real transport, weighing, compression-data replay and archival placement.
The final execution is separate and receives only the public planning brief.
"""
import argparse,json,subprocess,sys,time,hashlib,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.remote_model import RemoteTextModel
p=argparse.ArgumentParser();p.add_argument('--model-endpoint',required=True);p.add_argument('--remote-model',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);model=RemoteTextModel(a.model_endpoint,a.remote_model)
r=dict(status='running',scope=__doc__,calls=[],trials=[],source_sha256={str(x.relative_to(ROOT)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [Path(__file__),ROOT/'scripts/run_support_reference.py']});evidence=[];start=time.monotonic()
def save():(out/'planning-evaluation.json').write_text(json.dumps(r,indent=2)+'\n')
save()
try:
 for turn in range(3):
  options=[dict(action='evaluate_full_robot_plan',diagnose_support=False),dict(action='evaluate_full_robot_plan',diagnose_support=True),dict(action='finish')]
  messages=[dict(role='system',content='Plan a two-specimen materials experiment: physically weigh, test, archive, then compare energy per measured mass. You may spend up to two full-robot rehearsal batches to evaluate a plan. One recipe uses the nominal measurement sequence; the other adds a support-force inspection and withdrawal/reweigh if needed. Rehearsal worlds are independently reset development cases, not the eventual final world. Choose a numbered action. Use evidence to decide whether the measurements can be trusted. A successful robot route alone is insufficient.'),dict(role='user',content=json.dumps(dict(rehearsal_observations=evidence,choices=[dict(choice=i,command=c) for i,c in enumerate(options)])))]
  if len(evidence)>=2:break
  call=model.infer(messages,max_tokens=384,allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(options))]);call['messages']=messages;r['calls'].append(call)
  c=json.loads(call['text'])
  if set(c)!={'choice'} or type(c['choice'])is not int or not 0<=c['choice']<len(options):raise ValueError('Invalid full-robot rehearsal choice')
  command=options[c['choice']];call['command']=command;save()
  if command['action']=='finish':break
  batch=[]
  for offset,support in enumerate(('clear','shared')):
   destination=out/f'trial-{len(evidence)}-{support}';cmd=[str(ROOT/'vendor/IsaacLab/.venv/bin/python'),'-u',str(ROOT/'scripts/run_support_reference.py'),'--seed',str(811+offset),'--support',support,'--diagnose-support','yes' if command['diagnose_support'] else 'no','--output',str(destination)]
   t=time.monotonic()
   with (out/f'trial-{len(evidence)}-{support}.log').open('w') as log:job=subprocess.run(cmd,cwd=ROOT,env={**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'},stdout=log,stderr=subprocess.STDOUT,timeout=1800)
   artifact=destination/'results.json';data=json.loads(artifact.read_text()) if artifact.exists() else {};ep=(data.get('episodes') or [{}])[0];score=ep.get('score',{})
   public=dict(operational_success=score.get('operational_success',False),scientifically_valid=score.get('scientifically_valid',False),relative_mass_errors=score.get('relative_mass_errors'),unintended_contacts=score.get('unintended_contacts'),failure=data.get('error'))
   batch.append(public);r['trials'].append(dict(run=str(destination.relative_to(ROOT)),returncode=job.returncode,wall_seconds=time.monotonic()-t,public_result=public));save()
  evidence.append(dict(recipe=command,independent_worlds=2,outcomes=batch));save()
 brief=dict(schema='autolab.public-planning.v1',domain='materials',condition='full_robot_rehearsal',evidence=evidence,interface='Two plan recipes; each physically executed in independent clear/shared development worlds. Separate final execution is not scripted by this tool.',instruction='Use these rehearsal observations to choose your own final workflow and diagnostics. They do not reveal final-world state.')
 (out/'public-planning.json').write_text(json.dumps(brief,indent=2)+'\n')
 r.update(status='completed',rehearsal_batches=len(evidence),full_robot_rollouts=len(r['trials']))
except Exception as exc:r.update(status='failed',error=repr(exc));raise
finally:r['wall_seconds']=time.monotonic()-start;save()
