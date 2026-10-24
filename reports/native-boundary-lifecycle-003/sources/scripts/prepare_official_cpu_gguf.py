"""Bind an already digest-verified official GGUF to the pinned CPU engine."""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb')as stream:
        while block:=stream.read(8*1024*1024):h.update(block)
    return h.hexdigest()

def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--download',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    d=json.loads(a.download.read_text());model=(ROOT/d['path']).resolve()
    if not model.is_relative_to(ROOT/'.cache/gguf-models')or d['status']!='downloaded'or d['verified']is not True or d['token_used']is not False:raise ValueError('Completed anonymous official download required')
    if model.stat().st_size!=d['expected_bytes']or sha(model)!=d['expected_sha256']:raise ValueError('Official GGUF byte/digest mismatch')
    binary=ROOT/'vendor/llama.cpp-cpu/build-cpu/bin/llama-server';out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    (out/'official-download.json').write_bytes(a.download.read_bytes());(out/'prepare_official_cpu_gguf.py').write_bytes(Path(__file__).read_bytes())
    result=dict(status='prepared',repository=d['repo'],revision=d['revision'],gguf_path=d['path'],gguf_bytes=d['expected_bytes'],gguf_sha256=d['expected_sha256'],
                model_id='qwen3-30b-a3b-cpu-q4km-native',quantization='Q4_K_M',compute_device='cpu',source_kind='official_distributed_gguf',
                native_binary_sha256={'llama-server':sha(binary)},scientific_success_qualified=False,empirically_validated=False)
    (out/'preparation.json').write_text(json.dumps(result,indent=2)+'\n');print(result['status'],result['model_id'])

if __name__=='__main__':main()
