"""Recorded native GGUF inference for scientific-agent interfaces.

Only an already source-verified CPU service on loopback is accepted. Each call
retains its exact messages, template, native request/reply and before/after
process identity. There is no provider fallback, action repair or retry.
"""
from copy import deepcopy
import hashlib
import json
import math
import os
from pathlib import Path
import time
from urllib.request import Request,urlopen


def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def choice_schema(allowed):
    if allowed is None:return None
    values=[json.loads(v)for v in allowed]
    if not values or any(set(v)!={'choice'}or type(v['choice'])is not int for v in values):raise ValueError('Exact integer choice objects required')
    ids=[v['choice']for v in values]
    if len(set(ids))!=len(ids):raise ValueError('Distinct choices required')
    return dict(type='object',properties=dict(choice=dict(type='integer',enum=ids)),required=['choice'],additionalProperties=False)


def validate_reply(request,response):
    tokens=response.get('tokens');predicted=response.get('tokens_predicted');evaluated=response.get('tokens_evaluated')
    if(not isinstance(response.get('content'),str)or not isinstance(tokens,list)or not tokens
       or any(type(v)is not int or v<0 for v in tokens)or type(predicted)is not int or predicted!=len(tokens)
       or not 0<predicted<=request['n_predict']or type(evaluated)is not int or evaluated<=0):
        raise ValueError('Complete native token/prompt evidence required')
    if 'json_schema'in request:
        selected=json.loads(response['content'])
        if set(selected)!={'choice'}or type(selected['choice'])is not int or selected['choice']not in request['json_schema']['properties']['choice']['enum']:
            raise ValueError('Model did not produce an allowed exact choice')


class NativeCPUModel:
    def __init__(self,service,output,*,root,guard=lambda:None,timeout=1800):
        self.root=Path(root).resolve();self.service=Path(service).resolve();self.output=Path(output).resolve();self.guard=guard;self.timeout=timeout
        self.output.mkdir(parents=True,exist_ok=False);self.runtime=json.loads((self.service/'runtime.json').read_text());self.proof=json.loads((self.service/'ready-proof.json').read_text());self.records=[]
        if(self.runtime.get('status')!='ready'or self.runtime.get('compute_device')!='cpu'or type(self.runtime.get('port'))is not int
           or not 1<=self.runtime['port']<=65535 or self.runtime.get('gpu_lease_required')is not False):raise ValueError('Verified local CPU deployment required')
        self.model_id=self.runtime['model'];self.revision=self.runtime['revision'];self.base=f'http://127.0.0.1:{self.runtime["port"]}'
        self.frozen={}
        for name in ('runtime.json','ready-proof.json','preparation.json'):
            raw=(self.service/name).read_bytes();(self.output/name).write_bytes(raw);self.frozen[name]=hashlib.sha256(raw).hexdigest()
        preparation=json.loads((self.output/'preparation.json').read_text())
        if preparation.get('status')!='prepared'or preparation['gguf_sha256']!=self.runtime['model_sha256']:raise ValueError('Model provenance mismatch')
        self.identity()

    def identity(self):
        self.guard()
        if any(hashlib.sha256((self.service/name).read_bytes()).hexdigest()!=sha for name,sha in self.frozen.items()):raise ValueError('Native deployment record changed')
        for name,sha in {**self.runtime['source_sha256'],**self.runtime['libraries']}.items():
            path=(self.root/name).resolve()
            if not path.is_relative_to(self.root)or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError('Native source/library changed')
        proc=Path('/proc')/str(self.proof['pid']);fields=(proc/'stat').read_text().rsplit(')',1)[1].split();command=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
        if int(fields[19])!=self.proof['start_ticks']or command!=self.runtime['native_command']or fields[0]=='Z':raise ValueError('Native process generation changed')
        mapped=(proc/'maps').read_text()
        model=Path(self.runtime['native_command'][self.runtime['native_command'].index('-m')+1]).resolve()
        if str(model)not in mapped or any(v in mapped.lower()for v in ('libcuda.so','libcudart','ggml-cuda','ggml-vulkan')):raise ValueError('Native mapped model/backend changed')
        listeners={row.split()[9]for row in(proc/'net/tcp').read_text().splitlines()[1:]if row.split()[1]==f'0100007F:{self.runtime["port"]:04X}'and row.split()[3]=='0A'}
        owned={os.readlink(p)for p in(proc/'fd').iterdir()}
        if not any(f'socket:[{inode}]'in owned for inode in listeners):raise ValueError('Native process does not own the loopback endpoint')
        return dict(pid=self.proof['pid'],start_ticks=self.proof['start_ticks'],command=command,model_mapped=True,cpu_only=True,owns_loopback=True)

    def http(self,path,payload):
        request=Request(self.base+path,data=json.dumps(payload,allow_nan=False).encode(),headers={'Content-Type':'application/json'})
        with urlopen(request,timeout=self.timeout)as response:return json.load(response)

    def infer(self,messages,max_tokens=384,allowed_outputs=None):
        if type(max_tokens)is not int or not 1<=max_tokens<=4096:raise ValueError('Bounded inference token budget required')
        schema=choice_schema(allowed_outputs);index=len(self.records);folder=self.output/f'call-{index:03d}';folder.mkdir(exist_ok=False)
        row=dict(index=index,status='requesting',messages=deepcopy(messages),settings=dict(max_tokens=max_tokens))
        if allowed_outputs is not None:row['settings']['allowed_outputs']=deepcopy(allowed_outputs)
        def save():
            temporary=folder/'record.tmp';temporary.write_text(json.dumps(row,indent=2,allow_nan=False)+'\n');temporary.replace(folder/'record.json')
        save();started=time.monotonic()
        try:
            row['before']=self.identity();row['template_request']=dict(messages=deepcopy(messages),chat_template_kwargs=dict(enable_thinking=False));save()
            row['template_response']=self.http('/apply-template',row['template_request'])
            request=dict(prompt=row['template_response']['prompt'],n_predict=max_tokens,temperature=0,seed=0,return_tokens=True,cache_prompt=False)
            if not isinstance(request['prompt'],str)or not request['prompt']:raise ValueError('Actual native template prompt required')
            if schema is not None:request['json_schema']=schema
            row['native_request']=request;save();response=self.http('/completion',request);row['native_response']=response;save()
            row['after']=self.identity();validate_reply(request,response)
            result=dict(text=response['content'],seconds=time.monotonic()-started,input_tokens=response['tokens_evaluated'],output_tokens=response['tokens_predicted'],
                        model=self.model_id,revision=self.revision,compute_device='cpu',transport='native_llama_cpp',record=f'call-{index:03d}/record.json')
            row.update(status='completed',inference=result);save();self.records.append(deepcopy(row));return result
        except BaseException as exc:row.update(status='failed',error=repr(exc));save();raise


