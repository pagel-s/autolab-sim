"""Actual failed model procedure retains refusals; altered boundaries are rejected."""
from copy import deepcopy
import json
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest

from labenv.room_procedure_evidence import export_procedure,client_boundaries,evidence_input,observer_assessment_bound

ROOT=Path(__file__).resolve().parents[1]
TRANSFER=ROOT/'reports/native-room-probe-transfer-001'


class ProcedureEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.procedure,cls.bindings=export_procedure(ROOT,TRANSFER/'execution/session/physical')
        cls.trace=json.loads((TRANSFER/'execution/session/client-world-0.json').read_text())

    def test_actual_failed_model_procedure_is_bound_without_becoming_scientific_success(self):
        p=self.procedure;self.assertEqual(p['procedure'],json.loads((TRANSFER/'plan.json').read_text()))
        self.assertGreaterEqual(p['provenance_checks'],p['captured_provenance_checks'])
        self.assertFalse(p['scientific_success_inferred']);self.assertFalse(p['new_inference_during_execution'])
        self.assertFalse(p['rehearsal_benefit_established']);self.assertTrue(p['reference_motion'])
        rows=client_boundaries(self.trace,p,0,0)['commands']
        self.assertEqual([r['device_result']['status']for r in rows],['completed','completed','refused','refused'])
        self.assertEqual(rows[-1]['device_result']['reason'],'current_mass_and_assay_required')
        self.assertTrue(all(r['scientific_validity_inferred']is False for r in rows))

    def test_only_reports_and_public_experiment_json_can_be_bound(self):
        self.assertEqual(evidence_input(ROOT,'configs/experiments/room-probe-v5-evaluation.json'),ROOT/'configs/experiments/room-probe-v5-evaluation.json')
        for name in('../outside.json','/tmp/outside.json','labenv/agents.py','.env','configs/experiments/token.txt'):
            with self.assertRaises(ValueError):evidence_input(ROOT,name)

    def test_observer_gate_checks_both_current_source_and_public_experiment_bytes(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);source=root/'viewer/room.js';source.parent.mkdir();source.write_text('source fixture')
            config=root/'configs/experiments/cases.json';config.parent.mkdir(parents=True);config.write_text('{"split":"fixture"}')
            report=dict(status='passed',workflow_qualification_inferred=False,checks=[dict(passed=True)],
                source_sha256={'viewer/room.js':hashlib.sha256(source.read_bytes()).hexdigest()},
                input_sha256={'configs/experiments/cases.json':hashlib.sha256(config.read_bytes()).hexdigest()})
            self.assertTrue(observer_assessment_bound(root,report))
            config.write_text('{"split":"changed"}');self.assertFalse(observer_assessment_bound(root,report))
            report['input_sha256']['configs/experiments/cases.json']=hashlib.sha256(config.read_bytes()).hexdigest()
            source.write_text('changed source fixture');self.assertFalse(observer_assessment_bound(root,report))

    def test_observer_gate_rejects_workflow_promotion_or_unscoped_repository_input(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);source=root/'source.py';source.write_text('fixture');private=root/'.env';private.write_text('fixture only')
            report=dict(status='passed',workflow_qualification_inferred=False,checks=[dict(passed=True)],
                source_sha256={'source.py':hashlib.sha256(source.read_bytes()).hexdigest()},input_sha256={'.env':hashlib.sha256(private.read_bytes()).hexdigest()})
            with self.assertRaises(ValueError):observer_assessment_bound(root,report)
            report['workflow_qualification_inferred']=True;self.assertFalse(observer_assessment_bound(root,report))

    def test_wrong_world_or_changed_model_prefix_cannot_be_displayed_as_bound_delivery(self):
        bad=deepcopy(self.trace);bad['world']=1
        with self.assertRaisesRegex(ValueError,'Own-world'):client_boundaries(bad,self.procedure,0,0)
        bad=deepcopy(self.trace);actions=[r for r in bad['events']if r['kind']=='action'];actions[0]['command']=dict(action='accept_result')
        with self.assertRaisesRegex(ValueError,'prefix'):client_boundaries(bad,self.procedure,0,0)

    def test_pending_and_failed_client_requests_do_not_become_native_completions(self):
        bad=deepcopy(self.trace);first=next(r for r in bad['events']if r['kind']=='action');bad['events']=[first]
        first['status']='requesting';first.pop('next_observation')
        row=client_boundaries(bad,self.procedure,0,0)['commands'][0]
        self.assertEqual(row['status'],'request_recorded');self.assertIsNone(row['device_result'])
        first.update(status='failed',error='Retained fixture timeout')
        row=client_boundaries(bad,self.procedure,0,0)['commands'][0]
        self.assertEqual(row['status'],'client_error');self.assertIsNone(row['device_result'])

    def test_old_revision_missing_result_and_cross_attempt_result_are_refused(self):
        for mode in('old','missing','other-attempt'):
            bad=deepcopy(self.trace);first=next(r for r in bad['events']if r['kind']=='action');after=first['next_observation']
            if mode=='old':after['revision']=first['observation']['revision']
            elif mode=='missing':after['observations']=[e for e in after['observations']if e['type']!='command_result']
            else:next(e for e in after['observations']if e['type']=='command_result')['attempt_id']='world-1-epoch-0-command-1'
            with self.assertRaisesRegex(ValueError,'result boundary'):client_boundaries(bad,self.procedure,0,0)

    def test_changed_frozen_procedure_is_rejected_without_mutating_original_evidence(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports',prefix='.procedure-evidence-')as tmp:
            transfer=Path(tmp);physical=transfer/'execution/session/physical';physical.mkdir(parents=True)
            for name in('qualification.json','authorship-audit.json','plan.json','execution/qualification.json','execution/plan.json'):
                target=transfer/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(TRANSFER/name,target)
            plan=json.loads((transfer/'plan.json').read_text());plan['commands'][0]=dict(action='accept_result');(transfer/'plan.json').write_text(json.dumps(plan))
            with self.assertRaisesRegex(ValueError,'frozen procedure'):export_procedure(ROOT,physical)


if __name__=='__main__':unittest.main()
