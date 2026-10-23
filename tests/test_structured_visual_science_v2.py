from copy import deepcopy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.fixed_visual_evidence_v2 import VIEWS, RELATIONS, qualify_image, perception_messages
from labenv.structured_visual_science_v2 import StructuredVisualScienceAgent, science_messages
from labenv.native_placement_agent import placement_command_menu

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'reports/native-placement-visual-001'


class Response:
    def __init__(self, raw):
        import hashlib
        self.raw = raw
        from email.message import Message
        self.headers = Message()
        self.headers['Content-Type'] = 'image/png'
        self.headers['X-Observation-Revision'] = '1'
        self.headers['X-Physics-Step'] = '100'
        self.headers['X-Image-SHA256'] = hashlib.sha256(raw).hexdigest()
    def __enter__(self): return self
    def __exit__(self, *args): pass
    def read(self): return self.raw


class ModelFixture:
    """Unit-test transport only. Never saved as an actual scientific run."""
    def __init__(self, replies):
        self.model_id, self.revision, self.replies, self.calls = 'unit-fixture', 'unit-fixture', replies, []
    def infer(self, messages, **settings):
        self.calls.append((deepcopy(messages), deepcopy(settings)))
        return dict(text=self.replies[len(self.calls)-1], input_tokens=1, output_tokens=1)


class StructuredVisionTests(unittest.TestCase):
    def test_actual_archived_oblique_side_are_visible_and_blocked_overhead_is_rejected(self):
        for world in [0, 1]:
            for view in VIEWS:
                self.assertEqual(qualify_image((SOURCE/f'agent-world-{world}-revision-1-{view}.png').read_bytes())['status'], 'passed')
        blocked = qualify_image((SOURCE/'agent-world-1-revision-1-overhead.png').read_bytes())
        self.assertEqual(blocked['status'], 'failed')
        self.assertGreater(blocked['metrics']['near_black_fraction'], .9)

    def test_camera_labels_cannot_silently_change_or_be_chosen_from_cases(self):
        with self.assertRaisesRegex(ValueError, 'same two fixed'):
            perception_messages([dict(view='side'), dict(view='overhead')])

    def observation(self):
        return dict(id=0, revision=1, status='awaiting_action', commands=[], observations=[
            dict(type='episode', epoch=0, command_budget=12),
            dict(type='deposit', station='measurement', error_m=.001, support_force_N=.05),
            dict(type='external_support_sensor', force_N=.05, revision=0),
            dict(type='instrument_state', mass_current=False, assay_current=False, support_revision=0)])

    def test_actual_stage_interfaces_keep_perception_blind_and_do_not_repair_science_choice(self):
        observation = self.observation()
        menu = placement_command_menu(0, 1)
        # Deliberately select premature acceptance to verify there is no rescue.
        accept = menu.index(dict(action='accept_result'))
        vision = ModelFixture(['Visible overlap is uncertain.', '{"choice": 3}'])
        science = ModelFixture(['I will accept now.', json.dumps(dict(choice=accept))])
        def camera(url, **kwargs):
            view = url.split('/camera/')[1].split('?')[0]
            return Response((SOURCE/f'agent-world-0-revision-1-{view}.png').read_bytes())
        with tempfile.TemporaryDirectory() as tmp, patch('labenv.structured_visual_science_v2.urlopen', camera):
            agent = StructuredVisualScienceAgent(vision, science, 0, Path(tmp)/'actor', camera_endpoint='http://127.0.0.1:1')
            self.assertEqual(agent.act(observation), dict(action='accept_result'))
            report = json.loads((Path(tmp)/'actor/agent.json').read_text())
        self.assertEqual(len(vision.calls), 2)
        self.assertEqual(len(science.calls), 2)
        text = ' '.join(part.get('text', '') for msg in vision.calls[0][0] for part in msg['content'])
        self.assertNotIn('force_N', text)
        self.assertNotIn('accept_result', text)
        self.assertNotIn('support_revision', text)
        payload = json.loads(science.calls[0][0][1]['content'])
        self.assertEqual(payload['visual_evidence']['relation_id'], 3)
        self.assertIsNone(payload['visual_evidence']['measured_contact_force'])
        self.assertFalse(any(r['type'] == 'deposit' for r in payload['observation']['observations']))
        self.assertIn(dict(type='external_support_sensor', force_N=.05, revision=0), payload['observation']['observations'])
        self.assertEqual(report['decisions'][0]['menu'], menu)
        self.assertFalse(report['scientific_success_qualified'])
        self.assertFalse(report['visual_benefit_established'])

    def test_unusable_camera_does_not_trigger_a_substitute_view_or_command(self):
        blocked = (SOURCE/'agent-world-1-revision-1-overhead.png').read_bytes()
        vision, science = ModelFixture([]), ModelFixture([])
        with tempfile.TemporaryDirectory() as tmp, patch('labenv.structured_visual_science_v2.urlopen', lambda *a, **kw: Response(blocked)):
            agent = StructuredVisualScienceAgent(vision, science, 0, Path(tmp)/'actor', camera_endpoint='http://127.0.0.1:1')
            with self.assertRaisesRegex(ValueError, 'visibility QA failed'):
                agent.act(self.observation())
            self.assertEqual(agent.decisions[0]['status'], 'failed')
            self.assertNotIn('command', agent.decisions[0])
        self.assertEqual(vision.calls, [])
        self.assertEqual(science.calls, [])


if __name__ == '__main__':
    unittest.main()
