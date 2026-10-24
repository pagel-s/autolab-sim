"""Pure fixture projections/manifest readers. No actual export/service/HTTP."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from export_xrd_operator_candidate_v1 import project_trajectory,scan_projection,verified,encoded
from serve_xrd_operator_candidate_v1 import bundle_reader
HERE=Path(__file__).resolve().parent


def scan():
    return {'id':'scan-000','specimen':'unknown','window':'partial','exposure':1.,
        'edges_degree':[25.63+i*.01 for i in range(268)],'counts':[i%7 for i in range(267)],
        'private_seed':89111,'actual_nuisance':{'offset':-.12},'expected_means':[4.]*267}


def fixture():
    trace=[{'command':{'action':'acquire','specimen':'unknown','window':'partial','exposure':1.},
        'receipt':{'accepted':True,'time_cost_ticks':367,'observation':scan()}},
        {'command':{'action':'analyze','mode':'nominal'},'receipt':{'accepted':True,'time_cost_ticks':100,
        'analysis':{'mode':'nominal','estimate':{'anatase_mass_fraction':.062988,'private_truth':.35},'unknown_ids':['scan-000'],'reference_ids':[]}}},
        {'command':{'action':'report_fraction','anatase_mass_fraction':.062988,'evidence_ids':['scan-000']},'receipt':{'accepted':True,'time_cost_ticks':0}}]
    summary={'reported_fraction':.062988,'absolute_error':.287012,'accurate':False,'scans':1,'time_ticks':467,'decisions':3}
    return trace,summary


class XRDOperatorCandidateTests(unittest.TestCase):
    def test_actual_command_value_not_truth_plus_error(self):
        trace,summary=fixture();summary['absolute_error']=.99
        result=project_trajectory(trace,summary,case=1,policy='nominal',source={})
        self.assertEqual(result['reported_fraction'],trace[-1]['command']['anatase_mass_fraction'])
        self.assertNotEqual(result['reported_fraction'],.35-summary['absolute_error'])
    def test_hidden_inputs_not_projected(self):
        trace,summary=fixture();out=project_trajectory(trace,summary,case=1,policy='nominal',source={})
        raw=json.dumps(out)
        for name in ('private_seed','actual_nuisance','expected_means','private_truth','89111'):
            self.assertNotIn(name,raw)
        self.assertTrue(out['post_episode_evaluator']['never_agent_input'])
    def test_all_bins_and_counts_are_exact_no_downsampling(self):
        s=scan();result=scan_projection(s)
        self.assertEqual(result['counts'],s['counts']);self.assertEqual(result['edges_degree'],s['edges_degree'])
        self.assertEqual(result['bins'],267);self.assertEqual(result['total_counts'],sum(s['counts']))
    def test_fraction_or_cost_contradicts_review_refused(self):
        for key,value in [('reported_fraction',.35),('time_ticks',466),('scans',2),('decisions',4)]:
            trace,summary=fixture();summary[key]=value
            with self.assertRaises(ValueError):project_trajectory(trace,summary,case=0,policy='nominal',source={})
    def test_noninteger_negative_nonfinite_or_wrong_bins_refused(self):
        for change in ('negative','float','edges','length'):
            s=scan()
            if change=='negative':s['counts'][0]=-1
            elif change=='float':s['counts'][0]=1.5
            elif change=='edges':s['edges_degree'][0]=float('nan')
            else:s['counts'].pop()
            with self.assertRaises(ValueError):scan_projection(s)
    def test_command_scan_identity_substitution_refused(self):
        trace,summary=fixture();trace[0]['command']['specimen']='reference'
        with self.assertRaises(ValueError):project_trajectory(trace,summary,case=0,policy='nominal',source={})
    def test_rejected_or_missing_terminal_report_refused(self):
        trace,summary=fixture();trace[-1]['receipt']['accepted']=False
        with self.assertRaises(ValueError):project_trajectory(trace,summary,case=0,policy='nominal',source={})
        trace,summary=fixture()
        with self.assertRaises(ValueError):project_trajectory(trace[:-1],summary,case=0,policy='nominal',source={})
    def test_timeline_uses_actual_recorded_costs(self):
        trace,summary=fixture();out=project_trajectory(trace,summary,case=0,policy='nominal',source={})
        self.assertEqual([(s['start_tick'],s['end_tick']) for s in out['timeline']],[(0,367),(367,467),(467,467)])
        self.assertEqual(out['synthetic_seconds'],467*.05);self.assertEqual(out['policy_kind'],'SCRIPTED')
    def test_fixed_source_tamper_and_path_traversal_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'safe.json').write_bytes(b'{}');digest=hashlib.sha256(b'{}').hexdigest()
            self.assertEqual(verified(root,'safe.json',digest),b'{}')
            (root/'safe.json').write_bytes(b'{ }')
            with self.assertRaises(ValueError):verified(root,'safe.json',digest)
            with self.assertRaises(ValueError):verified(root,'../escape.json',digest)
    def test_server_reader_whitelist_tamper_private_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'data.json').write_bytes(b'{}');(root/'private-seed.json').write_bytes(b'999')
            manifest={'schema_version':'synthetic-xrd-operator-bundle-candidate-1','private_source_files_published':False,'files':{'data.json':hashlib.sha256(b'{}').hexdigest()}}
            (root/'manifest.json').write_bytes(encoded(manifest));reader=bundle_reader(root)
            self.assertEqual(reader('data.json'),b'{}')
            for path in ('../private-seed.json','private-seed.json','/data.json','%2e%2e/private','data.json?x=private'):
                with self.assertRaises(ValueError):reader(path)
            (root/'data.json').write_bytes(b'changed')
            with self.assertRaises(ValueError):reader('data.json')
    def test_no_private_original_evaluator_route(self):
        source=(HERE/'export_xrd_operator_candidate_v1.py').read_text()
        self.assertNotIn('evaluator-only.json',source);self.assertNotIn('shutil.copytree',source)
        self.assertIn("summary['reported_fraction']",source)
        self.assertNotIn('serve_forever',source)
    def test_ui_scope_and_switch_resets_stale_scan(self):
        html=(HERE/'xrd-operator-candidate-v1.html').read_text();js=(HERE/'xrd-operator-candidate-v1.js').read_text()
        self.assertIn('Both policies are scripted. No LLM.',html)
        self.assertIn('Post-episode evaluator',html);self.assertIn('for="scan"',html);self.assertIn('for="method"',html)
        self.assertIn("state.caseId=c.id;state.scanId=null;render()",js)
        self.assertIn('scans.some(s=>s.id===old)',js)
        self.assertNotIn('innerHTML',js);self.assertNotIn('downsample',js)


if __name__=='__main__':unittest.main()
