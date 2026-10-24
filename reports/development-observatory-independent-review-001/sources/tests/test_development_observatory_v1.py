import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from labenv.development_observatory_v1 import RECORDS, digest, load_catalog, server, snapshot


class ObservatoryTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)

    def write(self,alias,data):
        path=self.root/RECORDS[alias][0];path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(data));return path

    def test_missing_evidence_never_becomes_success_and_actual_units_are_kept(self):
        empty=snapshot(self.root);self.assertIsNone(empty['biology']['integrity']);self.assertIsNone(empty['physics']['actual_steps'])
        self.write('biology',dict(status='completed',calls=[{}],decisions=[dict(index=0,status='completed',
            explanation='I defer',command={'action':'abstain'},step={'info':{'public_response':{'new_acquisitions':0}}})],final={'kind':'abstention'}))
        self.write('physics_case',{'samples':[dict(step=1,iteration=95,metrics=dict(maximum_actual_iteration_update_m=1.4e-6,fixed_state_z_residual_RMS_N=.26))]})
        self.write('physics',dict(actual_solver_step_calls=4,force_acquisition_qualified=False))
        actual=snapshot(self.root);self.assertEqual(actual['biology']['actual_calls'],1);self.assertEqual(actual['biology']['new_acquisitions'],0)
        self.assertEqual(actual['biology']['decisions'][0]['explanation'],'I defer');self.assertAlmostEqual(actual['physics']['samples'][0]['update_um'],1.4)
        self.assertFalse(actual['physics']['force_qualified']);self.assertIsNone(actual['physics']['full_lab_qualified'])

    def test_actual_http_receipts_stale_reads_private_records_and_mutations(self):
        path=self.write('biology',{'status':'running','decisions':[]});self.write('biology_review',{'private_future_truth':[42]})
        web=server(0,self.root);thread=threading.Thread(target=web.serve_forever,daemon=True);thread.start()
        self.addCleanup(web.server_close);self.addCleanup(web.shutdown);base=f'http://127.0.0.1:{web.server_port}'
        with urlopen(base+'/api/evidence')as response:data=json.load(response)
        self.assertNotIn('private_future_truth',json.dumps(data))
        sha=digest(path.read_bytes());receipt=base+'/api/receipt?id=biology&sha='+sha
        with urlopen(receipt)as response:self.assertEqual(response.read(),path.read_bytes())
        path.write_text('{"status":"completed"}')
        for request,code in [(receipt,409),(base+'/api/receipt?id=biology_review&sha=x',403),
            (base+'/api/receipt?id=../../secret&sha=x',404),(Request(base+'/api/evidence',data=b'{}'),405),
            (Request(base+'/api/evidence',headers={'Host':'untrusted.example'}),403)]:
            with self.assertRaises(HTTPError)as exc:urlopen(request)
            self.assertEqual(exc.exception.code,code)

    def test_report_symlink_cannot_escape_allowlist(self):
        external=self.root/'outside.json';external.write_text('{}');path=self.root/RECORDS['biology'][0]
        path.parent.mkdir(parents=True);path.symlink_to(external)
        with self.assertRaises(ValueError):snapshot(self.root)

    def test_configurable_report_catalog_keeps_evaluator_receipts_private(self):
        path=self.root/'catalog.json';data=dict(schema_version='development-observatory-catalog-1',records={k:v[0]for k,v in RECORDS.items()})
        data['records']['biology']='reports/another-campaign/agent.json';path.write_text(json.dumps(data));catalog=load_catalog(path)
        target=self.root/data['records']['biology'];target.parent.mkdir(parents=True);target.write_text('{"calls":[{},{}]}')
        self.assertEqual(snapshot(self.root,catalog)['biology']['actual_calls'],2);self.assertFalse(catalog['biology_review'][1])
        data['records']['biology']='reports/../hidden.json';path.write_text(json.dumps(data))
        with self.assertRaises(ValueError):load_catalog(path)
