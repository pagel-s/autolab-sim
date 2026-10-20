"""Explicit local NF4 model endpoint for actual robot-cell experiments.

Binds localhost only. No provider fallback, secret handling, tool execution or
hidden-policy recovery. Optional numbered-choice restriction mirrors the local
runner's grammar assistance and is reported on every call.
"""
import argparse,json,time,hashlib,platform
from pathlib import Path
from http.server import BaseHTTPRequestHandler,HTTPServer
p=argparse.ArgumentParser();p.add_argument('--model-path',required=True);p.add_argument('--model-id',default='qwen3-14b-nf4');p.add_argument('--revision',required=True);p.add_argument('--port',type=int,default=8790);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
report=dict(status='loading',model=a.model_id,revision=a.revision,path=str(Path(a.model_path).resolve()),quantization='bitsandbytes NF4 double quantization, BF16 compute',thinking=False,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),calls=0)
def save():
 t=a.output/'runtime.tmp';t.write_text(json.dumps(report,indent=2)+'\n');t.replace(a.output/'runtime.json')
save();(a.output/'source.py').write_bytes(Path(__file__).read_bytes())
try:
 import torch,transformers,bitsandbytes
 from transformers import AutoModelForCausalLM,AutoTokenizer,BitsAndBytesConfig
 tokenizer=AutoTokenizer.from_pretrained(a.model_path,local_files_only=True)
 model=AutoModelForCausalLM.from_pretrained(a.model_path,local_files_only=True,dtype=torch.bfloat16,device_map={'':0},quantization_config=BitsAndBytesConfig(load_in_4bit=True,bnb_4bit_quant_type='nf4',bnb_4bit_use_double_quant=True,bnb_4bit_compute_dtype=torch.bfloat16)).eval()
 report.update(status='ready',python=platform.python_version(),torch=torch.__version__,transformers=transformers.__version__,bitsandbytes=bitsandbytes.__version__,gpu=torch.cuda.get_device_name(0),allocated_bytes=torch.cuda.memory_allocated(),model_footprint_bytes=model.get_memory_footprint());save()
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*args):pass
  def reply(self,status,data):
   body=json.dumps(data).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
  def do_GET(self):
   if self.path!='/health':return self.reply(404,dict(error='Unknown route'))
   self.reply(200,report)
  def do_POST(self):
   if self.path!='/v1/chat/completions':return self.reply(404,dict(error='Unknown route'))
   try:
    length=int(self.headers.get('Content-Length','0'))
    if not 0<length<=1000000:raise ValueError('Request size invalid')
    body=json.loads(self.rfile.read(length))
    if body['model']!=a.model_id:raise ValueError('Requested model does not match pinned deployment')
    if body.get('temperature',0)!=0:raise ValueError('This benchmark endpoint uses greedy decoding')
    cap=body.get('max_tokens',384)
    if type(cap)is not int or not 1<=cap<=1024:raise ValueError('Output token limit must be 1..1024')
    inputs=tokenizer.apply_chat_template(body['messages'],enable_thinking=False,add_generation_prompt=True,tokenize=True,return_dict=True,return_tensors='pt').to('cuda')
    n=int(inputs['input_ids'].shape[-1])
    if n>8192:raise ValueError('Prompt exceeds declared 8192-token memory budget')
    kwargs={};constrained=False
    if body.get('response_format'):
     schema=body['response_format']['json_schema']['schema']
     choices=schema['properties']['choice']['enum']
     if not choices or any(type(x)is not int for x in choices):raise ValueError('Only integer choice grammar is supported')
     options=[tokenizer.encode(json.dumps(dict(choice=x)),add_special_tokens=False) for x in choices]
     def allowed_tokens(batch,ids):
      prefix=ids[n:].tolist();matches=[x for x in options if x[:len(prefix)]==prefix]
      allowed={x[len(prefix)] if len(x)>len(prefix) else tokenizer.eos_token_id for x in matches}
      if not allowed:raise ValueError('Generated prefix violates chosen grammar')
      return sorted(allowed)
     kwargs['prefix_allowed_tokens_fn']=allowed_tokens;constrained=True
    started=time.perf_counter()
    with torch.inference_mode():generated=model.generate(**inputs,max_new_tokens=cap,do_sample=False,pad_token_id=tokenizer.eos_token_id,**kwargs)
    text=tokenizer.decode(generated[0,n:],skip_special_tokens=True);seconds=time.perf_counter()-started
    usage=dict(prompt_tokens=n,completion_tokens=int(generated.shape[-1]-n));report['calls']+=1;save()
    with (a.output/'calls.jsonl').open('a') as f:f.write(json.dumps(dict(call=report['calls'],usage=usage,seconds=seconds,constrained_choices=constrained,response=text))+'\n')
    self.reply(200,dict(model=a.model_id,model_revision=a.revision,choices=[dict(message=dict(role='assistant',content=text))],usage=usage))
   except Exception as exc:self.reply(400,dict(error=repr(exc)))
 with HTTPServer(('127.0.0.1',a.port),Handler) as server:
  print('QUANTIZED_AGENT_READY',a.port,report['allocated_bytes'],flush=True);server.serve_forever()
except KeyboardInterrupt:report['status']='stopped';save()
except Exception as exc:report.update(status='failed',error=repr(exc));save();raise
