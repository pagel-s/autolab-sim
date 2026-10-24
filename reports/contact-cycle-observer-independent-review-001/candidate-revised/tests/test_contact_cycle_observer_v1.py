"""Actual immutable CPU records and read-only gateway boundaries; no solver steps."""
import copy
import hashlib
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
from labenv.contact_cycle_observer_v1 import RecordedCycles, digest, server

ROOT=Path(__file__).resolve().parents[1]
CAMPAIGN='reports/native-contact-short-cycle-cpu-002'
ASSESSMENT='reports/native-contact-short-cycle-cpu-v2-independent-assessment-001/qualification.json'


class RecordedCycleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory(dir=ROOT/'reports');cls.folder=Path(cls.temp.name)
        cls.catalog=cls.folder/'catalog.json'
        cls.catalog.write_text(json.dumps(dict(schema_version='contact-cycle-observer-catalog-1',
            campaign=CAMPAIGN,campaign_sha256=digest((ROOT/CAMPAIGN/'qualification.json').read_bytes()),
            assessment=ASSESSMENT,assessment_sha256=digest((ROOT/ASSESSMENT).read_bytes()))))
        cls.cycles=RecordedCycles(ROOT,cls.catalog)
    @classmethod
    def tearDownClass(cls):cls.temp.cleanup()

    def test_actual_four_profiles_preserve_mass_failure_and_exact_recorded_clocks(self):
        c=self.cycles;self.assertEqual(len(c.catalog['cases']),4)
        self.assertEqual(c.catalog['assessment']['status'],'not_qualified')
        self.assertIn('declared8g',c.catalog['assessment']['error'])
        for item in c.catalog['cases']:
            raw=c.payloads[item['id']];self.assertEqual(digest(raw),item['sha256']);d=json.loads(raw)
            self.assertEqual(len(d['frames']),97);self.assertEqual(len(d['surface_triangles']),300)
            self.assertAlmostEqual(d['actual_mass_g'],13.824,places=5)
            self.assertEqual(d['declared_mass_g'],8.0)
            self.assertEqual(len(d['curve']),item['recorded_steps'])
            for f in d['frames']:
                self.assertAlmostEqual(f['time_s'],(f['step']+1)*d['dt_s'])
                self.assertEqual(digest((ROOT/f['raw_path']).read_bytes()),f['raw_sha256'])
        c.guard()

    def test_digest_changes_and_path_escape_fail_closed_without_mutating_evidence(self):
        c=self.cycles
        with self.assertRaises(ValueError):c.path('/tmp/outside-catalog.json')
        with self.assertRaises(ValueError):c.raw(ROOT/CAMPAIGN/'qualification.json','0'*64)
        altered=copy.copy(c);altered.inputs=dict(c.inputs);altered.inputs[CAMPAIGN+'/qualification.json']='0'*64
        with self.assertRaises(ValueError):altered.guard()
        c.guard()

    def test_unrelated_or_unsupported_assessment_cannot_label_this_campaign(self):
        original=json.loads((ROOT/ASSESSMENT).read_text())
        for field,value in [('input_sha256',{}),('schema_version','unrelated-report'),
                ('status','passed'),('bounded_cpu_short_cycle_numerical_qualified',True)]:
            report=copy.deepcopy(original);report[field]=value
            path=self.folder/'unrelated-assessment.json';path.write_text(json.dumps(report))
            catalog=json.loads(self.catalog.read_text());catalog.update(assessment=str(path.relative_to(ROOT)),assessment_sha256=digest(path.read_bytes()))
            p=self.folder/'invalid-catalog.json';p.write_text(json.dumps(catalog))
            with self.assertRaises(ValueError):RecordedCycles(ROOT,p)

    def test_real_http_serves_only_fixed_cases_and_read_only_bounded_routes(self):
        web=server(ROOT,0,self.cycles);t=threading.Thread(target=web.serve_forever,daemon=True);t.start()
        def request(method,path,host=None):
            conn=http.client.HTTPConnection('127.0.0.1',web.server_port)
            conn.request(method,path,headers={}if host is None else{'Host':host})
            response=conn.getresponse();code=response.status;raw=response.read();conn.close();return code,raw
        try:
            code,raw=request('GET','/api/cycles');self.assertEqual(code,200);self.assertEqual(raw,self.cycles.catalog_bytes)
            item=self.cycles.catalog['cases'][0]
            code,raw=request('GET','/api/case?id='+item['id']);self.assertEqual(code,200);self.assertEqual(digest(raw),item['sha256'])
            for path,expected in [('/api/case?id=../../private',404),('/api/case?id=x&id=y',400),('/api/cycles?x=y',404),('/reports/private.json',404)]:
                self.assertEqual(request('GET',path)[0],expected)
            self.assertEqual(request('POST','/api/cycles')[0],405)
            self.assertEqual(request('GET','/api/cycles','external.invalid')[0],403)
            with patch.object(self.cycles,'guard',side_effect=ValueError('changed')):
                self.assertEqual(request('GET','/api/cycles')[0],503)
        finally:web.shutdown();web.server_close();t.join()


if __name__=='__main__':unittest.main()
