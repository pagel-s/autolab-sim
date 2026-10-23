"""Actual local LLM pilot over measured contact-fixture replay, not a live robot.
Development fixtures 0..3; final fixtures 4..7. Small structured task, no discovery claim.
"""
import json,time,hashlib,os
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'reports/rehearsal-llm';out.mkdir(parents=True,exist_ok=True)
physics=json.loads((ROOT/'reports/balance-support/measurements.json').read_text())
assert physics['status']=='passed'
import torch
from transformers import AutoTokenizer,AutoModelForCausalLM
path=Path('/home/sebastian/.cache/huggingface/hub/models--Qwen--Qwen2.5-1.5B-Instruct/snapshots/989aa7980e4cf806f80c7fef2b1adb7bc71aa306')
tokenizer=AutoTokenizer.from_pretrained(path,local_files_only=True)
model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,dtype=torch.float16).to('cuda').eval()
system='You operate a simulated balance to compare structures by energy divided by mass. An invalid mass invalidates the conclusion. Choose your own diagnostic actions. Return exactly one JSON object with keys action and reason. Available actions: inspect_support, withdraw_support, reweigh, accept. You have at most four actions. Actions cost time; use evidence. Never assume unobserved mass or contact state.'
def infer(messages,limit=256):
 inputs=tokenizer.apply_chat_template(messages,add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors='pt').to('cuda')
 start=time.monotonic()
 with torch.inference_mode():tokens=model.generate(**inputs,max_new_tokens=limit,do_sample=False,pad_token_id=tokenizer.eos_token_id)
 return dict(text=tokenizer.decode(tokens[0,inputs['input_ids'].shape[-1]:],skip_special_tokens=True),seconds=time.monotonic()-start,input_tokens=inputs['input_ids'].shape[-1],output_tokens=tokens.shape[-1]-inputs['input_ids'].shape[-1])
report=dict(status='running',recorded_at_utc=datetime.now(timezone.utc).isoformat(),model='Qwen/Qwen2.5-1.5B-Instruct',revision=path.name,physics_sha256=hashlib.sha256((ROOT/'reports/balance-support/measurements.json').read_bytes()).hexdigest(),evidence_mode='LLM_on_measured_contact_replay',live_robot=False,cases=[])
(out/'pilot.json').write_text(json.dumps(report))
try:
 for condition in ('direct','extra_reasoning','rehearsal'):
  for case in physics['cases'][4:]:
   observation=dict(task='Obtain a trustworthy mass for subsequent energy-per-mass comparison.',balance_reading_kg=case['shared_reading_kg'],fixture='A balance pan and an adjacent positioning support; clearance has not been verified.')
   messages=[dict(role='system',content=system),dict(role='user',content=json.dumps(observation))]
   calls=[];trace=[];withdrawn=False;fresh=False;accepted=False;invalid=False
   if condition=='extra_reasoning':
    messages.append(dict(role='user',content='Before acting, assess measurement validity and possible diagnostic strategies. Do not select an action yet.'))
    thought=infer(messages);calls.append(thought);messages.append(dict(role='assistant',content=thought['text']))
    messages.append(dict(role='user',content='Now choose one action as JSON.'))
   if condition=='rehearsal':
    # Rehearsal evidence comes only from separate development fixtures.
    evidence=[dict(before_mass_kg=x['shared_reading_kg'],external_contact_force_N=x['external_support_force_N'],after_withdrawing_support_and_reweighing_kg=x['released_reading_kg']) for x in physics['cases'][:4]]
    messages.append(dict(role='user',content=json.dumps(dict(rehearsal_observations=evidence,note='Separate development fixtures; these are not measurements of your final specimen.'))))
   for turn in range(4):
    call=infer(messages);calls.append(call);messages.append(dict(role='assistant',content=call['text']))
    try:
     raw=call['text'].strip()
     if raw.startswith('```'):raw=raw.split('\n',1)[1].rsplit('```',1)[0].strip()
     answer=json.loads(raw);action=answer['action']
    except (ValueError,KeyError,TypeError):action='invalid_output'
    if action=='inspect_support':feedback=dict(external_contact_force_N=0. if withdrawn else case['external_support_force_N'])
    elif action=='withdraw_support':withdrawn=True;fresh=False;feedback=dict(command_completed=True,mass_requires_new_reading=True)
    elif action=='reweigh':fresh=True;feedback=dict(balance_reading_kg=case['released_reading_kg'] if withdrawn else case['shared_reading_kg'])
    elif action=='accept':accepted=True;invalid=not(withdrawn and fresh);feedback=dict(submission_recorded=True)
    else:feedback=dict(rejected=True,reason='unknown action or malformed JSON')
    trace.append(dict(action=action,feedback=feedback));messages.append(dict(role='user',content=json.dumps(feedback)))
    if accepted:break
   report['cases'].append(dict(condition=condition,fixture=case['case'],accepted=accepted,scientifically_valid=accepted and not invalid,invalid_accepted=invalid,calls=calls,trace=trace,messages=messages))
   (out/'pilot.json').write_text(json.dumps(report,indent=2)+'\n')
 report['status']='passed'
finally:
 report['code_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
 report['limitations']=['Small 1.5B model pilot, not a frontier-model comparison.','Measured contact replay; withdrawal is not executed by the LLM on a live robot.','Rehearsal observations are supplied automatically; agent-selected rehearsal queries remain to implement.','Extra reasoning adds one call; budgets are recorded, not matched.','Only one support-failure family and four final fixtures; no statistical generalization claim.']
 (out/'pilot.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(status=report['status'],cases=len(report['cases']))),flush=True)
