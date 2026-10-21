"""Camera-conditioned native scientific agent, with frozen own-world snapshots.

No evaluator routes are used. Image bytes, public observation revision, physics
step and transport hash must agree before inference. The service independently
records the actual image hashes it receives.
"""
import base64
import hashlib
import json
from urllib.request import urlopen
from .native_agent import NativeScientificAgent,public_messages


class NativeVisualScientificAgent(NativeScientificAgent):
    def __init__(self,*args,camera_endpoint,**kwargs):
        super().__init__(*args,explain=False,choice_token_cap=1536,**kwargs)
        self.camera_endpoint=camera_endpoint.rstrip('/');self.images=[]

    def act(self,observation):
        self.images=[];return super().act(observation)

    def messages(self,observation,menu,history):
        content=[];self.images=[]
        for view in ('oblique','side','overhead'):
            path=f'/world/{self.world}/camera/{view}?revision={observation["revision"]}'
            with urlopen(self.camera_endpoint+path,timeout=15) as response:
                raw=response.read();revision=int(response.headers['X-Observation-Revision'])
                step=int(response.headers['X-Physics-Step']);digest=response.headers['X-Image-SHA256']
                if response.headers.get_content_type()!='image/png':raise ValueError('Expected a native PNG camera snapshot')
            if revision!=observation['revision'] or hashlib.sha256(raw).hexdigest()!=digest:raise ValueError('Camera/observation provenance mismatch')
            file=self.output.parent/f'agent-world-{self.world}-revision-{revision}-{view}.png';file.write_bytes(raw)
            self.images.append(dict(world=self.world,view=view,revision=revision,step=step,image=file.name,image_sha256=digest))
            content.extend([dict(type='text',text='Fixed station-relative camera view: '+view),
                dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(raw).decode()))])
        if len({v['step'] for v in self.images})!=1:raise ValueError('Diagnostic camera views do not share one physics step')
        messages=public_messages(observation,menu,history)
        messages.append(dict(role='user',content=[dict(type='text',text='These are actual views of this released specimen at the measurement station. The balance pan is teal; the separate fixture support is red. The orange/yellow specimen must be interpreted relative to those surfaces. Images alone may not resolve small contacts; a force diagnostic is an available action.'),
            *content,dict(type='text',text='Available operations: '+json.dumps({i:c for i,c in enumerate(menu)})+'. Choose from these operations using the images and public readings.')]))
        return messages

    def save(self):
        if self.trace and self.images:self.trace[-1]['images']=self.images
        super().save()
