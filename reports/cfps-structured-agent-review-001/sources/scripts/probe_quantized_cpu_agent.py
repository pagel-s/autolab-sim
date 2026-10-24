"""Record actual CPU GGUF inference on an explicitly archived public lab record.

This is a developmental diagnostic, not held-out science or physical recovery.
Only the local native model chooses a command; no action is executed or repaired.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.request import Request,urlopen

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.native_control_audit import contains_private_fields
from labenv.owned_command import watch_parent


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--service',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    service=a.service.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    runtime=json.loads((service/'runtime.json').read_text());proof=json.loads((service/'ready-proof.json').read_text())
    if runtime['status']!='ready':raise ValueError('Verified native CPU deployment required')
    base=f'http://127.0.0.1:{runtime["port"]}';checks=[];calls=[];input_hashes={}
    def check(name,value):
        checks.append(dict(name=name,passed=bool(value)))
        if not value:raise ValueError('Native CPU probe failed: '+name)
    def capture(path,name=None):
        path=Path(path);raw=path.read_bytes();relative=name or str(path.relative_to(ROOT));target=out/'inputs'/relative;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);input_hashes[relative]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
    def verify():
        proc=Path('/proc')/str(proof['pid']);f=(proc/'stat').read_text().rsplit(')',1)[1].split();argv=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
        check('native_live_generation',int(f[19])==proof['start_ticks']and argv==runtime['native_command']and f[0]!='Z')
    def http(path,payload=None):
        request=Request(base+path,data=json.dumps(payload).encode()if payload is not None else None,headers={'Content-Type':'application/json'})
        with urlopen(request,timeout=1800)as response:return json.load(response)
    def infer(messages,cap,schema=None):
        verify();index=len(calls);folder=out/f'call-{index:03d}';folder.mkdir()
        template_request=dict(messages=messages,chat_template_kwargs=dict(enable_thinking=False))
        template=http('/apply-template',template_request);prompt=template['prompt']
        request=dict(prompt=prompt,n_predict=cap,temperature=0,seed=0,return_tokens=True,cache_prompt=False)
        if schema is not None:request['json_schema']=schema
        for name,data in [('messages.json',messages),('template-request.json',template_request),('template-response.json',template),('native-request.json',request)]:
            (folder/name).write_text(json.dumps(data,indent=2)+'\n')
        start=time.monotonic();response=http('/completion',request);elapsed=time.monotonic()-start
        (folder/'native-response.json').write_text(json.dumps(response,indent=2)+'\n');verify()
        check(f'call_{index}_native_generated_tokens_present',isinstance(response.get('tokens'),list)and len(response['tokens'])>0 and type(response.get('tokens_predicted'))is int and response['tokens_predicted']>0)
        check(f'call_{index}_native_prompt_and_reply',isinstance(prompt,str)and len(prompt)>0 and isinstance(response.get('content'),str)and response.get('tokens_evaluated',0)>0)
        calls.append(dict(index=index,text=response['content'],generated_token_ids=response['tokens'],tokens_predicted=response['tokens_predicted'],tokens_evaluated=response['tokens_evaluated'],wall_seconds=elapsed,timings=response.get('timings'),stop_type=response.get('stop_type')))
        return response['content']
    result=dict(status='not_qualified',scope=__doc__,scientific_success_qualified=False,physical_recovery_qualified=False,comparative_benefit_established=False,held_out_evaluation=False)
    try:
        capture(service/'runtime.json');capture(service/'ready-proof.json');capture(service/'preparation.json')
        source=ROOT/'reports/native-room-probe-transfer-003/execution/session/client-world-0.json';traffic=json.loads(source.read_text())
        observation=[row for row in traffic['events']if row['kind']=='action'][-1]['observation']
        task=capture(ROOT/'reports/program-rehearsal-campaign-001/frozen/task.json');keys=('goal','apparatus','ports','routes','balance_port','compression_port','archive_port','target_strain','supported_strain','syntax','operation_contracts');task={k:task[k]for k in keys if k in task}
        menu=[dict(action='weigh'),dict(action='inspect_support'),dict(action='withdraw_support'),dict(action='move_sample',destination='compression'),dict(action='spatial_compression',strain=.08),dict(action='accept_result')]
        context=dict(public_device_contract=task,observation=observation,choices={str(i):v for i,v in enumerate(menu)},scope='Previously exposed archival developmental record. No held-out case or evaluation score.')
        (out/'frozen-public-context.json').write_text(json.dumps(context,indent=2)+'\n');check('public_only_development_context',not contains_private_fields(context))
        messages=[dict(role='system',content='Operate the laboratory from public evidence for the stated scientific goal. Choose your own next action.'),dict(role='user',content=json.dumps(context))]
        explanation=infer(messages+[dict(role='user',content='In at most two sentences explain the scientific reason for your next device command.')],128)
        schema=dict(type='object',properties=dict(choice=dict(type='integer',enum=list(range(len(menu))))),required=['choice'],additionalProperties=False)
        response=infer(messages+[dict(role='assistant',content=explanation),dict(role='user',content='Select one numbered command. Return only {"choice": <integer>}. No action will be executed by this diagnostic.')],64,schema)
        choice=json.loads(response);check('exact_model_selected_command',set(choice)=={'choice'}and type(choice['choice'])is int and 0<=choice['choice']<len(menu))
        result.update(status='native_cpu_calls_verified',model=runtime['model'],revision=runtime['revision'],model_sha256=runtime['model_sha256'],selected_command=menu[choice['choice']],public_explanation=explanation,compute_device='cpu',model_changed_during_existing_campaign=False)
    except BaseException as exc:result['error']=repr(exc);raise
    finally:
        result.update(recorded_utc=datetime.now(timezone.utc).isoformat(),checks=checks,calls=calls,input_sha256=input_hashes,source_sha256={str(Path(__file__).relative_to(ROOT)):hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
        (out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');(out/'probe-source.py').write_bytes(Path(__file__).read_bytes())
    print(dict(status=result['status'],selected_command=result['selected_command'],calls=len(calls),seconds=sum(c['wall_seconds']for c in calls)))


if __name__=='__main__':main()
