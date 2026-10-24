"""V2 domain/lineage contracts; no SDK, model, HTTP or process launch."""
import copy
import hashlib
from pathlib import Path
import tempfile
import unittest

from labenv import contact_short_cycle_audit_v1 as physics
from labenv import contact_short_cycle_audit_v2 as v2


def gate_fixture():
    sources={v2.BOOTSTRAP:v2.BOOTSTRAP_SHA256,'labenv/ordinary.py':'a'*64,
             'scripts/independent.py':'b'*64}
    gate=dict(status='passed',sources_unchanged_during_run=True,failures=0,errors=0,skipped=0,
        source_sha256={k:v for k,v in sources.items() if k!=v2.BOOTSTRAP})
    return gate,sources


def bootstrap_fixture():
    root=Path('/declared-root');campaign=root/'reports/new-v2-capture'
    expected={v2.PRIOR_REVIEW:v2.PRIOR_REVIEW_SHA256,v2.PRIOR_CASE:v2.PRIOR_CASE_SHA256,
        v2.BOOTSTRAP:v2.BOOTSTRAP_SHA256,v2.PRIOR_COPY:v2.BOOTSTRAP_SHA256}
    receipt=dict(schema_version='native-contact-short-cycle-bootstrap-binding-1',
        path=v2.BOOTSTRAP,bootstrap_path=v2.BOOTSTRAP,sha256=v2.BOOTSTRAP_SHA256,bootstrap_sha256=v2.BOOTSTRAP_SHA256,
        prior_review_path=v2.PRIOR_REVIEW,prior_review_sha256=v2.PRIOR_REVIEW_SHA256,
        prior_case_path=v2.PRIOR_CASE,prior_case_sha256=v2.PRIOR_CASE_SHA256,
        prior_source_copy_path=v2.PRIOR_COPY,prior_source_check=v2.PRIOR_CHECK,bound_sha256=expected,
        domain='independently_observed_actual_native_CPU_135',software_gate_exercised_native_bootstrap=False)
    review=dict(schema_version='native-contact-conditioning-cpu-independent-retained-review-1',
        status='passed_retained_diagnostic_evidence',check_count=378,
        checks=[dict(name=v2.PRIOR_CHECK,passed=True)]+[dict(name='other-'+str(i),passed=True) for i in range(377)],
        input_sha256={v2.PRIOR_CASE:v2.PRIOR_CASE_SHA256},sdk_solver_steps_performed_by_review=0)
    case=dict(source_sha256={v2.BOOTSTRAP:v2.BOOTSTRAP_SHA256},runtime=dict(bootstrap_path=str(root/v2.BOOTSTRAP)))
    admission=dict(input_sha256=dict(expected),native_bootstrap_source_binding=receipt)
    class DeclaredRecords:
        def __init__(self):self.root=root;self.records={v2.PRIOR_REVIEW:review,v2.PRIOR_CASE:case};self.pins=[]
        def json(self,path,digest):
            self.pins.append((str(path),digest));return self.records[str(path)]
        def pin(self,path,digest):self.pins.append((str(path),digest))
    return DeclaredRecords(),admission,campaign


