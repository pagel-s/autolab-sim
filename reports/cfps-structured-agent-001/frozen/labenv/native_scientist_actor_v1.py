"""Bounded real-model scientific choices; no motion, repair or private state.

Decision-stepped simulation: the caller holds the native physics clock at a
released decision boundary during inference. Wall time and physical time remain
separate. Only a selected, context-bound exact skill may be returned to Arena.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import time
from .native_skill_protocol import SKILLS
from .native_control_audit import contains_private_fields

MAX_DECISIONS=14
MAX_TOKENS=64
TASK={
 'objective':'Obtain a scientifically defensible elastic strain energy per unit mass for this specimen, then archive it, or stop unresolved if the available evidence is insufficient.',
 'domain':'A bounded synthetic 8-percent elastic assay; no fracture, empirical material discovery or general robot policy claim.',
 'clock':'Physics is held at each released decision boundary while the local model chooses. Wall/inference time is reported separately; this is not realtime autonomy.',
 'budget':{'decisions':MAX_DECISIONS,'tokens_per_decision':MAX_TOKENS,'rules':'Every choice, including idle or a refused request, consumes one decision. No retry, automatic scientific repair or forced finalization.'},
 'interface':'Choose one registered skill using the full supplied menu. The robot executes its existing bounded motion skills. An observation being current does not certify its accuracy.'}
SYSTEM='You are the scientific decision maker in a simulated laboratory. Use only the supplied public evidence. Select one registered skill. Return exactly one JSON object with the integer key choice. No recovery instruction or action will be inserted for you.'

class DecisionBudgetExhausted(RuntimeError):pass
class DecisionContextChanged(RuntimeError):pass


def rollout_failure_status(error, actor_status):
 """The upstream runner wraps policy exceptions; require the real cause chain."""
 chain=[];current=error
 while current is not None and id(current)not in chain:
  chain.append(id(current))
  if isinstance(current,DecisionBudgetExhausted)and actor_status=='unresolved_budget':return 'unresolved_budget'
  if isinstance(current,DecisionContextChanged)and actor_status=='unresolved_stale_reply':return 'unresolved_stale_reply'
  current=current.__cause__ or current.__context__
 if actor_status=='model_error':return 'model_error'
 return None


def digest(value):
 return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def private_keys(value):
 if isinstance(value,dict):return bool(set(value)&{'true_body_mass_kg','scientific_valid','evaluation','reward'})or any(private_keys(v)for v in value.values())
 if isinstance(value,list):return any(private_keys(v)for v in value)
 return False


def check_context(value):
 if set(value)!={'world','event_count','step','observation'}:raise ValueError('Exact public decision context required')
 if type(value['world'])is not int or value['world']!=0:raise ValueError('This bounded qualification owns exactly native world0')
 if type(value['event_count'])is not int or value['event_count']<0 or type(value['step'])is not int or value['step']<0:raise ValueError('Exact nonnegative event and step counters required')
 observation=value['observation']
 if contains_private_fields(observation)or private_keys(observation):raise ValueError('Evaluator state is not public scientific evidence')
 if observation.get('terminal')or not (observation.get('ready_to_start')or observation.get('awaiting_action')):raise ValueError('Inference requires a released native decision boundary')
 if type(observation.get('epoch'))is not int or observation['epoch']<1:raise ValueError('Actual native episode epoch required')
 if observation.get('actions')!=[dict(id=i,name=name)for i,(name,_)in enumerate(SKILLS)]:raise ValueError('Every registered native skill must remain available')
 digest(value)
 return value


class NativeScientistActor:
 def __init__(self,model,output,*,task=None):
  self.model=model;self.output=Path(output);self.output.parent.mkdir(parents=True,exist_ok=True)
  self.task=deepcopy(TASK if task is None else task)
  if self.task!=TASK:raise ValueError('Bounded native actor task/budgets must match the declared contract')
  self.record=dict(schema_version='native-scientist-actor-1',status='ready',task=self.task,clock_policy='decision_boundary_hold',decisions=[],deliveries=[],calls=[])
  self.save()
 def save(self):
  self.record['calls']=deepcopy(self.model.records)
  temporary=self.output.with_suffix('.tmp');temporary.write_text(json.dumps(self.record,indent=2,allow_nan=False)+'\n');temporary.replace(self.output)
 def choose(self,context,current_context):
  context=deepcopy(check_context(context))
  if len(self.record['decisions'])>=MAX_DECISIONS:
   self.record['status']='unresolved_budget';self.save();raise DecisionBudgetExhausted('Declared native decision budget exhausted; no extra action inserted')
  index=len(self.record['decisions']);observation=context['observation'];key=digest(context)
  history=[dict(request_id=r['request_id'],choice=r.get('choice'),status=r['status'])for r in self.record['decisions']]
  payload=dict(task=self.task,request=dict(id=f'native-world-0-epoch-{observation["epoch"]}-request-{index}',world=0,epoch=observation['epoch'],event_count=context['event_count']),public_observation=observation,prior_choices=history)
  messages=[dict(role='system',content=SYSTEM),dict(role='user',content=json.dumps(payload,sort_keys=True,allow_nan=False))]
  row=dict(index=index,request_id=payload['request']['id'],world=0,epoch=observation['epoch'],event_count=context['event_count'],step_before=context['step'],observation_sha256=digest(observation),context_sha256=key,observation=observation,messages=messages,status='requesting')
  self.record['decisions'].append(row);self.record['status']='awaiting_model';self.save();started=time.monotonic()
  try:
   result=self.model.infer(messages,max_tokens=MAX_TOKENS,allowed_outputs=[json.dumps({'choice':i},sort_keys=True)for i in range(len(SKILLS))])
   row['inference']=deepcopy(result)
   try:after=deepcopy(check_context(current_context()))
   except ValueError as exc:
    row['status']='discarded_context_changed';self.record['status']='unresolved_stale_reply';row['after_validation_error']=repr(exc)
    raise DecisionContextChanged('Native context became invalid during inference; reply not delivered')from exc
   row['step_after']=after['step'];row['context_after_sha256']=digest(after)
   if row['context_after_sha256']!=key:
    row['status']='discarded_context_changed';self.record['status']='unresolved_stale_reply';raise DecisionContextChanged('Native context changed during inference; reply not delivered')
   choice=json.loads(result['text'])
   if not isinstance(choice,dict)or set(choice)!={'choice'}or type(choice['choice'])is not int or not 0<=choice['choice']<len(SKILLS):raise ValueError('Actual model reply is not an exact registered skill choice')
   row.update(choice=choice['choice'],status='selected');self.record['status']='selected';return choice['choice']
  except BaseException as exc:
   if row['status']=='requesting':row['status']='failed';self.record['status']='model_error'
   row['error']=repr(exc);raise
  finally:
   row['wall_seconds']=time.monotonic()-started;self.save()
 def delivered(self,decision,receipt):
  if type(decision)is not int or not 0<=decision<len(self.record['decisions']):raise ValueError('Known selected decision required')
  row=self.record['decisions'][decision]
  if row['status']!='selected'or any(r['decision_index']==decision for r in self.record['deliveries']):raise ValueError('A selected decision is delivered at most once')
  if any(receipt.get(k)!=row[k]for k in('world','epoch'))or receipt.get('code')!=row['choice']:raise ValueError('Native delivery does not match the actual model choice')
  self.record['deliveries'].append(dict(decision_index=decision,request_id=row['request_id'],world=receipt['world'],epoch=receipt['epoch'],code=receipt['code'],step=receipt['step'],event_count=receipt['event_count'],receipt=deepcopy(receipt)));self.save()
 def finish(self,status):self.record['status']=status;self.save()
