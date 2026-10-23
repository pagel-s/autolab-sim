"""Convert the pinned cached 14B checkpoint to a CPU-serving GGUF artifact.

Official source-shard digests, converter revision, native binaries and actual
owned conversion/quantization exits are preserved. No simulator or current model
service is changed; quantization is not a claim of scientific capability.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from datetime import datetime,timezone

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb')as stream:
        while data:=stream.read(8*1024*1024):h.update(data)
    return h.hexdigest()


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);artifacts=ROOT/'.cache/gguf-models'/out.name;artifacts.mkdir(parents=True,exist_ok=False)
    revision='40c069824f4251a91eefaf281ebe4c544efd3e18';checkpoint=ROOT/'.cache/models/models--Qwen--Qwen3-14B/snapshots'/revision
    vendor=ROOT/'vendor/llama.cpp-cpu';commit=subprocess.check_output(['git','-C',str(vendor),'rev-parse','HEAD'],text=True).strip()
    expected_commit='f64a49819ccbf67a710f9a1927080e25775651ef'
    q=dict(status='verifying_cached_source',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),repository='Qwen/Qwen3-14B',revision=revision,
        llama_cpp_commit=commit,compute_device='cpu',quantization='Q4_K_M',source_sha256={},checkpoint_sha256={},empirically_validated=False,scientific_success_qualified=False)
    def save():
        tmp=out/'preparation.tmp';tmp.write_text(json.dumps(q,indent=2)+'\n');tmp.replace(out/'preparation.json')
    save()
    try:
        if commit!=expected_commit or subprocess.check_output(['git','-C',str(vendor),'status','--porcelain'],text=True).strip():raise ValueError('Exact clean converter/native source checkout required')
        from huggingface_hub import HfApi
        info=HfApi(token=False).model_info(q['repository'],revision=revision,files_metadata=True)
        expected={s.rfilename:s.lfs.sha256 for s in info.siblings if s.lfs and s.rfilename.endswith('.safetensors')}
        (out/'official-shard-digests.json').write_text(json.dumps(dict(repository=q['repository'],revision=info.sha,sha256=expected),indent=2)+'\n')
        for name,expected_sha in expected.items():
            actual=sha(checkpoint/name)
            if actual!=expected_sha:raise ValueError('Cached official source shard digest mismatch')
            q['checkpoint_sha256'][name]=actual
        if not expected:raise ValueError('Official source tensors required')
        for path in checkpoint.iterdir():
            if path.is_file()and path.suffix in('.json','.txt','.jinja'):q['checkpoint_sha256'][path.name]=sha(path)
        for path in [Path(__file__),ROOT/'labenv/owned_command.py',vendor/'convert_hf_to_gguf.py']:
            name=str(path.relative_to(ROOT));target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(path.read_bytes());q['source_sha256'][name]=sha(path)
        native=vendor/'build-cpu/bin';q['native_binary_sha256']={name:sha(native/name)for name in('llama-server','llama-quantize')};save()
        q['status']='converting_f16';save();f16=artifacts/'Qwen3-14B-F16.gguf';quant=artifacts/'Qwen3-14B-Q4_K_M.gguf'
        command=[sys.executable,str(vendor/'convert_hf_to_gguf.py'),str(checkpoint),'--outtype','f16','--outfile',str(f16)]
        first=run_owned(command,out/'convert',cwd=ROOT)
        if first['returncode']!=0 or first.get('interruption_signal'):raise RuntimeError('Owned GGUF conversion failed; original exit retained')
        q['status']='quantizing';save();second=run_owned([str(native/'llama-quantize'),str(f16),str(quant),'Q4_K_M','4'],out/'quantize',cwd=ROOT)
        if second['returncode']!=0 or second.get('interruption_signal'):raise RuntimeError('Owned GGUF quantization failed')
        if any(sha(checkpoint/name)!=digest for name,digest in q['checkpoint_sha256'].items()):raise ValueError('Original checkpoint changed during conversion')
        if any(sha(ROOT/name)!=digest for name,digest in q['source_sha256'].items()):raise ValueError('Converter source changed')
        q.update(status='prepared',gguf_path=str(quant.relative_to(ROOT)),gguf_bytes=quant.stat().st_size,gguf_sha256=sha(quant),f16_path=str(f16.relative_to(ROOT)),model_id='qwen3-14b-cpu-q4km-local')
    except BaseException as exc:q.update(status='failed',error=repr(exc));raise
    finally:q['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    print(dict(status=q['status'],gguf_bytes=q['gguf_bytes'],gguf_sha256=q['gguf_sha256']))


if __name__=='__main__':main()
