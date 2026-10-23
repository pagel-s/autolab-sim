"""Privacy, attribution and immutable-receipt boundaries of the operator view."""
import hashlib
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from urllib.parse import urlencode

from labenv.application_evidence_v1 import CONFIG,bind_assessment,handler_for,load_catalog,snapshot,state


class ApplicationEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.spec=dict(id='biology-test',kind='cfps',domain='Biology',title='Transfer',reports={
            'campaign':'reports/case/run.json','agent':'reports/case/agent.json','review':'reports/case/qualification.json'},views=[],assessment_bases={'review':'folder'})
        self.write(CONFIG,dict(schema_version='frontier-applications-1',applications=[self.spec]))
        self.write('reports/case/run.json',dict(status='completed'))
        self.public=dict(acquired_target_observations={'PS':dict(controls=None,recipes={})},budget=dict(limit=8,spent=0,remaining=8))
        self.write('reports/case/agent.json',dict(status='running',decisions=[dict(index=0,status='requesting',observation=self.public)],final=None,
            evaluator_only_hidden_future_outcome=9999))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self,name,value):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True)
        p.write_text(json.dumps(value,indent=2)+'\n')
        return p

    def test_completed_status_cannot_supply_unrecorded_conclusion_safety_or_liveness(self):
        s=state(self.root,'biology-test')
        self.assertEqual(s['reported_status'],'completed')
        self.assertFalse(s['process_liveness_inferred'])
        self.assertIsNone(s['evidence']['final'])
        self.assertEqual(s['assessment']['status'],'not_recorded')
        self.assertEqual(s['monitored_safety']['status'],'not_scored_by_this_view')
        self.assertNotIn('9999',json.dumps(s))
        self.assertIsNone(s['decisions'][0]['action'])
        self.assertIsNone(s['decisions'][0]['released_explanation'])

    def test_cached_reread_and_new_acquisition_are_distinct(self):
        agent=dict(decisions=[dict(index=0,status='completed',observation=self.public,
                   action=dict(action='acquire_controls'),response=dict(new_acquisitions=1,cached=False)),
                   dict(index=1,status='completed',observation=self.public,action=dict(action='acquire_controls'),
                   response=dict(new_acquisitions=0,cached=True))],final=None)
        self.write('reports/case/agent.json',agent)
        s=state(self.root,'biology-test')
        self.assertEqual(s['evidence']['budget']['spent_from_completed_responses'],1)
        self.assertTrue(s['decisions'][1]['response']['cached'])
        self.assertEqual(s['evidence']['fresh_simulated_preparations'],0)
        self.assertEqual(s['evidence']['new_empirical_experiments'],0)

    def test_assessment_hash_tampering_never_remains_bound(self):
        raw=self.write('reports/case/raw.json',dict(result=4))
        self.write('reports/case/qualification.json',dict(status='passed',execution_integrity_passed=True,
            recorded_source_recommendation_completed=False,checks=[dict(name='fixture',passed=True)],
            input_sha256={'raw.json':hashlib.sha256(raw.read_bytes()).hexdigest()}))
        before=state(self.root,'biology-test')['assessment']
        self.assertTrue(before['raw_inputs_match'])
        self.assertFalse(before['flags']['recorded_source_recommendation_completed'])
        raw.write_text('{}')
        after=state(self.root,'biology-test')['assessment']
        self.assertFalse(after['raw_inputs_match'])
        self.assertTrue(after['flags']['execution_integrity_passed']) # attributed, not rewritten
        self.assertNotIn('scientifically_valid',after)

    def test_nested_hash_map_cannot_escape_report_directory(self):
        self.write('reports/case/qualification.json',dict(status='passed',input_sha256={'../../secret.json':'0'*64}))
        a=bind_assessment(self.root,snapshot(self.root,'reports/case/qualification.json'),'folder')
        self.assertFalse(a['raw_inputs_match'])
        self.assertIn('Canonical relative',a['binding_error'])

    def test_root_and_folder_bindings_are_explicit_not_guessed(self):
        raw=self.write('reports/case/raw.json',dict(result=5));digest=hashlib.sha256(raw.read_bytes()).hexdigest()
        self.write('reports/case/qualification.json',dict(status='passed',checks={'bound':True},input_sha256={'reports/case/raw.json':digest}))
        record=snapshot(self.root,'reports/case/qualification.json')
        self.assertTrue(bind_assessment(self.root,record,'root')['raw_inputs_match'])
        self.assertTrue(bind_assessment(self.root,record,'root')['checks_passed'])
        self.assertFalse(bind_assessment(self.root,record,'folder')['raw_inputs_match'])
        self.assertFalse(bind_assessment(self.root,record)['raw_inputs_match'])

    def test_rejected_wells_and_malformed_checks_cannot_inflate_evidence(self):
        self.public['acquired_target_observations']['PS']['recipes']['recipe-a']=dict(
            readings=[dict(quality='reported'),dict(quality='source_rejected')],source_csv_line=1,source_sha256='a'*64)
        self.write('reports/case/agent.json',dict(decisions=[dict(index=0,observation=self.public)],final=None))
        acquired=state(self.root,'biology-test')['evidence']['acquired'][0]
        self.assertEqual(acquired['reported_wells'],1)
        self.assertEqual(acquired['rejected_or_unreported_wells'],1)
        for checks in ([True],{'x':'truthy'},'passed'):
            self.write('reports/case/qualification.json',dict(checks=checks))
            self.assertFalse(state(self.root,'biology-test')['assessment']['checks_passed'])

    def test_catalog_rejects_duplicate_apps_outside_reports_and_external_views(self):
        values=[dict(self.spec,reports={'agent':'../secret.json'}),
                dict(self.spec,reports={'agent':'configs/secret.json'}),
                dict(self.spec,views=[dict(url='https://attacker.example/')])]
        for bad in values:
            self.write(CONFIG,dict(schema_version='frontier-applications-1',applications=[bad]))
            with self.assertRaises(ValueError):load_catalog(self.root)
        self.write(CONFIG,dict(schema_version='frontier-applications-1',applications=[self.spec,self.spec]))
        with self.assertRaises(ValueError):load_catalog(self.root)

    def test_report_symlink_outside_owned_root_is_rejected(self):
        with tempfile.TemporaryDirectory()as outside:
            p=Path(outside)/'secret.json';p.write_text('{}')
            target=self.root/'reports/case/escape.json';target.symlink_to(p)
            with self.assertRaises(ValueError):snapshot(self.root,'reports/case/escape.json')

    def test_http_exact_receipt_bytes_stale_digest_and_mutations(self):
        catalog=load_catalog(self.root)
        server=ThreadingHTTPServer(('127.0.0.1',0),handler_for(self.root,catalog,{}))
        t=Thread(target=server.serve_forever,daemon=True);t.start()
        def request(path,method='GET',host=None):
            c=HTTPConnection('127.0.0.1',server.server_port,timeout=5)
            c.request(method,path,headers={}if host is None else{'Host':host})
            r=c.getresponse();raw=r.read();code=r.status;c.close();return code,raw
        try:
            snap=snapshot(self.root,'reports/case/agent.json')
            url='/evidence?'+urlencode(dict(path=snap['path'],sha256=snap['sha256']))
            status,raw=request(url)
            self.assertEqual(status,200)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),snap['sha256'])
            self.write(snap['path'],dict(status='advanced'))
            self.assertEqual(request(url)[0],409)
            for method in ('POST','PUT','PATCH','DELETE'):
                self.assertEqual(request('/api/action',method)[0],405)
            self.assertEqual(request('/health',host='untrusted.example')[0],403)
            self.assertEqual(request('/api/state?application=biology-test&application=other')[0],409)
            self.assertEqual(request('/evidence?path=../../etc/passwd&sha256=x')[0],409)
            self.assertEqual(request('/evidence?path=reports/case/not-allowlisted.json&sha256=x')[0],409)
        finally:
            server.shutdown();server.server_close();t.join()


if __name__=='__main__':unittest.main()
