"""Version2 admission domains; no Newton/Warp imports or SDK execution."""
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import scripts.probe_native_contact_short_cycle_cpu_v2 as entry


class ShortCycleAdmissionV2(unittest.TestCase):
    def folder(self):
        return tempfile.TemporaryDirectory(dir=entry.ROOT/'reports')

    def binding(self, folder):
        receipt,pins=entry.freeze_native_bootstrap(folder,{})
        self.assertEqual(len(pins),4)
        self.assertFalse(receipt['software_gate_exercised_native_bootstrap'])
        return receipt

    def test_actual_prior_native_source_lineage_is_reopened(self):
        with self.folder() as name:
            receipt=self.binding(Path(name))
            self.assertTrue(entry.verify_native_bootstrap(Path(name),receipt))
            self.assertEqual(receipt['prior_case_sha256'],entry.PRIOR_CASE_SHA256)
            self.assertEqual(receipt['prior_review_sha256'],entry.PRIOR_REVIEW_SHA256)

    def test_unqualified_path_extra_omission_or_software_execution_claim_refused(self):
        with self.folder() as name:
            folder=Path(name);receipt=self.binding(folder)
            cases=[]
            altered=copy.deepcopy(receipt);altered['bound_sha256'].pop(entry.BOOTSTRAP_COPY);cases.append(altered)
            altered=copy.deepcopy(receipt);altered['bound_sha256']['labenv/unrelated.py']='a'*64;cases.append(altered)
            altered=copy.deepcopy(receipt);altered['software_gate_exercised_native_bootstrap']=True;cases.append(altered)
            altered=copy.deepcopy(receipt);altered['bootstrap_sha256']='b'*64;cases.append(altered)
            for altered in cases:
                with self.assertRaises(ValueError):entry.verify_native_bootstrap(folder,altered)

    def test_changed_frozen_bootstrap_is_rejected_without_touching_original(self):
        with self.folder() as name:
            folder=Path(name);receipt=self.binding(folder)
            (folder/'frozen'/entry.BOOTSTRAP).write_bytes(b'# changed copy only\n')
            with self.assertRaises(ValueError):entry.verify_native_bootstrap(folder,receipt)
            self.assertEqual(entry.sha(entry.ROOT/entry.BOOTSTRAP),entry.BOOTSTRAP_SHA256)

    def test_software_gate_can_omit_only_the_exact_prior_qualified_bootstrap(self):
        with self.folder() as name:
            folder=Path(name);receipt=self.binding(folder);gate=folder/'fixture-gate.json'
            # This is explicitly a fabricated parser fixture, not real gate169.
            value=dict(status='passed',test_count=1,failures=0,errors=0,skipped=0,
                sources_unchanged_during_run=True,source_sha256={'labenv/example.py':'a'*64},
                supervision=dict(status='exited',returncode=0,stopped=True,owned_pid=123,owned_start_ticks=42))
            gate.write_text(json.dumps(value))
            ordinary={'labenv/example.py':'a'*64,entry.BOOTSTRAP:entry.BOOTSTRAP_SHA256}
            with patch.object(entry,'SOFTWARE_GATE',gate):
                self.assertEqual(len(entry.freeze_software_gate(folder,ordinary,receipt)),1)
                with self.assertRaises(ValueError):entry.freeze_software_gate(folder,dict(ordinary,**{'labenv/omitted.py':'c'*64}),receipt)
                wrong=dict(ordinary);wrong[entry.BOOTSTRAP]='d'*64
                with self.assertRaises(ValueError):entry.freeze_software_gate(folder,wrong,receipt)
                value['supervision']['owned_start_ticks']=0;gate.write_text(json.dumps(value))
                with self.assertRaises(ValueError):entry.freeze_software_gate(folder,ordinary,receipt)

    def test_actual141_refusal_remains_retained_and_unqualified(self):
        with self.folder() as name:
            folder=Path(name);pins=entry.freeze_failure141(folder)
            self.assertIn(str(entry.FAILED141.relative_to(entry.ROOT)),pins)
            self.assertTrue(entry.verify_copies(folder/'frozen',pins))
            value=json.loads(entry.FAILED141.read_text())
            self.assertEqual(value['actual_SDK_calls'],0)
            self.assertFalse(value['numerical_profile_qualified'])

    def test_physics_case_ast_unchanged_except_metadata_validation(self):
        def function(path,name):
            tree=ast.parse(path.read_text());return next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name==name)
        old=function(entry.ROOT/'scripts/probe_native_contact_short_cycle_cpu_v1.py','case')
        new=function(Path(entry.__file__),'case')
        new.body=[x for x in new.body if not (isinstance(x,ast.Expr) and isinstance(x.value,ast.Call)
            and isinstance(x.value.func,ast.Name) and x.value.func.id=='verify_native_bootstrap')]
        for node in ast.walk(new):
            if isinstance(node,ast.Call):node.keywords=[k for k in node.keywords if k.arg!='native_bootstrap_source_binding']
        for node in ast.walk(old):
            if isinstance(node,ast.Constant) and node.value=='native-contact-short-cycle-cpu-case-1':node.value='native-contact-short-cycle-cpu-case-2'
        self.assertEqual(ast.dump(old,include_attributes=False),ast.dump(new,include_attributes=False))


if __name__=='__main__':unittest.main()
