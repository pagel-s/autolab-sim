"""Retention-boundary tests use an assessor stub, not a physical qualification."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.contact_acquisition_baseline_v1 import freeze_protocol_baseline,verify_protocol_baseline,sha,OLD_PROBE_SOURCES


class ContactAcquisitionBaselineTests(unittest.TestCase):
    def fixture(self,root):
        probe=root/'reports/old';probe.mkdir(parents=True);owner=root/'reports/owner.json';owner.write_text('{}')
        data=probe/'actual.bin';data.write_bytes(b'hand-authored retention test only')
        assessment=dict(status='passed',raw_integrity_verified=True,outer_ownership_verified=True,
            force_history_acquisition_qualified=False,qualified_protocol_ids=[],
            raw_artifact_sha256={str(data.relative_to(root)):sha(data),str(owner.relative_to(root)):sha(owner)})
        review=root/'reports/review';review.mkdir();review_owner=root/'reports/review-owner/launch.json';review_owner.parent.mkdir()
        sources=OLD_PROBE_SOURCES|{'labenv/contact_protocol_assessment_v1.py','scripts/review_native_contact_protocols_v1.py'}
        source_hashes={}
        for name in sources:
            source=root/name;source.parent.mkdir(parents=True,exist_ok=True);source.write_bytes(name.encode())
            copy=review/'sources'/name;copy.parent.mkdir(parents=True,exist_ok=True);copy.write_bytes(source.read_bytes());source_hashes[name]=sha(source)
        payload=review/'assessment.json';payload.write_text(json.dumps(assessment))
        (review/'qualification.json').write_text(json.dumps(dict(schema_version='native-contact-protocol-independent-review-1',
            assessment=assessment,source_assessment_sha256=sha(payload),reviewer_sources_unchanged=True,
            gpu_started=False,model_inference_started=False,full_native_lab_qualified=False,reviewer_source_sha256=source_hashes)))
        cpu=str(root/'vendor/IsaacLab/.venv/bin/python')
        child=[cpu,'-X','faulthandler','-u',str(root/'scripts/review_native_contact_protocols_v1.py'),
            '--probe',str(probe),'--owner-record',str(owner),'--output',str(review)]
        command=[cpu,'-X','faulthandler','-u',str(root/'scripts/run_owned_command.py'),
            '--output',str(review_owner.parent/'command'),'--']+child
        review_owner.write_text(json.dumps(dict(jobs=[dict(pid=19,start_ticks=23,command=command)])))
        terminal=review_owner.parent/'command/owner.json';terminal.parent.mkdir()
        terminal.write_text(json.dumps(dict(command=child,coordinator_pid=19,status='exited',returncode=0,stopped=True,
            owned_pid=29,owned_start_ticks=31)))
        def observed(pid,start,argv,parent):
            fields=['S',str(parent)]+['0']*17+[str(start)]
            raw=f'{pid} (python) '+ ' '.join(fields)
            return dict(pid=pid,start_ticks=start,command=argv,cwd=str(root),observed_live=True,stat_before=raw,stat_after=raw)
        (review_owner.parent/'preterminal-live-generations.json').write_text(json.dumps(dict(
            supervisor=observed(19,23,command,17),child=observed(29,31,child,19),
            child_owner_record=dict(status='running',coordinator_pid=19,command=child,owned_pid=29,owned_start_ticks=31))))
        out=root/'reports/new';out.mkdir();return probe,owner,out,assessment,review,review_owner

    def freeze(self,root,probe,owner,out,review,review_owner):
        return freeze_protocol_baseline(root,probe,owner,out,review_folder=review,review_owner_record=review_owner)

    def test_raw_evidence_is_retained_without_inheriting_force_qualification(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);probe,owner,out,a,review,review_owner=self.fixture(root)
            with patch('labenv.contact_acquisition_baseline_v1.assess_contact_probe',return_value=a):
                receipt=self.freeze(root,probe,owner,out,review,review_owner)
            self.assertFalse(receipt['inherited_force_history_acquisition_qualified']);self.assertFalse(receipt['inherited_numerical_profile_qualified'])
            self.assertEqual(receipt['independent_review']['supervisor_pid'],19)
            self.assertEqual(receipt['independent_review']['owned_start_ticks'],31)
            self.assertEqual(verify_protocol_baseline(root,out,sha(out/'baseline-prerequisite.json')),receipt)
            copied=out/receipt['artifacts'][0]['copied_path'];copied.write_bytes(b'altered')
            with self.assertRaises(ValueError):verify_protocol_baseline(root,out,sha(out/'baseline-prerequisite.json'))

    def test_rehashed_manifest_omission_and_symlink_escape_are_refused(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);probe,owner,out,a,review,review_owner=self.fixture(root)
            with patch('labenv.contact_acquisition_baseline_v1.assess_contact_probe',return_value=a):receipt=self.freeze(root,probe,owner,out,review,review_owner)
            path=out/'baseline-prerequisite.json';original=path.read_bytes()
            receipt['artifacts'].pop();path.write_text(json.dumps(receipt))
            with self.assertRaises(ValueError):verify_protocol_baseline(root,out,sha(path))
            path.write_bytes(original);receipt=json.loads(original);item=receipt['artifacts'][0]
            copied=out/item['copied_path'];copied.unlink();copied.symlink_to(root/item['original_path'])
            with self.assertRaises(ValueError):verify_protocol_baseline(root,out,sha(path))

    def test_partial_or_wrong_force_scope_is_not_an_eligible_old_baseline(self):
        for key,value in [('raw_integrity_verified',False),('outer_ownership_verified',False),('force_history_acquisition_qualified',True),('qualified_protocol_ids',['original-linear'])]:
            with self.subTest(key=key),tempfile.TemporaryDirectory()as tmp:
                root=Path(tmp);probe,owner,out,a,review,review_owner=self.fixture(root);a[key]=value
                with patch('labenv.contact_acquisition_baseline_v1.assess_contact_probe',return_value=a),self.assertRaises(ValueError):
                    self.freeze(root,probe,owner,out,review,review_owner)

    def test_independent_review_exact_inputs_terminal_and_source_copies_are_mandatory(self):
        def mutate(kind,root,review,review_owner):
            if kind=='different_assessment':
                path=review/'assessment.json';value=json.loads(path.read_text());value['outer_ownership_verified']=False;path.write_text(json.dumps(value))
            elif kind=='different_input':
                value=json.loads(review_owner.read_text());value['jobs'][0]['command'][-3]='different-owner.json';review_owner.write_text(json.dumps(value))
            elif kind=='source_copy_escape':
                name=next(iter(OLD_PROBE_SOURCES));copy=review/'sources'/name;copy.unlink();copy.symlink_to(root/name)
            else:
                path=review_owner.parent/'command/owner.json';value=json.loads(path.read_text())
                if kind=='not_stopped':value['stopped']=False
                elif kind=='nonpositive_generation':value['owned_start_ticks']=0
                elif kind=='wrong_supervisor':value['coordinator_pid']=20
                path.write_text(json.dumps(value))
        for kind in ('different_assessment','different_input','source_copy_escape','not_stopped','nonpositive_generation','wrong_supervisor'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory()as tmp:
                root=Path(tmp);probe,owner,out,a,review,review_owner=self.fixture(root);mutate(kind,root,review,review_owner)
                with patch('labenv.contact_acquisition_baseline_v1.assess_contact_probe',return_value=a),self.assertRaises(ValueError):
                    self.freeze(root,probe,owner,out,review,review_owner)

    def test_rehashed_retention_receipt_cannot_omit_or_change_independent_review(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);probe,owner,out,a,review,review_owner=self.fixture(root)
            with patch('labenv.contact_acquisition_baseline_v1.assess_contact_probe',return_value=a):receipt=self.freeze(root,probe,owner,out,review,review_owner)
            path=out/'baseline-prerequisite.json';receipt['independent_review']['owned_pid']=999
            path.write_text(json.dumps(receipt))
            with self.assertRaises(ValueError):verify_protocol_baseline(root,out,sha(path))

    def test_coordinated_positive_generation_substitution_cannot_replace_observed_host_generation(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);probe,owner,out,a,review,review_owner=self.fixture(root)
            record=json.loads(review_owner.read_text());record['jobs'][0]['pid']=191;record['jobs'][0]['start_ticks']=231
            review_owner.write_text(json.dumps(record))
            terminal=review_owner.parent/'command/owner.json';value=json.loads(terminal.read_text())
            value.update(coordinator_pid=191,owned_pid=291,owned_start_ticks=311);terminal.write_text(json.dumps(value))
            with patch('labenv.contact_acquisition_baseline_v1.assess_contact_probe',return_value=a),self.assertRaises(ValueError):
                self.freeze(root,probe,owner,out,review,review_owner)

    def test_preterminal_host_stat_cwd_and_child_owner_snapshot_are_mandatory(self):
        for kind in ('cwd','stat_generation','stat_parent','child_owner'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory()as tmp:
                root=Path(tmp);probe,owner,out,a,review,review_owner=self.fixture(root)
                path=review_owner.parent/'preterminal-live-generations.json';value=json.loads(path.read_text())
                if kind=='cwd':value['child']['cwd']='/somewhere-else'
                elif kind=='stat_generation':value['child']['stat_after']=value['child']['stat_after'].rsplit(' ',1)[0]+' 999'
                elif kind=='stat_parent':value['child']['stat_before']=value['child']['stat_before'].replace('(python) S 19 ','(python) S 999 ')
                else:value['child_owner_record']['owned_start_ticks']=999
                path.write_text(json.dumps(value))
                with patch('labenv.contact_acquisition_baseline_v1.assess_contact_probe',return_value=a),self.assertRaises(ValueError):
                    self.freeze(root,probe,owner,out,review,review_owner)


if __name__=='__main__':unittest.main()
