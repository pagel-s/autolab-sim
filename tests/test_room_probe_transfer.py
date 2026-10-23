"""Actual completed inference and changed-evidence rejection before physics."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from labenv.room_probe_transfer import assert_bound_inputs,load_probed_plan
from scripts.audit_room_decision_workspace import audit_run

ROOT=Path(__file__).resolve().parents[1]


class RoomProbeTransferTests(unittest.TestCase):
    def test_actual_completed_probe_preserves_flawed_model_plan_without_repair(self):
        folder=ROOT/'reports/room-decision-workspace-002'
        context=load_probed_plan(folder,ROOT)
        plan=json.loads((folder/'author.json').read_text())['plan']
        self.assertEqual(context['plan'],plan)
        self.assertEqual([c['action']for c in context['plan']['commands']],
                         ['weigh','inspect_support','withdraw_support','spatial_compression','accept_result'])
        self.assertIsNone(context['revision_from'])
        self.assertGreater(len(context['input_sha256']),20)
        assert_bound_inputs(ROOT,context['input_sha256'])

    def test_interrupted_actual_revision_is_not_replaced_with_an_old_plan(self):
        with self.assertRaisesRegex(ValueError,'Completed actual model authorship'):
            load_probed_plan(ROOT/'reports/room-decision-workspace-003',ROOT)

    def test_changed_missing_and_escaping_bound_inputs_are_rejected(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports',prefix='.probe-transfer-')as tmp:
            path=Path(tmp)/'original.json';path.write_text('{"measurement":1}')
            name=str(path.relative_to(ROOT));inputs={name:hashlib.sha256(path.read_bytes()).hexdigest()}
            assert_bound_inputs(ROOT,inputs)
            path.write_text('{"measurement":2}')
            with self.assertRaisesRegex(ValueError,'changed'):assert_bound_inputs(ROOT,inputs)
            path.unlink()
            with self.assertRaisesRegex(ValueError,'Missing'):assert_bound_inputs(ROOT,inputs)
            with self.assertRaisesRegex(ValueError,'escaping'):assert_bound_inputs(ROOT,{'../outside':'0'*64})
            with self.assertRaisesRegex(ValueError,'Bound original'):assert_bound_inputs(ROOT,{})

    def test_reserved_cases_guard_wrong_execution_before_creating_a_physics_output(self):
        # Synthetic reservation metadata is added to copied real inference only
        # to exercise file/CLI guards. This is not a preregistered model trial.
        with tempfile.TemporaryDirectory(dir=ROOT/'reports',prefix='.reserved-case-test-')as tmp:
            folder=Path(tmp)/'probe';shutil.copytree(ROOT/'reports/room-decision-workspace-002',folder)
            source=ROOT/'configs/experiments/room-probe-v5-evaluation.json';raw=source.read_bytes();digest=hashlib.sha256(raw).hexdigest();snapshot='frozen-reserved-evaluation-cases.json'
            (folder/snapshot).write_bytes(raw);probe=json.loads((folder/'probe.json').read_text())
            probe['reserved_evaluation']=dict(source=str(source.relative_to(ROOT)),snapshot=snapshot,passed_to_model=False)
            probe['input_sha256'][str(source.relative_to(ROOT))]=digest
            probe.setdefault('frozen_probe_inputs_sha256',{})[snapshot]=digest
            (folder/'probe.json').write_text(json.dumps(probe))
            context=load_probed_plan(folder,ROOT)
            self.assertEqual(context['reserved_evaluation'],json.loads(raw))
            output=Path(tmp)/'must-not-start'
            result=subprocess.run([sys.executable,str(ROOT/'scripts/execute_room_probe.py'),'--probe',str(folder),
                '--bundle',str(ROOT/'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/worlds.json'),
                '--output',str(output)],cwd=ROOT,capture_output=True,text=True)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('Execution cases differ from the cases reserved',result.stderr)
            self.assertFalse(output.exists())
            (folder/snapshot).write_text(raw.decode().replace('0.000075','0.00009'))
            with self.assertRaisesRegex(ValueError,'Independent actual-wire'):load_probed_plan(folder,ROOT)

    def test_revealed_evaluation_metadata_without_preinference_reservation_is_not_qualified(self):
        # A metadata mutation of retained actual inference exercises the audit
        # boundary only. It is not a new or authentic model revision.
        with tempfile.TemporaryDirectory(dir=ROOT/'reports',prefix='.unreserved-revision-')as tmp:
            folder=Path(tmp)/'probe';shutil.copytree(ROOT/'reports/room-decision-workspace-007',folder)
            path=folder/'probe.json';probe=json.loads(path.read_text())
            probe['revision_context']['evidence_role']='revealed_evaluation';probe.pop('reserved_evaluation',None)
            path.write_text(json.dumps(probe));result=audit_run(folder)
            self.assertEqual(result['status'],'failed')
            check=next(c for c in result['checks']if c['name']=='revealed_evaluation_requires_preinference_reservation')
            self.assertFalse(check['passed'])


if __name__=='__main__':unittest.main()
