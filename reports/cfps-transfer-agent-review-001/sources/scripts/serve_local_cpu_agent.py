"""Own an offline cached 4B CPU model through a loopback-compatible text API."""
import argparse
from datetime import datetime,timezone
import hashlib
from http.server import BaseHTTPRequestHandler,HTTPServer
import json
import os
from pathlib import Path
import signal
import sys
import time
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.cpu_text_model import CPUTextModel,validate_messages,choice_values
from labenv.owned_command import watch_parent

REVISION='cdbee75f17c01a7cc42f958dc650907174af0554'
MODEL_PREFIX='qwen3-4b-instruct-cpu-'


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--port',type=int,default=8796);p.add_argument('--threads',type=int,default=8)
    p.add_argument('--dtype',choices=('float32','bfloat16'),default='float32');a=p.parse_args();model_id=MODEL_PREFIX+('fp32'if a.dtype=='float32'else'bf16')
    if not 1<=a.port<=65535:p.error('Explicit loopback port required')
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False);checkpoint=ROOT/'.cache/models/models--Qwen--Qwen3-4B-Instruct-2507/snapshots'/REVISION
    if not checkpoint.is_dir():raise ValueError('Pinned checkpoint is not cached; no download or fallback')
    sources={}
    for path in [Path(__file__),ROOT/'labenv/cpu_text_model.py',ROOT/'labenv/owned_command.py']:
        name=str(path.relative_to(ROOT));dest=output/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);raw=path.read_bytes();dest.write_bytes(raw);sources[name]=hashlib.sha256(raw).hexdigest()
    report=dict(status='loading',started_utc=datetime.now(timezone.utc).isoformat(),model=model_id,revision=REVISION,path=str(checkpoint),
        source_sha256=sources,calls=0,attempts=0,compute_device='cpu',gpu_lease_required=False,scope=__doc__,pid=os.getpid(),cpu_affinity=sorted(os.sched_getaffinity(0)))
    def save():
        temp=output/'runtime.tmp';temp.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');temp.replace(output/'runtime.json')
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in sources.items()):raise RuntimeError('CPU model service sources changed')
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned CPU model interrupted')
    signal.signal(signal.SIGTERM,interrupted);save();model=None
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):pass
        def reply(self,status,value):
            raw=json.dumps(value,allow_nan=False).encode();self.send_response(status);self.send_header('Content-Type','application/json');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
        def do_GET(self):
            if self.path!='/health':return self.reply(404,dict(error='Unknown route'))
            return self.reply(200,report)
        def do_POST(self):
            if self.path!='/v1/chat/completions':return self.reply(404,dict(error='Unknown route'))
            report['attempts']+=1;sequence=report['attempts'];save();started=time.monotonic()
            record=dict(attempt=sequence,status='requesting',compute_device='cpu');attempt_dir=output/'attempts';attempt_dir.mkdir(exist_ok=True)
            record_path=attempt_dir/f'attempt-{sequence:04d}.json'
            try:
                guard();length=int(self.headers.get('Content-Length','0'))
                if not 0<length<=1000000:raise ValueError('Bounded request length required')
                request_raw=self.rfile.read(length)
                request_dir=output/'requests';request_dir.mkdir(exist_ok=True);name=f'call-{sequence:04d}.json'
                (request_dir/name).write_bytes(request_raw);record.update(request=str(Path('requests')/name),request_sha256=hashlib.sha256(request_raw).hexdigest())
                body=json.loads(request_raw)
                if body.get('model')!=model_id or body.get('temperature',0)!=0:raise ValueError('Pinned CPU model and greedy decoding required')
                messages=validate_messages(body['messages']);choices=choice_values(body.get('response_format'))
                cap=body.get('max_tokens',384)
                result=model.infer(messages,max_tokens=cap,choices=choices);guard();report['calls']+=1;save()
                usage=dict(prompt_tokens=result['input_tokens'],completion_tokens=result['output_tokens'])
                record.update(call=report['calls'],status='completed',request=str(Path('requests')/name),request_sha256=hashlib.sha256(request_raw).hexdigest(),
                    request_messages_sha256=hashlib.sha256(json.dumps(messages,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest(),
                    response=result['text'],usage=usage,seconds=result['seconds'],generated_token_ids=result['generated_token_ids'],
                    compute_device='cpu',thinking=False,constrained_choices=choices is not None,choice_values=choices)
                with(output/'calls.jsonl').open('a')as stream:stream.write(json.dumps(record,allow_nan=False)+'\n')
                self.reply(200,dict(model=model_id,model_revision=REVISION,choices=[dict(message=dict(role='assistant',content=result['text']))],usage=usage))
            except BaseException as exc:
                record.update(status='failed'if isinstance(exc,Exception)else'interrupted',error=repr(exc))
                if isinstance(exc,Exception):self.reply(400,dict(error=repr(exc)))
                else:raise
            finally:
                record['wall_seconds']=time.monotonic()-started;record_path.write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    try:
        with HTTPServer(('127.0.0.1',a.port),Handler)as server:
            model=CPUTextModel(checkpoint,output,threads=a.threads,dtype=a.dtype);guard();report.update(model.metadata);report.update(status='ready',ready_utc=datetime.now(timezone.utc).isoformat());save()
            print('CPU_AGENT_READY',a.port,report['model_footprint_bytes'],flush=True);server.serve_forever()
    except KeyboardInterrupt:report.update(status='stopped')
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:
        if model is not None:
            try:model.verify_checkpoint();report['checkpoint_unchanged_at_shutdown']=True;guard()
            except Exception as exc:report.update(status='failed',shutdown_integrity_error=repr(exc))
        report['finished_utc']=datetime.now(timezone.utc).isoformat();save()


if __name__=='__main__':main()
