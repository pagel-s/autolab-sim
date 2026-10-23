from copy import deepcopy
import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest

import numpy as np
import torch
import warp as wp

from labenv.native_array_readback_v1 import tensor
from labenv.native_boundary_lifecycle_v3 import snapshot, PLAN, SCHEDULE, validate_unused_plan
from labenv.native_boundary_lifecycle_audit_v3 import audit
from labenv.native_reward_contract_v1 import RewardLedger, WEIGHTS, terminal_assessment
from tests import test_native_boundary_lifecycle_v2 as previous_tests


TYPES = dict(masses='warp._src.types.array', inertias='warp._src.types.array',
    active_episode_mask='torch.Tensor', reset_env_ids='torch.Tensor',
    adapter='labenv.native_array_readback_v1.tensor')


class NativeBoundaryV3Tests(unittest.TestCase):
    def test_actual_Warp_rootview_arrays_convert_without_cpu_method_or_state_changes(self):
        masses = wp.array(np.asarray([[.008], [.009]], dtype=np.float32), dtype=wp.float32, device='cpu')
        inertias = wp.array(np.asarray([np.eye(3).reshape(-1), np.eye(3).reshape(-1)], dtype=np.float32),
            dtype=wp.float32, device='cpu')
        before_m, before_i = masses.numpy().copy(), inertias.numpy().copy()
        # Reproduce the actual108 assumption on a real installed Warp array.
        with self.assertRaises(AttributeError): masses.reshape(-1).cpu()
        np.testing.assert_array_equal(tensor(masses).reshape(-1).cpu().numpy(), before_m.reshape(-1))
        np.testing.assert_array_equal(tensor(inertias).reshape(-1, 9).cpu().numpy(), before_i)
        np.testing.assert_array_equal(masses.numpy(), before_m)
        np.testing.assert_array_equal(inertias.numpy(), before_i)
        mask = torch.tensor([True, False]); ids = torch.tensor([1], dtype=torch.long)
        self.assertIs(tensor(mask), mask); self.assertIs(tensor(ids), ids)
        self.assertEqual(tensor(SimpleNamespace(torch=mask)).tolist(), [True, False])
        with self.assertRaises(TypeError): tensor([.008, .009])

    def test_full_snapshot_reads_actual_Warp_mass_inertia_and_existing_Torch_masks(self):
        mass = wp.array(np.asarray([[.008], [.009]], dtype=np.float32), dtype=wp.float32, device='cpu')
        inertia = wp.array(np.tile(np.eye(3).reshape(1, 9), (2, 1)).astype(np.float32), dtype=wp.float32, device='cpu')
        view = SimpleNamespace(get_masses=lambda: mass, get_inertias=lambda: inertia)
        ledger = SimpleNamespace(states={}, pending_reset={1})
        workflow = SimpleNamespace(sample=SimpleNamespace(root_view=view),
            robot=SimpleNamespace(data=SimpleNamespace(joint_pos=torch.zeros((2, 12)))),
            states=[dict(epoch=1, ready=True), dict(epoch=1, ready=True)],
            observe=lambda world: dict(world=world), report=dict(worlds=[dict(events=[]), dict(events=[])]),
            physical_snapshot=lambda: dict(robot=[[0., 0., .18], [16., 0., .18]]))
        base = SimpleNamespace(_sim_step_counter=0, active_episode_mask=torch.tensor([True, True]),
            completed_episode_count=0, reset_env_ids=torch.tensor([0, 1]), furnished_workflow=workflow,
            reward_manager=SimpleNamespace(get_term_cfg=lambda name: SimpleNamespace(func=SimpleNamespace(ledger=ledger))), num_envs=2)
        value = snapshot(base)
        np.testing.assert_array_equal(value['root_view_mass_kg'], mass.numpy().reshape(-1))
        np.testing.assert_array_equal(value['root_view_inertia_kg_m2'], inertia.numpy())
        self.assertEqual(value['actual_root_view_readback_types'], TYPES)
        self.assertEqual(value['active'], [True, True]); self.assertEqual(value['reset_env_ids'], [0, 1])
        self.assertEqual(value['reward_pending_reset'], [1])

    def artifact_fixture(self, root):
        out = previous_tests.NativeBoundaryV2Tests().artifact_fixture(root)
        admission = json.loads((out/'admission.json').read_bytes())
        for name in ('integrations/arena/qualify_native_boundary_lifecycle_v3.py',
            'labenv/native_boundary_lifecycle_v3.py', 'labenv/native_boundary_lifecycle_audit_v3.py',
            'labenv/native_array_readback_v1.py', 'integrations/arena/native_reward_terms_v2.py'):
            path = root/name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text('version3 CPU fixture\n')
            target = out/'sources'/name; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(path.read_bytes())
            admission['source_sha256'][name] = hashlib.sha256(path.read_bytes()).hexdigest()
        admission['schema_version'] = 'native-boundary-lifecycle-3'
        (out/'admission.json').write_text(json.dumps(admission))
        record = json.loads((out/'execution.json').read_bytes()); record['schema_version'] = 'native-boundary-lifecycle-execution-3'
        snapshots = [record['initial_boundary']] + [p for row in record['boundary_steps'] for p in (row['before'], row['after'])]
        for point in snapshots: point['actual_root_view_readback_types'] = deepcopy(TYPES)
        (out/'execution.json').write_text(json.dumps(record))
        owner = json.loads((out/'worker/owner.json').read_bytes()); owner['command'][4] = str(root/'integrations/arena/qualify_native_boundary_lifecycle_v3.py')
        (out/'worker/owner.json').write_text(json.dumps(owner))
        return out

    def test_actual_reward_method_reads_Warp_scalar_truth_and_preserves_unresolved_cost(self):
        # Execute the actual new method bodies without importing an unlaunched
        # Isaac SDK. The arrays, Torch operations, ledger and terminal oracle are
        # genuine; this software fixture makes no RewardManager/physics claim.
        path = Path(__file__).resolve().parents[1]/'integrations/arena/native_reward_terms_v2.py'
        parsed = ast.parse(path.read_text())
        cls = next(n for n in parsed.body if isinstance(n, ast.ClassDef) and n.name == 'NativeScientificReward')
        methods = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name in ('__call__', 'reset')]
        truths = []
        def observed_oracle(state, events, truth, network, world):
            truths.append((world, truth))
            return terminal_assessment(state, events, truth, network, world)
        namespace = dict(torch=torch, tensor=tensor, terminal_assessment=observed_oracle, WEIGHTS=WEIGHTS)
        exec(compile(ast.Module(body=methods, type_ignores=[]), str(path), 'exec'), namespace)
        masses = wp.array(np.asarray([[.008], [.009]], dtype=np.float32), dtype=wp.float32, device='cpu')
        with self.assertRaises(RuntimeError): float(masses.reshape(-1)[0])
        reward = SimpleNamespace(ledger=RewardLedger(2), num_envs=2)
        report = dict(worlds=[dict(events=[]), dict(events=[])])
        workflow = SimpleNamespace(states=[dict(epoch=1, done=True, unresolved=True), dict(epoch=1, done=False)],
            sample=SimpleNamespace(root_view=SimpleNamespace(get_masses=lambda: masses)), report=report, network={})
        env = SimpleNamespace(furnished_workflow=workflow, _sim_step_counter=8, step_dt=8/240,
            active_episode_mask=torch.tensor([True, True]), device='cpu')
        rates = namespace['__call__'](reward, env)
        self.assertEqual(truths[0][0], 0)
        self.assertAlmostEqual(truths[0][1], float(masses.numpy()[0, 0]), places=12)
        self.assertEqual(truths[1], (1, None))
        np.testing.assert_allclose(rates.numpy()*(8/240), [-.0001*8/240]*2, rtol=1e-6)
        self.assertEqual(report['training_reward_last'][0]['terminal_assessment']['reward_class'], 'unresolved')
        self.assertTrue(all(r['components']['terminal'] == 0 for r in report['training_reward_last']))
        namespace['reset'](reward, wp.array(np.asarray([1], dtype=np.int32), dtype=wp.int32, device='cpu'))
        self.assertEqual(reward.ledger.pending_reset, {1})

    def test_backend_claim_cannot_replace_exact_source_owner_or_reward_lifecycle(self):
        for mutation in (None, 'backend', 'owner', 'reward'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as name:
                root = Path(name); out = self.artifact_fixture(root)
                if mutation == 'backend':
                    path = out/'execution.json'; record = json.loads(path.read_bytes())
                    record['boundary_steps'][2]['after']['actual_root_view_readback_types']['masses'] = 'fake.array'
                    path.write_text(json.dumps(record))
                if mutation == 'owner':
                    path = out/'worker/owner.json'; owner = json.loads(path.read_bytes())
                    owner['command'][4] = str(root/'integrations/arena/qualify_native_boundary_lifecycle_v2.py')
                    path.write_text(json.dumps(owner))
                if mutation == 'reward':
                    path = out/'training-rewards.jsonl'; rows = [json.loads(line) for line in path.read_bytes().splitlines()]
                    rows[-1]['rows'][0]['actual_returned_reward'] = 1.
                    raw = ('\n'.join(json.dumps(row) for row in rows)+'\n').encode(); path.write_bytes(raw)
                    execution = out/'execution.json'; value = json.loads(execution.read_bytes())
                    value['training_reward_sdk_audit']['step_returns_artifact']['sha256'] = hashlib.sha256(raw).hexdigest()
                    execution.write_text(json.dumps(value))
                result = audit(out, root)
                self.assertEqual(result['native_boundary_reward_lifecycle_qualified'], mutation is None, result)
                self.assertEqual(result['actual_warp_root_view_readback_qualified'], mutation is None)
                self.assertFalse(result['native_complete_bounded_workflow_qualified'])
                self.assertFalse(result['scientific_assay_qualified'])

    def test_constructor_and_nine_actions_keep_the_original_bounded_experiment(self):
        self.assertEqual([row['kind'] for row in validate_unused_plan()],
            ['weigh', 'inspect', 'withdraw', 'weigh', 'move_sample', 'assay', 'accept'])
        self.assertEqual(PLAN['commands'][-1], dict(action='accept_result'))
        self.assertEqual(SCHEDULE, ((2,2),(9,0),(0,0),(0,9),(0,0),(9,0),(0,0),(0,9),(0,0)))


if __name__ == '__main__': unittest.main()
