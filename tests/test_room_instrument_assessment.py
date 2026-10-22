"""Recorded-inspection readiness must not borrow a live/scientific pass or changed evidence."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.room_instrument_assessment import SOURCES,assessment_bound


class InstrumentAssessmentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.folder=self.root/'reports/check';self.folder.mkdir(parents=True)
        manifest=self.root/'reports/bundle/manifest.json';manifest.parent.mkdir()
        manifest.write_text(json.dumps(dict(num_worlds=4)))
        inputs=self.root/'reports/native/captured-state.json';inputs.parent.mkdir();inputs.write_text('{"step":80}')
        self.state=inputs
        self.report=dict(status='passed',workflow_qualification_inferred=False,error=None,
            checks=[dict(name='synthetic_correspondence_fixture',passed=True)],bundle='bundle',
            instrument_worlds_inspected=4,input_sha256={},source_sha256={})
        for name in SOURCES:
            path=self.root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('source fixture '+name)
            (self.folder/path.name).write_bytes(path.read_bytes())
            self.report['source_sha256'][name]=hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (manifest,inputs):
            self.report['input_sha256'][str(path.relative_to(self.root))]=hashlib.sha256(path.read_bytes()).hexdigest()

    def valid(self,report=None):return assessment_bound(self.root,self.folder,self.report if report is None else report)

    def test_exact_bound_fixture_and_mutated_original_capture(self):
        self.assertTrue(self.valid());self.state.write_text('{"step":81}');self.assertFalse(self.valid())

    def test_changed_current_or_captured_qualifier_source_is_rejected(self):
        path=self.root/SOURCES[0];original=path.read_bytes();path.write_text('changed source')
        self.assertFalse(self.valid());path.write_bytes(original)
        (self.folder/path.name).write_text('changed captured source');self.assertFalse(self.valid())

    def test_empty_missing_cross_scope_and_partial_world_reports_cannot_close_gate(self):
        for changes in ({'checks':[]},{'checks':[dict(passed=False)]},{'workflow_qualification_inferred':True},
                        {'instrument_worlds_inspected':0},{'instrument_worlds_inspected':3},
                        {'instrument_worlds_inspected':True},{'source_sha256':{}},{'input_sha256':{}},
                        {'bundle':'../outside'},{'error':'capture unavailable'}):
            with self.subTest(changes=changes):
                data=deepcopy(self.report);data.update(changes);self.assertFalse(self.valid(data))

    def test_escaping_or_missing_input_cannot_be_replaced_by_saved_pass(self):
        for name in ('../outside.json','reports/native/missing.json'):
            with self.subTest(name=name):
                data=deepcopy(self.report);data['input_sha256'][name]='0'*64;self.assertFalse(self.valid(data))


if __name__=='__main__':unittest.main()
