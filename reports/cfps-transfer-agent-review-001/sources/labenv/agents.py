"""Policies consume only public observations, action schemas and responses."""
import json
import random
import time
from .environment import ACTION_FIELDS

def action_menu(obs):
    """Enumerate syntactically valid choices; do NOT mask failed preconditions."""
    menu=[]
    for sample in obs['samples']:
        h=sample['handle']
        menu += [dict(action=a,sample=h) for a in ('inspect','pick')]
        menu += [dict(action='place',sample=h,destination=d) for d in obs['destinations']]
        for s in obs['task']['steps']:
            for d in obs['task']['capability_bindings'].get(s.get('capability'),[]):
                menu.append(dict(action='start_job',sample=h,step=s['id'],device=d))
    for j in obs['jobs']:
        menu += [dict(action=a,job=j) for a in ('await_job','read_result')]
    if any(d.get('availability_windows') for d in obs['devices'].values()):
        menu += [dict(action='wait',seconds=s) for s in (10,60,600,3600)]
    menu.append(dict(action='stop'))
    return menu

def key(action): return json.dumps(action,sort_keys=True)

def state(obs,info):
    sample=obs['samples'][0]
    return json.dumps([[s['id'] for s in obs['task']['steps']],sample['identity_verified'],sample['reported_location'],
        sample['placement_status'],sample['completed_steps'],{j:{k:v for k,v in job.items() if k in ('device','step','state','result_read')} for j,job in obs['jobs'].items()},
        info.get('code')=='identity uncertain: inspect again or quarantine'],sort_keys=True)

class QPolicy:
    def __init__(self,table):self.table=table
    def choose(self,obs,info):
        if len(obs['samples'])!=1:raise ValueError('legacy Q policy supports one sample only')
        values=self.table.get(state(obs,info),{})
        menu=action_menu(obs)
        return max(menu,key=lambda a:values.get(key(a),0.))

class LocalLLM:
    def __init__(self,model_path):
        from .measurement_tools import PublicMeasurementStore
        self.measurements=PublicMeasurementStore()
        import torch
        import transformers
        from transformers import AutoTokenizer, AutoModelForCausalLM
        self.torch=torch
        self.tokenizer=AutoTokenizer.from_pretrained(model_path,local_files_only=True)
        self.model=AutoModelForCausalLM.from_pretrained(model_path,local_files_only=True,
            torch_dtype=torch.float16,attn_implementation='sdpa').to('cuda').eval()
        self.metadata=dict(model='Qwen/Qwen2.5-1.5B-Instruct',revision='989aa7980e4cf806f80c7fef2b1adb7bc71aa306',
            transformers=transformers.__version__,torch=torch.__version__,device=torch.cuda.get_device_name(0),
            decoding='greedy',max_new_tokens=128)
        self.generations=[]
        self.history=[]

    def choose(self,obs,info):
        # No plans, solver outputs, fault labels or evaluator state enter prompts.
        system=('You operate a laboratory robot through JSON actions. Complete the task steps in dependency order, '
                'then archive the sample. Inspect identity before handling. A place action releases the sample even '
                'when placement is rejected; recover by picking and placing again. Start a job only at its device. '
                'Await running jobs before moving the sample. Read completed results. If identity remains uncertain, stop. '
                'Choose exactly one action from choices. Return only that action as a JSON object, no prose.')
        prompt=json.dumps(dict(observation=obs,last_response=self.measurements.feedback(info),recent_actions=self.history[-5:],choices=action_menu(obs)),separators=(',',':'))
        inputs=self.tokenizer.apply_chat_template([dict(role='system',content=system),dict(role='user',content=prompt)],
            tokenize=True,add_generation_prompt=True,return_tensors='pt',return_dict=True).to('cuda')
        start=time.monotonic()
        with self.torch.inference_mode():
            output=self.model.generate(**inputs,max_new_tokens=128,do_sample=False,pad_token_id=self.tokenizer.eos_token_id)
        raw=self.tokenizer.decode(output[0,inputs['input_ids'].shape[-1]:],skip_special_tokens=True)
        record=dict(system=system,prompt=prompt,raw=raw,seconds=time.monotonic()-start)
        self.generations.append(record)
        try:action=json.loads(raw.strip())
        except ValueError:action={'action':'invalid_model_output'}
        self.history.append(action)
        return action

def rollout(client,policy):
    obs=client.observe();info={};trace=[]
    for _ in range(obs['actions_remaining']):
        action=policy.choose(obs,info)
        obs,reward,done,truncated,info=client.step(action)
        trace.append(dict(action=action,reward=reward,info=info))
        if done or truncated:break
    return dict(success=info.get('code')=='task_completed',actions=len(trace),
                rejections=sum(t['info']['outcome']=='rejected' for t in trace),
                results_read=len({t['action'].get('job') for t in trace if t['action'].get('action')=='read_result' and t['info']['outcome']=='accepted'}),trace=trace)
