"""Native visual model chooses whether and how to challenge a live measurement.

Only public observations, chosen diagnostic feedback and an actual camera image
enter the request. Reference routing surrounds this bounded model decision.
"""
import base64,hashlib,json
from pathlib import Path
from urllib.parse import urlparse
from .remote_model import RemoteTextModel

class VisualDiagnosticController:
    def __init__(self,endpoint,model,revision,output,capture,max_calls=8):
        if urlparse(endpoint).hostname not in ('127.0.0.1','localhost'):raise ValueError('Local model endpoint required')
        if not model or not revision:raise ValueError('Pinned model identity required')
        self.model=RemoteTextModel(endpoint,model,key_environment='AUTOLAB_LOCAL_NO_KEY')
        self.revision=revision;self.output=Path(output);self.capture=capture;self.max_calls=max_calls;self.trace=[]
    def __call__(self,env,sample):
        for _ in range(4):
            if len(self.trace)>=self.max_calls:raise RuntimeError('Visual diagnostic model call budget exhausted')
            raw=self.capture();image_path=self.output/f'diagnostic-camera-{len(self.trace)}.png';image_path.write_bytes(raw)
            observation=env.observe();state=observation['samples'][sample]['state']
            choices=[dict(action='accept_current_measurement'),dict(action='diagnose_measurement',sample=sample),dict(action='abstain')]
            if state.get('support_contact_detected') is True:choices.append(dict(action='repair_measurement',sample=sample))
            history=[dict(choice=r['command'],feedback=r.get('feedback')) for r in self.trace]
            prompt=('You control scientific measurement validation in a simulated laboratory. The orange cuboid is the specimen; the teal pad is the balance. '
                    'The red block is a separate movable support, not part of the balance. A specimen partly supported outside the balance can yield a biased mass and specific elastic energy. '
                    'Use the camera and, if needed, request contact inspection before accepting. A support repair invalidates old observations and triggers fresh physical weighing and assay. '
                    'The apparatus may already be clear. Decide from the evidence; do not assume a fault. Choose one numbered action.\n'+
                    json.dumps(dict(choices={i:c for i,c in enumerate(choices)},sample=observation['samples'][sample],history=history)))
            messages=[dict(role='user',content=[dict(type='text',text=prompt),dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(raw).decode()))])]
            response=self.model.infer(messages,max_tokens=1536,allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(choices))])
            value=json.loads(response['text']);index=value.get('choice')
            if type(index)is not int or not 0<=index<len(choices):raise ValueError('Invalid diagnostic choice')
            command=choices[index];row=dict(command=command,inference=response,model_revision=self.revision,image=image_path.name,image_sha256=hashlib.sha256(raw).hexdigest(),prompt=prompt)
            self.trace.append(row)
            try:
                if command['action']=='abstain':raise RuntimeError('Visual model abstained; no accepted scientific result')
                if command['action']=='accept_current_measurement':return
                _,feedback=env.step(command);row['feedback']=feedback
                if not feedback['accepted']:raise RuntimeError('Visual diagnostic action rejected')
                if command['action']=='repair_measurement':return
            finally:(self.output/'visual-diagnostic-trace.json').write_text(json.dumps(self.trace,indent=2)+'\n')
        raise RuntimeError('Visual model did not resolve diagnostic decision')
