"""Own a prepared local GGUF model through a CPU-only llama.cpp loopback server.

The original 4B service and its campaigns remain separate. A ready proof binds
the actual post-exec process, native libraries and mapped model file; this is not
scientific authorship, physical-task success or a validated alternative policy.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import threading
import time
from urllib.error import HTTPError,URLError
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb')as stream:
        while data:=stream.read(8*1024*1024):h.update(data)
    return h.hexdigest()


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--prepared',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--port',type=int,default=8799);a=p.parse_args()
    if not 1<=a.port<=65535:p.error('Loopback port required')
    prepared=a.prepared.resolve();prep=json.loads((prepared/'preparation.json').read_text())
    if prep['status']!='prepared':raise ValueError('Completed source-verified GGUF preparation required')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);model=(ROOT/prep['gguf_path']).resolve();binary=ROOT/'vendor/llama.cpp-cpu/build-cpu/bin/llama-server'
    if sha(model)!=prep['gguf_sha256']or sha(binary)!=prep['native_binary_sha256']['llama-server']:raise ValueError('Prepared model or native binary changed')
    cache=(binary.parent.parent/'CMakeCache.txt').read_text()
    if 'GGML_CUDA:BOOL=OFF'not in cache or 'GGML_VULKAN:BOOL=OFF'not in cache:raise ValueError('Actual CPU-only build required')
    sources={}
    for path in [Path(__file__),ROOT/'scripts/exec_parent_bound_binary.py',ROOT/'labenv/owned_command.py']:
        name=str(path.relative_to(ROOT));target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(path.read_bytes());sources[name]=sha(path)
    (out/'preparation.json').write_bytes((prepared/'preparation.json').read_bytes());(out/'CMakeCache.txt').write_text(cache)
    command=[str(binary),'-m',str(model),'--host','127.0.0.1','--port',str(a.port),'--alias',prep['model_id'],'--n-gpu-layers','0','--threads','8','--threads-batch','8','--ctx-size','16384','--parallel','1','--jinja','--chat-template-kwargs','{"enable_thinking":false}','--no-webui','--metrics']
    report=dict(status='starting_native',model=prep['model_id'],revision=prep['revision'],quantization=prep['quantization'],compute_device='cpu',port=a.port,
        native_command=command,model_sha256=prep['gguf_sha256'],binary_sha256=prep['native_binary_sha256']['llama-server'],source_sha256=sources,
        libraries={str(p.relative_to(ROOT)):sha(p)for p in binary.parent.glob('lib*.so*')if p.is_file()},started_utc=datetime.now(timezone.utc).isoformat(),
        gpu_lease_required=False,scientific_success_qualified=False,scope=__doc__)
    def save():
        tmp=out/'runtime.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'runtime.json')
    stop=threading.Event();save()
    def inspect():
        while not stop.wait(1):
            try:
                with urlopen(f'http://127.0.0.1:{a.port}/health',timeout=2)as response:health=json.load(response)
                if health.get('status')!='ok':continue
                owner=json.loads((out/'native/owner.json').read_text());pid=owner['owned_pid'];proc=Path('/proc')/str(pid);f=(proc/'stat').read_text().rsplit(')',1)[1].split();argv=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
                maps=(proc/'maps').read_text()
                if argv!=command or int(f[19])!=owner['owned_start_ticks']or f[0]=='Z'or str(model)not in maps:continue
                listeners={line.split()[9]for line in(proc/'net/tcp').read_text().splitlines()[1:]if line.split()[1]==f'0100007F:{a.port:04X}'and line.split()[3]=='0A'}
                descriptors={os.readlink(path)for path in(proc/'fd').iterdir()}
                owned_listeners=[inode for inode in listeners if f'socket:[{inode}]'in descriptors]
                if len(owned_listeners)!=1:continue
                if any(s in maps.lower()for s in('libcuda.so','libcudart','libvulkan','ggml-cuda','ggml-vulkan')):raise ValueError('Unexpected GPU library in CPU model process')
                if any(sha(ROOT/name)!=digest for name,digest in {**sources,**report['libraries']}.items()):raise ValueError('CPU native serving sources/libraries changed')
                proof=dict(pid=pid,start_ticks=int(f[19]),actual_command=argv,owning_parent_pid=int(f[1]),model_file_mapped=True,unexpected_gpu_library_mapped=False,
                    loopback_listener_inode=owned_listeners[0],native_health=health,recorded_utc=datetime.now(timezone.utc).isoformat())
                (out/'ready-proof.json').write_text(json.dumps(proof,indent=2)+'\n');report.update(status='ready',native_pid=pid,native_start_ticks=int(f[19]));save();return
            except(HTTPError,URLError,TimeoutError,FileNotFoundError,ConnectionError):continue
            except Exception as exc:report.update(status='readiness_failed',error=repr(exc));save();return
    thread=threading.Thread(target=inspect,daemon=True);thread.start()
    try:
        owner=run_owned([sys.executable,str(ROOT/'scripts/exec_parent_bound_binary.py'),'--sha256',report['binary_sha256'],'--',*command],out/'native',cwd=ROOT)
        report.update(status='stopped'if owner.get('interruption_signal')or owner['returncode']==0 else'failed',native_exit=owner)
    finally:
        stop.set();thread.join(timeout=4);report['finished_utc']=datetime.now(timezone.utc).isoformat();report['sources_unchanged_at_shutdown']=all(sha(ROOT/n)==s for n,s in sources.items());save()


if __name__=='__main__':main()
