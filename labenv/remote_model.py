"""OpenAI-compatible text inference transport for an explicitly configured server.

No implicit provider, credentials, model fallback or automatic retry. A later
comparison must freeze its endpoint/model/decoding separately from local runs.
"""
import json
import os
import time
import urllib.request

class RemoteTextModel:
    def __init__(self, endpoint, model, *, key_environment='AUTOLAB_AGENT_API_KEY', timeout=300, temperature=0, seed=None):
        if temperature and seed is None:raise ValueError('Sampled decoding requires an explicit seed')
        self.endpoint=endpoint.rstrip('/')+'/chat/completions'
        self.model_id=model
        self.key_environment=key_environment
        self.timeout=timeout
        self.temperature=temperature
        self.seed=seed
        self.calls=0

    def infer(self,messages,max_tokens=384,allowed_outputs=None):
        payload=dict(model=self.model_id,messages=messages,temperature=self.temperature,max_tokens=max_tokens)
        # Per-call seed keeps sampled runs reproducible without repeating one draw every turn.
        call_seed=None if self.seed is None else self.seed*100000+self.calls
        if call_seed is not None:payload['seed']=call_seed
        self.calls+=1
        if allowed_outputs is not None:
            values=[json.loads(v) for v in allowed_outputs]
            if not values or any(set(v)!={'choice'} or type(v['choice']) is not int for v in values):
                raise ValueError('Remote constrained output requires numbered choices')
            payload['response_format']=dict(type='json_schema',json_schema=dict(name='command_choice',strict=True,schema=dict(type='object',properties=dict(choice=dict(type='integer',enum=[v['choice'] for v in values])),required=['choice'],additionalProperties=False)))
        headers={'Content-Type':'application/json'}
        key=os.environ.get(self.key_environment)
        if key:headers['Authorization']='Bearer '+key
        request=urllib.request.Request(self.endpoint,data=json.dumps(payload).encode(),headers=headers)
        start=time.monotonic()
        with urllib.request.urlopen(request,timeout=self.timeout) as response:data=json.load(response)
        text=data['choices'][0]['message']['content']
        if not isinstance(text,str):raise ValueError('Server returned no text content')
        usage=data.get('usage',{})
        return dict(text=text,seconds=time.monotonic()-start,input_tokens=usage.get('prompt_tokens'),output_tokens=usage.get('completion_tokens'),model=data.get('model',self.model_id),provider_usage=usage,transport='openai_compatible_http',usage_reported=bool(usage),temperature=self.temperature,seed=call_seed)
