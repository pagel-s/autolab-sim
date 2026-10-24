"""Copy exact completed CPU requests/replies into an actor's own evidence prefix.

The shared server stays live. Other actors' requests are excluded. A transport
error is never retried here and cannot be converted into a completed inference.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path


class RecordedCPUModel:
    def __init__(self,model,service,output,guard):
        self.model=model;self.service=Path(service).resolve();self.output=Path(output).resolve();self.guard=guard;self.used=set();self.records=[]
        self.output.mkdir(parents=True,exist_ok=False)

    def infer(self,messages,**settings):
        self.guard();result=self.model.infer(messages,**settings)
        digest=hashlib.sha256(json.dumps(messages,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
        raw=(self.service/'calls.jsonl').read_bytes();lines=raw.split(b'\n')[:-1]
        matches=[]
        for line in lines:
            if not line:continue
            served=json.loads(line)
            if(served['call']not in self.used and served['request_messages_sha256']==digest and served['response']==result['text']
                and served['usage']['prompt_tokens']==result['input_tokens']and served['usage']['completion_tokens']==result['output_tokens']):matches.append((line,served))
        if len(matches)!=1:raise ValueError('Missing or ambiguous exact completed CPU model call')
        line,served=matches[0];source=(self.service/served['request']).resolve()
        if not source.is_relative_to(self.service):raise ValueError('Escaping CPU request evidence')
        request=source.read_bytes()
        if hashlib.sha256(request).hexdigest()!=served['request_sha256']:raise ValueError('Changed CPU wire request')
        expected=dict(model=self.model.model_id,messages=messages,temperature=0,max_tokens=settings['max_tokens'])
        if 'allowed_outputs'in settings:
            choices=[json.loads(v)['choice']for v in settings['allowed_outputs']]
            expected['response_format']=dict(type='json_schema',json_schema=dict(name='command_choice',strict=True,schema=dict(type='object',properties=dict(choice=dict(type='integer',enum=choices)),required=['choice'],additionalProperties=False)))
        if(json.loads(request)!=expected or served['compute_device']!='cpu'or served['thinking']is not False
            or len(served['generated_token_ids'])!=served['usage']['completion_tokens']):raise ValueError('CPU request/reply identity mismatch')
        target=self.output/served['request'];target.parent.mkdir(parents=True,exist_ok=True)
        if target.exists():raise ValueError('CPU evidence prefix may not overwrite an earlier call')
        target.write_bytes(request)
        with(self.output/'calls.jsonl').open('ab')as stream:stream.write(line+b'\n')
        self.records.append(deepcopy(served));self.used.add(served['call']);self.guard()
        return result
