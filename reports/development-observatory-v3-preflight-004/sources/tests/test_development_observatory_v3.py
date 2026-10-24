import hashlib
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request,urlopen
from labenv.development_observatory_v1 import RECORDS,load_catalog
from labenv.development_observatory_v3 import build_snapshot,server

ROOT=Path(__file__).resolve().parents[1]


class EvidenceStateObserverTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name)
        self.catalog=load_catalog(ROOT/'reports/development-observatory-catalog-002/catalog.json')
        for alias,(relative,_) in self.catalog.items():
            if alias=='biology_review':continue
            source=ROOT/relative
            if alias=='biology':source=ROOT/'reports/development-observatory-http-003/displayed-actor.json'
            path=self.root/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(source.read_bytes())
    def tearDown(self):self.temp.cleanup()
    def actor_path(self):return self.root/self.catalog['biology'][0]
    def test_actual_public_state_receipts_and_private_payload_boundary(self):
        data,receipts=build_snapshot(self.root,self.catalog)
        self.assertEqual(data['schema_version'],'development-observatory-3')
        self.assertEqual(data['biology']['decisions'][1]['effect']['kind'],'refused')
        self.assertEqual(data['biology']['evidence_state']['contexts'][2]['controls'],'not_acquired')
        self.assertIsNone(data['biology']['integrity'])
        for pointer in data['sources']:
            self.assertEqual(pointer['receipt_available'],RECORDS[pointer['id']][1])
            if pointer['receipt_available']:
                raw=receipts[pointer['id']]
                self.assertEqual(hashlib.sha256(raw).hexdigest(),pointer['receipt_sha256'])
                body=json.loads(raw);self.assertEqual(body['schema_version'],'observatory-public-projection-receipt-2')
                self.assertEqual(body['display'],data['biology' if pointer['id']=='biology'else'physics'])
    def test_requested_command_does_not_supply_evidence(self):
        path=self.actor_path();actor=json.loads(path.read_bytes())
        actor['decisions'][-1]['command']={'action':'acquire_controls','context':'DH5'}
        path.write_text(json.dumps(actor))
        data,_=build_snapshot(self.root,self.catalog)
        self.assertEqual(data['biology']['evidence_state']['contexts'][2]['controls'],'not_acquired')
        self.assertEqual(data['biology']['decisions'][-1]['effect']['kind'],'pending')
    def test_racing_actor_refuses_mixed_snapshot(self):
        import labenv.development_observatory_v3 as module
        original=module.raw_record
        def changed(root,alias,catalog):
            raw,relative,public=original(root,alias,catalog)
            return (raw+b' ',relative,public)if alias=='biology'else(raw,relative,public)
        with patch.object(module,'raw_record',changed),self.assertRaises(ValueError):
            build_snapshot(self.root,self.catalog)
    def test_actual_http_projection_digest_private_routes_and_source_guard(self):
        broken=False
        def guard():
            if broken:raise ValueError('source changed')
        web=server(0,self.root,guard,self.catalog)
        thread=threading.Thread(target=web.serve_forever,daemon=True);thread.start()
        def get(path,method='GET',headers=None):
            request=Request(f'http://127.0.0.1:{web.server_port}'+path,method=method,headers=headers or{})
            try:
                with urlopen(request,timeout=5)as response:return response.status,response.read()
            except HTTPError as error:return error.code,error.read()
        try:
            code,raw=get('/api/evidence');self.assertEqual(code,200);data=json.loads(raw)
            pointer=next(p for p in data['sources']if p['id']=='biology')
            url='/api/receipt?'+urlencode({'id':'biology','sha':pointer['receipt_sha256']})
            code,raw=get(url);self.assertEqual(code,200)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pointer['receipt_sha256'])
            self.assertEqual(get('/api/receipt?id=software&sha=0')[0],403)
            self.assertEqual(get('/api/receipt?id=biology&sha=0')[0],409)
            self.assertEqual(get('/api/evidence',headers={'Host':'untrusted.example'})[0],403)
            self.assertEqual(get('/api/evidence','POST')[0],405)
            broken=True;self.assertEqual(get('/api/evidence')[0],503)
        finally:web.shutdown();web.server_close();thread.join()


if __name__=='__main__':unittest.main()
