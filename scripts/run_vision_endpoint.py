"""Run public vision requests through a local OpenAI-compatible model server.

For a qualified Cosmos runtime or an independent served baseline. No evaluator
labels are read. Provider/model revisions must be recorded by the operator.
"""
import argparse,base64,json,time,urllib.request,urllib.parse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--endpoint',default='http://127.0.0.1:8000/v1/chat/completions');p.add_argument('--model',required=True);p.add_argument('--revision',required=True);p.add_argument('--requests',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
if urllib.parse.urlparse(a.endpoint).hostname not in ('localhost','127.0.0.1','::1'):
    p.error('This connector is restricted to a local or SSH-forwarded server')
a.output.mkdir(parents=True,exist_ok=False)
report=dict(status='running',model=a.model,revision=a.revision,calls=[],predictions=[])
try:
    for line in a.requests.read_text().splitlines():
        row=json.loads(line);image=base64.b64encode(Path(row['image_path']).read_bytes()).decode()
        payload=dict(model=a.model,temperature=0,max_tokens=384,messages=[dict(role='user',content=[dict(type='text',text=row['prompt']),dict(type='image_url',image_url=dict(url='data:image/png;base64,'+image))])])
        start=time.perf_counter()
        request=urllib.request.Request(a.endpoint,data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
        with urllib.request.urlopen(request,timeout=300) as response:result=json.load(response)
        text=result['choices'][0]['message']['content']
        record=dict(id=row['id'],text=text,seconds=time.perf_counter()-start,usage=result.get('usage'))
        report['calls'].append(record)
        try:
            raw=text.strip()
            if raw.startswith('```'):raw=raw.split('\n',1)[1].rsplit('```',1)[0].strip()
            prediction=json.loads(raw)
            if not isinstance(prediction,dict):raise ValueError('Object required')
            prediction['id']=row['id'];report['predictions'].append(prediction)
        except (ValueError,IndexError):record['parse_error']=True
    report['status']='completed'
except Exception as exc:
    report.update(status='failed',error=repr(exc))
    raise
finally:
    (a.output/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.output/'predictions.json').write_text(json.dumps(report['predictions'],indent=2)+'\n')
