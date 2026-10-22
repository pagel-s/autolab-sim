"""Reject substituted actions or stale encodings against real client observations."""
from copy import deepcopy
import json
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest
from labenv.native_gym import RECOVERY_ACTIONS,encode_observation
from labenv.native_placement_gym_audit import controller_checks,write_audit


class GymPlacementAudit(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]
        self.client=json.loads((root/'reports/native-placement-fixture-001/session/client-world-2.json').read_text())
        events=self.client['events'];actions=[r for r in events if r['kind']=='action']
        observations=[events[0]['observation'],*[r['next_observation'] for r in actions]]
        self.controller=dict(world=2,gym_action_schema='native-science-actions-2-regrasp',gym_observation_spaces_checked=True,
            gym_actions=[RECOVERY_ACTIONS.index(r['command']) for r in actions],gym_encoded_observations=[
                {k:v.tolist() if hasattr(v,'tolist') else v for k,v in encode_observation(obs).items()} for obs in observations])
    def test_reference_mapping_accepts_exact_real_client_observations(self):
        self.assertTrue(all(c['passed'] for c in controller_checks(self.controller,self.client)))
        changed=deepcopy(self.controller);changed['gym_actions'][0]=0
        self.assertFalse(controller_checks(changed,self.client)[0]['passed'])
    def test_fabricated_mass_after_regrasp_is_rejected(self):
        changed=deepcopy(self.controller);changed['gym_encoded_observations'][1]['measurements'][0]=.008
        self.assertFalse(controller_checks(changed,self.client)[1]['passed'])
    def test_derived_bridge_report_keeps_base_auditor_source_bindings(self):
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)/'closed-gym';shutil.copytree(root/'reports/native-placement-gym-fixture-001',folder)
            report=write_audit(folder)
            self.assertTrue(report['execution_integrity_passed'])
            for name in ('native_session_audit.py','native_placement_audit.py','native_scientific_plan.py'):
                key='session-auditor/'+name
                self.assertEqual(report['input_sha256'][key],hashlib.sha256((folder/key).read_bytes()).hexdigest())