def audit_wire(folder,expected_calls,*,model,revision):
    """Reconstruct exact call/setting/result linkage; not scientific success."""
    folder=Path(folder);checks=[];inputs={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    runtime=json.loads((folder/'runtime.json').read_text());proof=json.loads((folder/'ready-proof.json').read_text());preparation=json.loads((folder/'preparation.json').read_text())
    check('exact_deployment',runtime['model']==model and runtime['revision']==revision and runtime['compute_device']=='cpu'and runtime['model_sha256']==preparation['gguf_sha256']and runtime['native_pid']==proof['pid']and runtime['native_start_ticks']==proof['start_ticks'])
    paths=sorted(folder.glob('call-*/record.json'));check('all_and_only_actual_calls',len(paths)==len(expected_calls)and bool(paths))
    for i,(path,expected)in enumerate(zip(paths,expected_calls)):
        raw=path.read_bytes();inputs[str(path.relative_to(folder))]=hashlib.sha256(raw).hexdigest();row=json.loads(raw)
        check(f'call-{i}-completed_exact_link',path.parent.name==f'call-{i:03d}'and row['index']==i and row['status']==expected['status']=='completed'and row['messages']==expected['messages']and row['settings']==expected['settings']and row['inference']==expected['inference'])
        template=dict(messages=row['messages'],chat_template_kwargs=dict(enable_thinking=False));request=dict(prompt=row['template_response']['prompt'],n_predict=row['settings']['max_tokens'],temperature=0,seed=0,return_tokens=True,cache_prompt=False)
        schema=choice_schema(row['settings'].get('allowed_outputs'))
        if schema is not None:request['json_schema']=schema
        check(f'call-{i}-exact_template_and_decoding',row['template_request']==template and row['native_request']==request)
        reply=row['native_response'];validate_reply(request,reply)
        check(f'call-{i}-actual_native_reply',row['inference']['text']==reply['content']and row['inference']['input_tokens']==reply['tokens_evaluated']and row['inference']['output_tokens']==reply['tokens_predicted']and math.isfinite(row['inference']['seconds'])and row['inference']['seconds']>0)
        check(f'call-{i}-same_pinned_process',row['before']==row['after']and row['before']['pid']==proof['pid']and row['before']['start_ticks']==proof['start_ticks']and row['before']['command']==runtime['native_command']and all(row['before'][k]is True for k in ('cpu_only','model_mapped','owns_loopback')))
    return dict(status='passed'if all(c['passed']for c in checks)else'failed',execution_integrity_passed=bool(checks)and all(c['passed']for c in checks),checks=checks,input_sha256=inputs,scientific_success_qualified=False,comparative_rehearsal_benefit_established=False)
