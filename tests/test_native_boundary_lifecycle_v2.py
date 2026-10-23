from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv.native_boundary_lifecycle_v1 import PLAN as FAILED_UNUSED_PLAN
from labenv.native_boundary_lifecycle_v2 import PLAN,SCHEDULE,close_application,validate_unused_plan
from labenv.native_boundary_lifecycle_audit_v2 import audit
from labenv.room_scientific import compile_room_plan
from tests import test_native_boundary_lifecycle_v1 as previous_tests


class NativeBoundaryV2Tests(unittest.TestCase):
    def test_actual_failed_constructor_plan_is_refused_and_complete_unused_plan_compiles(self):
        with self.assertRaisesRegex(ValueError,'terminal acceptance'):
            compile_room_plan(FAILED_UNUSED_PLAN)
        self.assertEqual([row['kind']for row in validate_unused_plan()],
            ['weigh','inspect','withdraw','weigh','move_sample','assay','accept'])
        self.assertTrue(all(code in(0,2,9)for values in SCHEDULE for code in values))
        self.assertEqual(PLAN['commands'][-1],dict(action='accept_result'))

    def test_python_successful_shutdown_does_not_mask_a_failed_worker(self):
        class App:
            def close(self):raise SystemExit(0)
        close_application(App(),dict(status='completed'))
        with self.assertRaisesRegex(RuntimeError,'original test failure'):
            close_application(App(),dict(status='failed',error='original test failure'))

    def artifact_fixture(self,root):
        out=previous_tests.NativeBoundaryLifecycleTests().artifact_fixture(root)
        admission=json.loads((out/'admission.json').read_bytes())
        for name in('integrations/arena/qualify_native_boundary_lifecycle_v2.py','labenv/native_boundary_lifecycle_v2.py','labenv/native_boundary_lifecycle_audit_v2.py'):
            path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text('version2fixture\n')
            copied=out/'sources'/name;copied.parent.mkdir(parents=True,exist_ok=True);copied.write_bytes(path.read_bytes())
            admission['source_sha256'][name]=hashlib.sha256(path.read_bytes()).hexdigest()
        admission.update(schema_version='native-boundary-lifecycle-2',unused_constructor_plan=True)
        (out/'plan.json').write_text(json.dumps(PLAN));admission['frozen_input_sha256']['plan.json']=hashlib.sha256((out/'plan.json').read_bytes()).hexdigest()
        (out/'admission.json').write_text(json.dumps(admission))
        execution=json.loads((out/'execution.json').read_bytes());execution['schema_version']='native-boundary-lifecycle-execution-2';(out/'execution.json').write_text(json.dumps(execution))
        owner=json.loads((out/'worker/owner.json').read_bytes());owner['command'][4]=str(root/'integrations/arena/qualify_native_boundary_lifecycle_v2.py');(out/'worker/owner.json').write_text(json.dumps(owner))
        return out

    def test_versioned_fixture_keeps_independent_raw_lifecycle_and_exact_unused_plan(self):
        for mutation in(None,'plan','owner','reward'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as name:
                root=Path(name);out=self.artifact_fixture(root)
                if mutation=='plan':
                    plan=deepcopy(PLAN);plan['commands'].pop();(out/'plan.json').write_text(json.dumps(plan))
                    admission=json.loads((out/'admission.json').read_bytes());admission['frozen_input_sha256']['plan.json']=hashlib.sha256((out/'plan.json').read_bytes()).hexdigest();(out/'admission.json').write_text(json.dumps(admission))
                if mutation=='owner':
                    owner=json.loads((out/'worker/owner.json').read_bytes());owner['command'][4]=str(root/'integrations/arena/qualify_native_boundary_lifecycle_v1.py');(out/'worker/owner.json').write_text(json.dumps(owner))
                if mutation=='reward':
                    path=out/'training-rewards.jsonl';rows=[json.loads(line)for line in path.read_bytes().splitlines()];rows[-1]['rows'][0]['actual_returned_reward']=1.;path.write_text('\n'.join(json.dumps(row)for row in rows)+'\n')
                result=audit(out,root)
                self.assertEqual(result['native_boundary_reward_lifecycle_qualified'],mutation is None,result)
                self.assertFalse(result['native_complete_bounded_workflow_qualified'])
                self.assertFalse(result['scientific_assay_qualified'])


if __name__=='__main__':unittest.main()
