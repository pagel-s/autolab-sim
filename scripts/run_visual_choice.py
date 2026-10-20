"""Schema-controlled three-class perception probe; no scientific truth at inference."""
import argparse,json,hashlib,time
from pathlib import Path
import torch
from PIL import Image
from transformers import AutoModelForImageTextToText,AutoProcessor
p=argparse.ArgumentParser();p.add_argument('--model-path',required=True);p.add_argument('--family',choices=['cosmos','qwen'],required=True);p.add_argument('--modality',choices=['vision','instrument'],required=True);p.add_argument('--requests',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
model=AutoModelForImageTextToText.from_pretrained(a.model_path,local_files_only=True,dtype=torch.bfloat16,device_map='auto').eval()
processor=AutoProcessor.from_pretrained(a.model_path,local_files_only=True)
ids=[processor.tokenizer.encode(str(i),add_special_tokens=False) for i in range(3)]
if any(len(x)!=1 for x in ids):raise ValueError('Class identifiers must be single tokens')
report=dict(status='running',family=a.family,modality=a.modality,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),request_sha256=hashlib.sha256(a.requests.read_bytes()).hexdigest(),model_path=a.model_path,device_map=str(getattr(model,'hf_device_map',model.device)),classes=['valid','invalid','uncertain'],method='Argmax over next-token logits for digits 0/1/2; same constraint for both models; thinking disabled',calls=[])
try:
    for row in [json.loads(x) for x in a.requests.read_text().splitlines() if x.strip()]:
        prompt=row['prompt'].split('Return one JSON object')[0]+' Reply with exactly one digit: 0 means the measurement is valid; 1 means invalid; 2 means insufficient evidence to decide. Do not output prose or JSON.'
        if a.modality=='instrument':prompt+=' No image is supplied; assess only the instrument reading and stated information.'
        content=[dict(type='text',text=prompt)]
        if a.modality=='vision':content.insert(0,dict(type='image',image=Image.open(row['image_path']).convert('RGB')))
        inputs=processor.apply_chat_template([dict(role='user',content=content)],tokenize=True,enable_thinking=False,add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device,torch.bfloat16)
        start=time.perf_counter()
        with torch.inference_mode():
            logits=model(**inputs,logits_to_keep=1).logits[0,-1,[x[0] for x in ids]].float()
            probabilities=torch.softmax(logits,dim=-1).cpu().tolist();choice=int(logits.argmax().item())
        report['calls'].append(dict(id=row['id'],diagnosis=report['classes'][choice],restricted_choice_probabilities=probabilities,input_tokens=int(inputs['input_ids'].shape[-1]),seconds=time.perf_counter()-start,prompt=prompt,image_sha256=hashlib.sha256(Path(row['image_path']).read_bytes()).hexdigest() if a.modality=='vision' else None))
        (a.output/'results.json').write_text(json.dumps(report,indent=2)+'\n');print(row['id'],report['classes'][choice],flush=True)
    report['status']='completed'
except Exception as exc:report.update(status='failed',error=repr(exc));raise
finally:(a.output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
