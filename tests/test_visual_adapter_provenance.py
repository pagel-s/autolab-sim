"""Native shutdown must not erase the adapter's source/vision-mode record."""
import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class VisualAdapterProvenance(unittest.TestCase):
 def test_source_persisted_before_native_process_exit(self):
  wrapper=ROOT/'scripts/run_full_cell_visual_agent.py'
  with tempfile.TemporaryDirectory() as temp:
   output=Path(temp)/'run'
   code='''
import os,runpy,sys,types
from pathlib import Path
import labenv
recording=types.ModuleType('labenv.episode_video');recording.EpisodeVideo=type('Video',(),{})
transport=types.ModuleType('labenv.remote_model');transport.RemoteTextModel=type('Model',(),{'__init__':lambda self,*a,**k:None})
sys.modules[recording.__name__]=recording;labenv.episode_video=recording
sys.modules[transport.__name__]=transport;labenv.remote_model=transport
wrapper=Path(sys.argv[1]);output=Path(sys.argv[2])
def runner(*a,**k):
 output.mkdir();(output/'source').mkdir()
 transport.RemoteTextModel('http://localhost','test')
 os._exit(0)
runpy.run_path=runner
sys.argv=[str(wrapper),'--visual','--output-dir',str(output)]
exec(compile(wrapper.read_bytes(),str(wrapper),'exec'),{'__file__':str(wrapper),'__name__':'__main__'})
'''
   subprocess.run([sys.executable,'-c',code,str(wrapper),str(output)],cwd=ROOT,check=True,timeout=10)
   metadata=json.loads((output/'visual-adapter.json').read_text())
   self.assertTrue(metadata['visual'])
   self.assertEqual(metadata['source_sha256'],hashlib.sha256(wrapper.read_bytes()).hexdigest())
   self.assertEqual((output/'source/visual_adapter.py').read_bytes(),wrapper.read_bytes())
