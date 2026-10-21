"""Explicit visual transport adapter over the unchanged full-cell runner.

Captures raw current camera pixels; no HUD, hidden state, evaluator labels or
human-console metadata reaches the agent. The process-local adapters retain the
same command interface and physical evaluator as the text-only runner.
"""
import argparse,base64,hashlib,io,json,runpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser();p.add_argument('--visual',action='store_true');args,runner_args=p.parse_known_args()
if '--output-dir' not in runner_args:p.error('An explicit new output directory is required')
out=Path(runner_args[runner_args.index('--output-dir')+1]).resolve()
source=Path(__file__).read_bytes();frames={}
def save_adapter():
 if out.exists():
  (out/'source').mkdir(exist_ok=True)
  (out/'source'/'visual_adapter.py').write_bytes(source)
  (out/'visual-adapter.json').write_text(json.dumps(dict(visual=args.visual,source_sha256=hashlib.sha256(source).hexdigest(),scope='Actual full-cell action loop with raw camera input and unchanged independent physics evaluator',assistance='Public skill mask and exact numbered-choice grammar; privileged robot skills'),indent=2)+'\n')
import labenv.episode_video as recording
OriginalVideo=recording.EpisodeVideo
class RawCameraRecording(OriginalVideo):
 def capture(self):
  import numpy as np
  from PIL import Image
  pixels=self.backend.camera.get_rgba()
  if pixels is not None and pixels.size:
   b=io.BytesIO();Image.fromarray(pixels[:,:,:3].astype(np.uint8)).save(b,format='PNG');frames['png']=b.getvalue();frames['physics_step']=self.backend.physics_steps
  return super().capture()
recording.EpisodeVideo=RawCameraRecording
import labenv.remote_model as transport
OriginalModel=transport.RemoteTextModel
class CameraModel(OriginalModel):
 def __init__(self,*model_args,**model_kwargs):
  super().__init__(*model_args,**model_kwargs)
  # Native application shutdown can exit Python without unwinding runpy.
  # Persist provenance before inference rather than relying on outer finally.
  save_adapter()
 def infer(self,messages,**kwargs):
  messages=[dict(m) for m in messages]
  if args.visual:
   if 'png' not in frames:raise RuntimeError('No actual camera observation available')
   messages[-1]['content']=[dict(type='text',text=messages[-1]['content']),dict(type='image_url',image_url=dict(url='data:image/png;base64,'+base64.b64encode(frames['png']).decode()))]
  result=super().infer(messages,**kwargs)
  result['visual_observation']=dict(enabled=args.visual,physics_step=frames.get('physics_step') if args.visual else None,sha256=hashlib.sha256(frames['png']).hexdigest() if args.visual else None,raw_camera_no_overlays=True)
  if args.visual:
   images=out/'agent-observations';images.mkdir(exist_ok=True);(images/(result['visual_observation']['sha256']+'.png')).write_bytes(frames['png'])
  return result
transport.RemoteTextModel=CameraModel
sys.argv=[str(ROOT/'scripts/run_full_cell_agent.py'),*runner_args]
try:runpy.run_path(str(ROOT/'scripts/run_full_cell_agent.py'),run_name='__main__')
finally:
 save_adapter()
