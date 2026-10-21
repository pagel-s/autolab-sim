import json,tempfile,unittest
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
    def test_nonlocal_endpoint_rejected(self):
        with self.assertRaises(ValueError):VisualDiagnosticController('https://example.com','m','r','.',lambda:b'')
