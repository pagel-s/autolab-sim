import hashlib,json,os,sys
from datetime import datetime,timezone
from pathlib import Path
from urllib.request import urlopen
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;sys.path.insert(0,str(ROOT))
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv
from labenv.cfps_action_codec_v1 import CFPSActionCodecV1
from labenv.cfps_structured_actor_v1 import public_projection,decision_messages,command_schema
from labenv.quantized_cpu_inference import NativeCPUModel
from labenv.owned_command import watch_parent
watch_parent()
def save(name,v):(OUT/name).write_text(json.dumps(v,indent=2,allow_nan=False)+'\n')
report=dict(status='running',started_utc=datetime.now(timezone.utc).isoformat(),model_inference_started=False,environment_step_calls=0,new_observations=0,scope='Actual native apply-template/tokenizer capacity preflight; no completion, assay or task execution.')
save('assessment.json',report)
try:
 env=CFPSLysateTransferEnv();obs,_=env.reset();public=json.loads(obs['public_json']);codec=CFPSActionCodecV1(public);projection=public_projection(public);messages=decision_messages(projection);schema=command_schema(codec)
 save('initial-public.json',public);save('projection.json',projection);save('response-schema.json',schema)
 model=NativeCPUModel(ROOT/'reports/local-cpu-quant-agent-002',OUT/'service-proof',root=ROOT)
 before=model.identity();requests=[]
 def call(method,path,payload=None):
  if path not in ('/props','/apply-template','/tokenize'):raise ValueError('No completion calls allowed')
  row=dict(index=len(requests),method=method,route=path,payload=payload,before=model.identity());requests.append(row);save('requests.json',requests)
  if method=='GET':
   with urlopen(model.base+path,timeout=30)as response:result=json.load(response)
  else:result=model.http(path,payload)
  row.update(response=result,after=model.identity());save('requests.json',requests)
  if row['before']!=row['after']:raise ValueError('Native service generation changed')
  return result
 props=call('GET','/props');template=call('POST','/apply-template',dict(messages=messages,chat_template_kwargs=dict(enable_thinking=False)));tokens=call('POST','/tokenize',dict(content=template['prompt'],add_special=False,parse_special=True))['tokens']
 capacity=int(model.runtime['native_command'][model.runtime['native_command'].index('--ctx-size')+1]);budget=512
 checks=dict(all_337_commands_preserved=len(codec.commands())==337,all_111_recipe_rows_preserved=len(projection['conditioning_table'])==111,actual_capacity_matches_command=props['default_generation_settings']['n_ctx']==capacity==16384,actual_prompt_tokens_are_exact_nonnegative_ints=bool(tokens)and all(type(t)is int and t>=0 for t in tokens),prompt_and_512_output_fit=len(tokens)+budget<=capacity,same_service_generation=before==model.identity(),only_template_metadata_and_token_routes=all(r['route']in('/props','/apply-template','/tokenize')for r in requests))
 sourcepaths=['labenv/cfps_gym_v1.py','labenv/cfps_action_codec_v1.py','labenv/cfps_structured_actor_v1.py','labenv/cfps_transfer_agent_v1.py','labenv/quantized_cpu_inference.py','reports/cfps-structured-context-preflight-001/probe.py']
 report.update(status='passed'if all(checks.values())else'failed',checks=checks,prompt_tokens=len(tokens),capacity=capacity,declared_output_tokens=budget,remaining_headroom=capacity-len(tokens)-budget,source_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()for name in sourcepaths},actual_service_identity=before,executable=sys.executable,executable_sha256=hashlib.sha256(Path(sys.executable).read_bytes()).hexdigest(),finished_utc=datetime.now(timezone.utc).isoformat())
except BaseException as exc:
 report.update(status='failed',error=repr(exc));raise
finally:save('assessment.json',report)
print({k:report.get(k)for k in('status','prompt_tokens','capacity','declared_output_tokens','remaining_headroom','model_inference_started')})
