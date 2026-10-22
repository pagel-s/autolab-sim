"""Local native Cosmos/Qwen visual action service, with disclosed choice grammar."""
import argparse,base64,hashlib,io,json,time,sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from labenv.model_choice import parse_model_choice
p=argparse.ArgumentParser();p.add_argument('--thinking',choices=['on','off'],default='off');p.add_argument('--decoding',choices=('greedy','sampled'),default='greedy');p.add_argument('--seed',type=int,default=4301);p.add_argument('--thought-token-cap',type=int,default=768);p.add_argument('--model-path',required=True);p.add_argument('--model-id',required=True);p.add_argument('--revision',required=True);p.add_argument('--port',type=int,default=8792);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if not 0<=a.thought_token_cap<=2048:p.error('thought-token-cap must be 0..2048')
a.output.mkdir(parents=True,exist_ok=False);source=Path(__file__).read_bytes();(a.output/'source.py').write_bytes(source)
parser_source=(Path(__file__).resolve().parents[1]/'labenv/model_choice.py').read_bytes();(a.output/'model_choice.py').write_bytes(parser_source)
r=dict(choice_parser_sha256=hashlib.sha256(parser_source).hexdigest(),choice_parsing='Explicit integer choice; optional auxiliary action is preserved and checked by the controller',status='loading',model=a.model_id,revision=a.revision,source_sha256=hashlib.sha256(source).hexdigest(),thinking=a.thinking=='on',thought_token_cap=a.thought_token_cap if a.thinking=='on' else None,decoding=a.decoding,base_seed=a.seed,prompt_layout='helpful-assistant system role; media before user text; explicit reasoning format',quantization=None,calls=0)
def save():
 t=a.output/'runtime.tmp';t.write_text(json.dumps(r,indent=2)+'\n');t.replace(a.output/'runtime.json')
