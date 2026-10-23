"""Native Cosmos3-Edge reasoner evaluation (official Transformers recipe). Loads only exported public requests, never labels."""
import argparse,hashlib,json,sys,time
from pathlib import Path
import torch
from PIL import Image
from transformers import AutoProcessor,AutoModelForImageTextToText
p=argparse.ArgumentParser();p.add_argument('--thinking',choices=['on','off'],default='on');p.add_argument('--output-token-cap',type=int,default=384);p.add_argument('--model-path',required=True);p.add_argument('--requests',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--modality',choices=['vision','instrument'],default='vision');a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
model=AutoModelForImageTextToText.from_pretrained(a.model_path,local_files_only=True,dtype=torch.bfloat16,device_map='auto').eval()
processor=AutoProcessor.from_pretrained(a.model_path,local_files_only=True)
requests=[json.loads(line) for line in a.requests.read_text().splitlines() if line.strip()]
report=dict(source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),model_family='Cosmos3-Edge',torch_version=torch.__version__,status='running',modality=a.modality,model_path=str(Path(a.model_path).resolve()),calls=[],predictions=[],max_output_tokens=a.output_token_cap,thinking=a.thinking,answer_extraction='JSON after closing think delimiter if present; no content repair',decoding='greedy',request_sha256=hashlib.sha256(a.requests.read_bytes()).hexdigest())
try:
    for row in requests:
        prompt=row['prompt']
        if a.modality=='instrument':
            prompt+=' No image is supplied in this instrument-only condition. Do not claim to see a specimen or contact.'
        content=[dict(type='text',text=prompt)]
        if a.modality=='vision':content.insert(0,dict(type='image',image=Image.open(row['image_path']).convert('RGB')))
        messages=[dict(role='user',content=content)]
        inputs=processor.apply_chat_template(messages,tokenize=True,enable_thinking=a.thinking=='on',add_generation_prompt=True,return_dict=True,return_tensors='pt').to(model.device,torch.bfloat16)
        start=time.perf_counter()
        with torch.inference_mode():output=model.generate(**inputs,max_new_tokens=a.output_token_cap,do_sample=False)
        n=inputs['input_ids'].shape[-1];text=processor.decode(output[0,n:],skip_special_tokens=True)
        record=dict(id=row['id'],prompt=prompt,text=text,input_tokens=n,output_tokens=output.shape[-1]-n,seconds=time.perf_counter()-start,image_sha256=hashlib.sha256(Path(row['image_path']).read_bytes()).hexdigest() if a.modality=='vision' else None)
        report['calls'].append(record)
        try:
            raw=text.rsplit('</think>',1)[-1].strip()
            if raw.startswith('```'):raw=raw.split('\n',1)[1].rsplit('```',1)[0].strip()
            prediction=json.loads(raw)
            if not isinstance(prediction,dict):raise ValueError('Object required')
            prediction['id']=row['id'];report['predictions'].append(prediction)
        except (ValueError,IndexError):record['parse_error']=True
        (a.output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
        print(row['id'],text,flush=True)
    report['status']='completed' if len(report['predictions'])==len(requests) else 'completed_with_invalid_outputs'
except Exception as exc:
    report.update(status='failed',error=repr(exc))
    raise
finally:
    (a.output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.output/'predictions.json').write_text(json.dumps(report['predictions'],indent=2)+'\n')
