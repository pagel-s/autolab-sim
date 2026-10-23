"""Changed biology evidence and scope promotion cannot close readiness gates."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.biology_matched_assessment import SOURCES,assessment_bound


class BiologyMatchedAssessmentTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);self.root=Path(temp.name)
        self.folder=self.root/'reports/assessment';self.study=self.root/'reports/study'
        self.folder.mkdir(parents=True);self.study.mkdir()
        self.report=dict(status='passed',empirical_generalization_qualified=False,physical_execution_qualified=False,
                         checks=[dict(name='binding-fixture-'+str(i),passed=True)for i in range(12)],
                         original_study='reports/study',original_input_sha256={},source_sha256={})
        for name in SOURCES:
            path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('source fixture '+name)
            (self.folder/path.name).write_bytes(path.read_bytes());self.report['source_sha256'][name]=self.sha(path)
        config=dict(cohorts=[dict(lysate='AB')]);path=self.root/'configs/biology.matched-panels.json';path.parent.mkdir();path.write_text(json.dumps(config))
        (self.study/'config.json').write_bytes(path.read_bytes())
        producer=self.root/'labenv/biology_source_panel.py';producer.write_text('pinned producer fixture')
        (self.study/producer.name).write_bytes(producer.read_bytes())
        (self.study/'study.json').write_text(json.dumps(dict(source_sha256={'labenv/biology_source_panel.py':self.sha(producer)})))
        for name in ['recorded-reader-acquisitions.json','recorded-reader-units.json',
                     *['AB/'+n for n in ('matrix.json','simulated-readouts.jsonl.gz','parameters.json','rereads.json','predictive-panel.json')]]:
            path=self.study/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('evidence fixture '+name)
        self.report['original_input_sha256']={str(p.relative_to(self.study)):self.sha(p)for p in self.study.rglob('*')if p.is_file()}
        self.baseline=dict(status='characterization_verified_empirically_unqualified',error=None,execution_integrity_passed=True,
                           empirical_generalization_qualified=False,physical_execution_qualified=False,checks=[dict(passed=True)],
                           audit_source_sha256=self.report['source_sha256']['labenv/biology_matched_audit.py'],
                           input_sha256=deepcopy(self.report['original_input_sha256']))
        self.save_baseline()

    def sha(self,path):return hashlib.sha256(path.read_bytes()).hexdigest()

    def save_baseline(self):
        path=self.folder/'baseline-audit.json';path.write_text(json.dumps(self.baseline))
        self.report['baseline_audit_sha256']=self.sha(path)

    def valid(self,report=None):return assessment_bound(self.root,self.folder,self.report if report is None else report)

    def test_changed_raw_observation_or_baseline_cannot_inherit_pass(self):
        self.assertTrue(self.valid());path=self.study/'AB/simulated-readouts.jsonl.gz';raw=path.read_bytes();path.write_bytes(raw+b'changed')
        self.assertFalse(self.valid());path.write_bytes(raw);self.assertTrue(self.valid())
        (self.folder/'baseline-audit.json').write_text('{}');self.assertFalse(self.valid())

    def test_scope_promotion_and_partial_reports_are_rejected(self):
        for update in ({'empirical_generalization_qualified':True},{'physical_execution_qualified':True},
                       {'checks':[]},{'source_sha256':{}},{'original_input_sha256':{}},{'original_study':'../outside'}):
            with self.subTest(update=update):
                report=deepcopy(self.report);report.update(update);self.assertFalse(self.valid(report))
        self.baseline['physical_execution_qualified']=True;self.save_baseline();self.assertFalse(self.valid())

    def test_missing_matrix_bindings_or_changed_current_source_are_rejected(self):
        del self.baseline['input_sha256']['AB/matrix.json'];self.save_baseline();self.assertFalse(self.valid())
        self.baseline['input_sha256']['AB/matrix.json']=self.report['original_input_sha256']['AB/matrix.json'];self.save_baseline()
        self.assertTrue(self.valid());(self.root/SOURCES[0]).write_text('changed auditor');self.assertFalse(self.valid())

    def test_missing_captured_source_or_escaping_input_is_rejected(self):
        path=self.folder/Path(SOURCES[0]).name;raw=path.read_bytes();path.unlink();self.assertFalse(self.valid());path.write_bytes(raw)
        report=deepcopy(self.report);report['original_input_sha256']['../outside']='0'*64;self.assertFalse(self.valid(report))


if __name__=='__main__':unittest.main()
