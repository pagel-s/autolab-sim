import base64,hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from labenv.mobile_visual_diagnostic import VisualDiagnosticController
class Env:
    def __init__(self):self.state={};self.commands=[]
    def observe(self):return dict(samples={'specimen':{'state':dict(self.state)}})
    def step(self,command):
        self.commands.append(command)
        if command['action']=='diagnose_measurement':self.state['support_contact_detected']=True
        else:self.state.clear()
        return self.observe(),dict(accepted=True,inspection=dict(support_contact_N=.03))
class VisualDiagnosticTests(unittest.TestCase):
    def test_model_selected_inspection_repair_and_acceptance(self):
        with tempfile.TemporaryDirectory() as directory:
            c=VisualDiagnosticController('http://127.0.0.1:8792/v1','model','revision',directory,lambda:b'camera')
            c.model.infer=lambda *a,**kw:dict(text=json.dumps(dict(choice=[1,3,0][len(c.trace)])))
            env=Env();c(env,'specimen');c(env,'specimen')
            self.assertEqual([a['action'] for a in env.commands],['diagnose_measurement','repair_measurement'])
            self.assertEqual(len(c.trace),3)
            self.assertNotIn('true_mass',c.trace[0]['prompt'])
            self.assertTrue((Path(directory)/'visual-diagnostic-trace.json').exists())
    def test_acceptance_is_not_secretly_replaced_with_repair(self):
        with tempfile.TemporaryDirectory() as directory:
            c=VisualDiagnosticController('http://127.0.0.1:8792/v1','model','revision',directory,lambda:b'camera')
            c.model.infer=lambda *a,**kw:dict(text='{"choice":0}')
            env=Env();c(env,'specimen');self.assertEqual(env.commands,[])
    def test_named_views_sent_and_persisted_in_the_same_order(self):
        with tempfile.TemporaryDirectory() as directory:
            frames={'front':b'front-camera','side':b'side-camera','back':b'back-camera'}
            c=VisualDiagnosticController('http://127.0.0.1:8792/v1','model','revision',directory,lambda:frames)
            requests=[]
            def infer(messages,**kw):
                requests.append(messages);return dict(text='{"choice":0}')
            c.model.infer=infer;c(Env(),'specimen')
            sent=[base64.b64decode(item['image_url']['url'].split(',',1)[1]) for item in requests[0][0]['content'] if item['type']=='image_url']
            self.assertEqual(sent,list(frames.values()))
            row=json.loads((Path(directory)/'visual-diagnostic-trace.json').read_text())[0]
            self.assertEqual([i['view'] for i in row['images']],list(frames))
            for image,raw in zip(row['images'],frames.values()):
                self.assertEqual((Path(directory)/image['image']).read_bytes(),raw)
                self.assertEqual(image['image_sha256'],hashlib.sha256(raw).hexdigest())
    def test_empty_or_excess_camera_views_rejected_before_inference(self):
        for views in ({},{'front':b''},{str(i):b'image' for i in range(5)}):
            with self.subTest(views=views),tempfile.TemporaryDirectory() as directory:
                c=VisualDiagnosticController('http://127.0.0.1:8792/v1','model','revision',directory,lambda:views)
                with patch.object(c.model,'infer') as infer:
                    with self.assertRaises(ValueError):c(Env(),'specimen')
                    infer.assert_not_called()
    def test_inference_failure_preserves_public_request_and_views(self):
        with tempfile.TemporaryDirectory() as directory:
            c=VisualDiagnosticController('http://127.0.0.1:8792/v1','model','revision',directory,lambda:{'side':b'camera'},max_tokens=512)
            with patch.object(c.model,'infer',side_effect=RuntimeError('malformed response')):
                with self.assertRaises(RuntimeError):c(Env(),'specimen')
            request=json.loads((Path(directory)/'visual-diagnostic-requests.jsonl').read_text())
            self.assertEqual(request['max_tokens'],512)
            self.assertIn('diagnose_measurement',request['prompt'])
            self.assertEqual((Path(directory)/request['images'][0]['image']).read_bytes(),b'camera')
            self.assertEqual(c.trace,[])
    def test_nonlocal_endpoint_rejected(self):
        with self.assertRaises(ValueError):VisualDiagnosticController('https://example.com','m','r','.',lambda:b'')