class ShortCycleV2DomainTests(unittest.TestCase):
    def test_immutable_pure_physics_is_composed_without_replacement(self):
        self.assertIs(v2.analyze_steps,physics.analyze_steps)
        self.assertIs(v2.audit_iterations,physics.audit_iterations)
        self.assertIs(v2.refinement_gates,physics.refinement_gates)
        self.assertIs(v2.validate_declaration,physics.validate_declaration)
        path=Path(__file__).resolve().parents[1]/v2.V1_PURE_PATH
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),v2.V1_PURE_SHA256)

    def test_only_exact_native_bootstrap_is_outside_global_software_domain(self):
        gate,sources=gate_fixture();self.assertTrue(v2.validate_software_domain(gate,sources))
        self.assertNotIn(v2.BOOTSTRAP,gate['source_sha256'])

    def test_other_missing_source_mismatch_or_changed_bootstrap_refuses(self):
        for mutate in (
            lambda g,s:g['source_sha256'].pop('labenv/ordinary.py'),
            lambda g,s:g['source_sha256'].__setitem__('scripts/independent.py','c'*64),
            lambda g,s:s.__setitem__(v2.BOOTSTRAP,'d'*64),
            lambda g,s:s.pop(v2.BOOTSTRAP),
            lambda g,s:g['source_sha256'].__setitem__(v2.BOOTSTRAP,v2.BOOTSTRAP_SHA256),
        ):
            gate,sources=gate_fixture();mutate(gate,sources)
            with self.assertRaises(ValueError):v2.validate_software_domain(gate,sources)

    def test_clean_global_suite_result_is_required(self):
        for key,value in [('status','failed'),('sources_unchanged_during_run',False),('failures',1),('errors',1),('skipped',1)]:
            gate,sources=gate_fixture();gate[key]=value
            with self.assertRaises(ValueError):v2.validate_software_domain(gate,sources)

    def test_all_four_prior_current_and_frozen_links_are_explicit(self):
        archive,admission,campaign=bootstrap_fixture()
        result=v2.verify_bootstrap_binding(archive,admission,campaign)
        self.assertFalse(result['software_gate_exercised_native_bootstrap'])
        self.assertEqual(result['bootstrap_sha256'],v2.BOOTSTRAP_SHA256)
        for name,digest in admission['native_bootstrap_source_binding']['bound_sha256'].items():
            self.assertIn((str(campaign/'frozen'/name),digest),archive.pins)
        self.assertIn((str(campaign/'sources'/v2.BOOTSTRAP),v2.BOOTSTRAP_SHA256),archive.pins)

    def test_missing_prior_independent_link_or_false_source_check_refuses(self):
        archive,admission,campaign=bootstrap_fixture()
        archive.records[v2.PRIOR_REVIEW]['checks'][0]['passed']=False
        with self.assertRaises(ValueError):v2.verify_bootstrap_binding(archive,admission,campaign)
        archive,admission,campaign=bootstrap_fixture()
        archive.records[v2.PRIOR_CASE]['source_sha256'][v2.BOOTSTRAP]='e'*64
        with self.assertRaises(ValueError):v2.verify_bootstrap_binding(archive,admission,campaign)
        archive,admission,campaign=bootstrap_fixture()
        del admission['input_sha256'][v2.PRIOR_COPY]
        with self.assertRaises(ValueError):v2.verify_bootstrap_binding(archive,admission,campaign)
        archive,admission,campaign=bootstrap_fixture()
        admission['native_bootstrap_source_binding']['software_gate_exercised_native_bootstrap']=True
        with self.assertRaises(ValueError):v2.verify_bootstrap_binding(archive,admission,campaign)

    def test_zero_step141_failure_cannot_be_relabelled_success_or_restarted(self):
        refusal=dict(status='preserved_pre_admission_source_guard_failure',actual_SDK_calls=0,
            native_workers_created=0,planned_conditions_started=0,output_admission_exists=False,restarted=False,
            owned_exit=dict(status='exited',returncode=1,stopped=True),input_sha256={'reports/original.json':'f'*64})
        class RefusalRecords:
            def json(self,path,digest):return refusal
            def pin(self,path,digest):pass
        admission=dict(input_sha256={v2.REFUSAL:v2.REFUSAL_SHA256,'reports/original.json':'f'*64})
        self.assertTrue(v2.verify_retained141_refusal(RefusalRecords(),admission))
        refusal['restarted']=True
        with self.assertRaises(ValueError):v2.verify_retained141_refusal(RefusalRecords(),admission)
        refusal['restarted']=False;refusal['actual_SDK_calls']=1
        with self.assertRaises(ValueError):v2.verify_retained141_refusal(RefusalRecords(),admission)

    def test_old141_owner_cannot_be_substituted_into_new143_version(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            result=v2.assess_campaign(root/'reports/capture',root/'reports/development-owned-qualification-141/launch.json',
                root/'reports/host.json',root=root)
            self.assertEqual(result['status'],'not_qualified')
            self.assertFalse(result['bounded_cpu_short_cycle_numerical_qualified'])
            self.assertFalse(result['force_acquisition_qualified'])
            self.assertIn('143',result['error'])


if __name__=='__main__':unittest.main()