save()
try:
 from labenv.gpu_lease import GpuLease,watch_owning_parent
 lease=GpuLease.from_environment(Path(__file__).resolve().parents[1]/'reports/.lab-gpu-owner.lock',legacy_flock=True)
 if lease.inherited_fd is not None:lease.acquire();r['gpu_lease']=lease.metadata()
 else:r['gpu_lease_scope']='Standalone service: launcher must own GPU lease'
 watch_owning_parent()
 for name in ('gpu_lease.py','choice_reasoning.py','cosmos_prompt.py'):
  raw=(Path(__file__).resolve().parents[1]/'labenv'/name).read_bytes();(a.output/name).write_bytes(raw);r[name+'_sha256']=hashlib.sha256(raw).hexdigest()
 save()
 import torch
 from PIL import Image
 from transformers import AutoModelForImageTextToText,AutoProcessor,LogitsProcessorList
 from labenv.choice_reasoning import ReasonThenChoice
 from labenv.cosmos_prompt import messages_for_cosmos
 model=AutoModelForImageTextToText.from_pretrained(a.model_path,local_files_only=True,dtype=torch.bfloat16,device_map={'':0}).eval()
 processor=AutoProcessor.from_pretrained(a.model_path,local_files_only=True);tokenizer=processor.tokenizer
 r.update(status='ready',allocated_bytes=torch.cuda.memory_allocated(),model_footprint_bytes=model.get_memory_footprint(),gpu=torch.cuda.get_device_name(0));save()
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def reply(self,status,data):
   data=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
  def do_GET(self):self.reply(200,r) if self.path=='/health' else self.reply(404,{'error':'Unknown route'})
  def do_POST(self):
   if self.path!='/v1/chat/completions':return self.reply(404,{'error':'Unknown route'})
   try:
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=8000000:raise ValueError('Invalid request size')
    body=json.loads(self.rfile.read(n));cap=body.get('max_tokens',192)
    expected_temperature=.6 if a.decoding=='sampled' else 0
    if body['model']!=a.model_id or body.get('temperature',0)!=expected_temperature:raise ValueError('Request must match the pinned model and declared decoding temperature')
    if type(cap)is not int or not 1<=cap<=(4096 if a.thinking=='on' else 512):raise ValueError('Invalid token cap')
    choices=None
    if body.get('response_format'):
     choices=body['response_format']['json_schema']['schema']['properties']['choice']['enum']
     if not choices or len(choices)>256 or any(type(x)is not int for x in choices):raise ValueError('Numbered choices required')
    content=[];media=[];images=[]
    for message in body['messages']:
     c=message['content']
     if isinstance(c,str):content.append(dict(type='text',text=message['role']+': '+c))
     else:
      for item in c:
       if item['type']=='text':content.append(dict(type='text',text=item['text']))
       elif item['type']=='image_url':
        url=item['image_url']['url']
        if not url.startswith('data:image/png;base64,'):raise ValueError('Only inline PNG observations accepted')
        raw=base64.b64decode(url.split(',',1)[1],validate=True);image=Image.open(io.BytesIO(raw)).convert('RGB')
        if image.width*image.height>2000000:raise ValueError('Image too large')
        images.append(hashlib.sha256(raw).hexdigest());media.append(dict(type='image',image=image))
       else:raise ValueError('Unknown content type')
    inputs=processor.apply_chat_template(messages_for_cosmos(content,media,a.thinking=='on',choice_request=choices is not None),tokenize=True,enable_thinking=a.thinking=='on',add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device,torch.bfloat16)
    promptlen=inputs['input_ids'].shape[-1]
    if promptlen>10000:raise ValueError('Prompt exceeds declared context budget')
    options=[tokenizer.encode(json.dumps(dict(choice=i)),add_special_tokens=False) for i in choices] if choices is not None else None
    def allowed(batch,ids):
     prefix=ids[promptlen:].tolist();matches=[x for x in options if x[:len(prefix)]==prefix]
     result=sorted({x[len(prefix)] if len(x)>len(prefix) else tokenizer.eos_token_id for x in matches})
     if not result:raise ValueError('Invalid choice prefix')
     return result
    start=time.perf_counter()
    thought_cap=min(a.thought_token_cap,cap//2) if a.thinking=='on' else 0
    if a.thinking=='on':
     ending=tokenizer.encode('</think>',add_special_tokens=False)
     if len(ending)!=1:raise ValueError('Bounded reasoning requires one terminator token')
     kwargs=dict(logits_processor=LogitsProcessorList([ReasonThenChoice(promptlen,ending[0],tokenizer.eos_token_id,thought_cap,options)]))
    else:kwargs=dict(prefix_allowed_tokens_fn=allowed) if options is not None else {}
    sample_seed=(a.seed+int(hashlib.sha256(json.dumps(body,sort_keys=True).encode()).hexdigest()[:8],16))%(2**31)
    if a.decoding=='sampled':
     torch.manual_seed(sample_seed);kwargs.update(temperature=.6,top_p=.95,top_k=20,repetition_penalty=1.)
    with torch.inference_mode():output=model.generate(**inputs,max_new_tokens=cap,do_sample=a.decoding=='sampled',**kwargs,pad_token_id=tokenizer.eos_token_id)
    suffix=output[0,promptlen:].tolist()
    raw_text=tokenizer.decode(suffix,skip_special_tokens=False);text=tokenizer.decode(suffix,skip_special_tokens=True)
    if a.thinking=='on':
     if ending[0] not in suffix:raise ValueError('Reasoning terminator missing from generated tokens')
     boundary=suffix.index(ending[0]);text=tokenizer.decode(suffix[boundary+1:],skip_special_tokens=True).strip()
     if text.startswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
     if choices is not None:parse_model_choice(text,choices)
    usage=dict(prompt_tokens=promptlen,completion_tokens=int(output.shape[-1]-promptlen),completion_tokens_details=dict(reasoning_tokens=boundary if a.thinking=='on' else 0));r['calls']+=1;save()
    with (a.output/'calls.jsonl').open('a') as f:f.write(json.dumps(dict(call=r['calls'],image_sha256=images,text=text,usage=usage,seconds=time.perf_counter()-start,thinking=a.thinking=='on',thought_token_cap=thought_cap,decoding=a.decoding,sampling_seed=sample_seed if a.decoding=='sampled' else None,temperature=expected_temperature,choice_grammar=choices is not None,raw_text=raw_text))+'\n')
    self.reply(200,dict(model=a.model_id,choices=[dict(message=dict(role='assistant',content=text))],usage=usage))
   except Exception as exc:
    with (a.output/'failed-calls.jsonl').open('a') as f:f.write(json.dumps(dict(error=repr(exc),raw_text=locals().get('raw_text'),image_sha256=locals().get('images',[])))+'\n')
    self.reply(400,dict(error=repr(exc)))
 with HTTPServer(('127.0.0.1',a.port),Handler) as server:
  print('VISUAL_AGENT_READY',r['allocated_bytes'],flush=True);server.serve_forever()
except KeyboardInterrupt:r['status']='stopped';save()
except Exception as exc:r.update(status='failed',error=repr(exc));save();raise
