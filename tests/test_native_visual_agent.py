import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from labenv.native_control import NativeScientificControl
from labenv.native_visual_agent import NativeVisualScientificAgent
from tests.test_native_agent import FakeModel


class VisualNativeAgentTests(unittest.TestCase):
    def test_separate_visual_description_receives_images_without_sensor_readings_or_policy(self):
        control=NativeScientificControl(1);port=control.serve(0)
        try:
            views={name:dict(png=name.encode(),step=120) for name in ('oblique','side','overhead')}
            control.ready(0,[dict(step=120,outcome='mass',mass_kg=.003123,revision=0)],views)
            with tempfile.TemporaryDirectory() as tmp:
                model=FakeModel('inspect_support');path=Path(tmp)/'agent.json'
                agent=NativeVisualScientificAgent(model,'pinned',0,path,camera_endpoint=f'http://127.0.0.1:{port}',describe=True)
                self.assertEqual(agent.act(control.observe(0)),dict(action='inspect_support'))
                self.assertEqual(len(model.calls),2)
                first=model.calls[0]['messages']
                self.assertEqual(sum(p['type']=='image_url' for p in first[1]['content']),3)
                self.assertNotIn('0.003123',json.dumps(first))
                self.assertNotIn('choices',json.dumps(first))
                self.assertIn('0.003123',json.dumps(model.calls[1]['messages']))
                row=json.loads(path.read_text())['decisions'][0]
                self.assertEqual(row['explanation'],'This is the model-selected public explanation.')
                self.assertEqual(len(row['calls']),2)
        finally:control.close()

    def test_actual_input_bytes_match_own_revision_and_all_three_views(self):
        control=NativeScientificControl(2);port=control.serve(0)
        try:
            views={name:dict(png=('PNG '+name).encode(),step=120) for name in ('oblique','side','overhead')}
            control.ready(1,[],views)
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'agent.json';model=FakeModel('inspect_support')
                agent=NativeVisualScientificAgent(model,'cosmos-pinned',1,path,camera_endpoint=f'http://127.0.0.1:{port}')
                self.assertEqual(agent.act(control.observe(1)),dict(action='inspect_support'))
                data=json.loads(path.read_text());row=data['decisions'][0]
                self.assertEqual(len(row['images']),3);self.assertEqual(len(row['calls']),1)
                self.assertEqual(row['calls'][0]['request_settings']['max_tokens'],1536)
                self.assertEqual({i['step'] for i in row['images']},{120})
                self.assertEqual({i['world'] for i in row['images']},{1})
                for i in row['images']:
                    raw=(Path(tmp)/i['image']).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),i['image_sha256'])
                messages=model.calls[0]['messages']
                image_count=sum(isinstance(m['content'],list) and sum(c['type']=='image_url' for c in m['content']) or 0 for m in messages)
                self.assertEqual(image_count,3)
        finally:control.close()

    def test_mismatched_camera_steps_fail_before_model_and_preserve_the_attempt(self):
        control=NativeScientificControl(1);port=control.serve(0)
        try:
            control.ready(0,[],{name:dict(png=name.encode(),step=i) for i,name in enumerate(('oblique','side','overhead'))})
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'agent.json';model=FakeModel('inspect_support')
                agent=NativeVisualScientificAgent(model,'pinned',0,path,camera_endpoint=f'http://127.0.0.1:{port}')
                with self.assertRaises(ValueError):agent.act(control.observe(0))
                self.assertEqual(model.calls,[])
                record=json.loads(path.read_text())['decisions'][0]
                self.assertEqual(record['status'],'failed');self.assertEqual(len(record['images']),3)
        finally:control.close()
