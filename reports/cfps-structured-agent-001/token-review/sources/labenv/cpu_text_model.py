"""Offline cached local text inference with all model tensors on the CPU.

This is an explicit FP32 or BF16 deployment, distinct from the NF4 GPU deployment.
GPU visibility is disabled before importing the model runtime. Numbered
choice grammar provides syntax only; no semantic correction or fallback exists.
"""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import sys
import time


def validate_messages(messages):
    if (not isinstance(messages,list)or not 1<=len(messages)<=64
        or any(not isinstance(m,dict)or set(m)!={'role','content'}or m['role']not in('system','user','assistant')
               or not isinstance(m['content'],str)for m in messages)
        or sum(len(m['content'].encode())for m in messages)>800000):raise ValueError('Bounded role/content text messages required')
    return deepcopy(messages)


def choice_values(response_format):
    if response_format is None:return None
    if not isinstance(response_format,dict)or response_format.get('type')!='json_schema':raise ValueError('Only explicit choice JSON grammar is supported')
    schema=response_format['json_schema']['schema'];values=schema['properties']['choice']['enum']
    if (schema.get('type')!='object'or schema.get('required')!=['choice']or schema.get('additionalProperties')is not False
        or set(schema['properties'])!={'choice'}or schema['properties']['choice'].get('type')!='integer'
        or not isinstance(values,list)or not 1<=len(values)<=256 or any(type(v)is not int for v in values)
        or len(set(values))!=len(values)):raise ValueError('Distinct numbered choice schema required')
    return list(values)


def file_sha(path):
    with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


class CPUTextModel:
    def __init__(self,path,output,*,threads=8,dtype='float32'):
        if 'torch'in sys.modules:raise RuntimeError('CPU visibility must be configured before importing Torch')
        if type(threads)is not int or not 1<=threads<=16:raise ValueError('One to sixteen declared CPU threads required')
        if dtype not in ('float32','bfloat16'):raise ValueError('Explicit FP32 or BF16 CPU deployment required')
        os.environ['CUDA_VISIBLE_DEVICES']='';os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
        os.environ['TOKENIZERS_PARALLELISM']='false'
        self.path=Path(path).resolve();self.output=Path(output);self.paths={};self.hashes={}
        expected=['config.json','generation_config.json','tokenizer.json','tokenizer_config.json','vocab.json','merges.txt','model.safetensors.index.json']
        index=json.loads((self.path/'model.safetensors.index.json').read_text());expected+=sorted(set(index['weight_map'].values()))
        for name in expected:
            if Path(name).name!=name:raise ValueError('Checkpoint filename must not escape its snapshot')
            p=self.path/name;self.paths[name]=p;self.hashes[name]=file_sha(p)
        self.metadata=dict(compute_device='cpu',dtype=dtype,checkpoint_sha256=dict(self.hashes),threads=threads,
            cuda_visible_devices=os.environ['CUDA_VISIBLE_DEVICES'],offline_only=True,quantization='none; '+dtype+' CPU weights')
        import torch,transformers
        from transformers import AutoModelForCausalLM,AutoTokenizer
        torch.set_num_threads(threads);torch.set_num_interop_threads(1)
        self.torch=torch;self.tokenizer=AutoTokenizer.from_pretrained(str(self.path),local_files_only=True,trust_remote_code=False)
        self.model=AutoModelForCausalLM.from_pretrained(str(self.path),local_files_only=True,trust_remote_code=False,dtype=getattr(torch,dtype),
            device_map={'':'cpu'},attn_implementation='sdpa').eval()
        devices={str(v.device)for v in [*self.model.parameters(),*self.model.buffers()]}
        if devices!={'cpu'}or torch.cuda.is_initialized()or torch.cuda.is_available():raise RuntimeError('CPU deployment unexpectedly exposes or uses CUDA')
        self.verify_checkpoint()
        self.metadata.update(torch=torch.__version__,transformers=transformers.__version__,parameter_count=sum(p.numel()for p in self.model.parameters()),
            parameter_dtypes=sorted({str(p.dtype)for p in self.model.parameters()}),tensor_devices=sorted(devices),
            model_footprint_bytes=self.model.get_memory_footprint(),cuda_initialized=False,checkpoint_unchanged_after_load=True)

    def verify_checkpoint(self):
        if any(file_sha(path)!=self.hashes[name]for name,path in self.paths.items()):raise ValueError('Cached checkpoint bytes changed')

    def infer(self,messages,*,max_tokens=384,choices=None):
        messages=validate_messages(messages)
        if type(max_tokens)is not int or not 1<=max_tokens<=2048:raise ValueError('Output cap must be 1..2048 tokens')
        inputs=self.tokenizer.apply_chat_template(messages,enable_thinking=False,add_generation_prompt=True,tokenize=True,
            return_dict=True,return_tensors='pt').to('cpu');n=int(inputs['input_ids'].shape[-1])
        if n>8192:raise ValueError('Prompt exceeds declared 8192-token context budget')
        kwargs={}
        if choices is not None:
            if not choices or any(type(v)is not int for v in choices)or len(set(choices))!=len(choices):raise ValueError('Explicit distinct integer choices required')
            options=[self.tokenizer.encode(json.dumps(dict(choice=v)),add_special_tokens=False)for v in choices]
            def allowed_tokens(batch,ids):
                prefix=ids[n:].tolist();matches=[v for v in options if v[:len(prefix)]==prefix]
                allowed=sorted({v[len(prefix)]if len(v)>len(prefix)else self.tokenizer.eos_token_id for v in matches})
                if not allowed:raise ValueError('Generated suffix violates requested syntax grammar')
                return allowed
            kwargs['prefix_allowed_tokens_fn']=allowed_tokens
        started=time.monotonic()
        with self.torch.inference_mode():tokens=self.model.generate(**inputs,max_new_tokens=max_tokens,do_sample=False,
            pad_token_id=self.tokenizer.eos_token_id,**kwargs)
        suffix=tokens[0,n:].tolist();text=self.tokenizer.decode(suffix,skip_special_tokens=True)
        if self.torch.cuda.is_initialized():raise RuntimeError('CUDA context appeared during CPU inference')
        return dict(text=text,input_tokens=n,output_tokens=len(suffix),seconds=time.monotonic()-started,
            generated_token_ids=suffix,constrained_choices=choices is not None,compute_device='cpu',thinking=False)
