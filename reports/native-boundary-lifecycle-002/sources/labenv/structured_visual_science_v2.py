"""Actual Cosmos spatial evidence followed by a separate local scientific actor.

The vision actor receives images and observable apparatus semantics only. The
scientific actor receives its recorded visual evidence and public instrument
history, then selects an unchanged complete action menu. No action is inserted.
"""
import base64
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
from .fixed_visual_evidence_v2 import VIEWS, RELATIONS, qualify_image, perception_messages, relation_messages
from .native_agent import public_messages
from .native_placement_agent import placement_command_menu, placement_observation


def science_messages(observation, menu, history, visual):
    messages = public_messages(placement_observation(observation), menu, history)
    apparatus = json.loads(messages[1]['content'])
    apparatus['actions']['recenter_on_balance'] = ('Physically regrasp and reseat the specimen at the loading position; invalidates prior mass and assay. Does not lower the separate fixture or acquire a reading.')
    apparatus['visual_evidence'] = deepcopy(visual)
    apparatus['visual_evidence_contract'] = 'A separate actual local Cosmos model described visible geometry. Its description may be wrong. Geometric overlap is not a force observation. Only the released instrument sensors establish measured force. All listed actions remain selectable; no recovery sequence is mandatory.'
    messages[1]['content'] = json.dumps(apparatus, sort_keys=True, separators=(',', ':'))
    return messages


class StructuredVisualScienceAgent:
    def __init__(self, vision, science, world, output, *, camera_endpoint, max_actions=12):
        self.vision = vision
        self.science = science
        self.world = world
        self.output = Path(output)
        self.output.mkdir(parents=True, exist_ok=False)
        self.camera_endpoint = camera_endpoint.rstrip('/')
        self.max_actions = max_actions
        self.decisions = []
        self.last_revision = 0

    def save(self):
        q = dict(schema_version='structured-visual-science-2', world=self.world, decisions=self.decisions,
                 science_model=self.science.model_id, science_revision=self.science.revision,
                 vision_model=self.vision.model_id, fixed_views=list(VIEWS),
                 scientific_success_qualified=False, visual_benefit_established=False)
        p = self.output/'agent.tmp'
        p.write_text(json.dumps(q, indent=2, allow_nan=False)+'\n')
        p.replace(self.output/'agent.json')

    def act(self, observation):
        if observation['id'] != self.world or observation['status'] != 'awaiting_action' or observation['revision'] <= self.last_revision:
            raise ValueError('Fresh own-world public observation required')
        if len(self.decisions) >= self.max_actions:
            raise ValueError('Original device action budget exhausted')
        row = dict(index=len(self.decisions), observation=deepcopy(observation), status='capturing',
                   images=[], vision_calls=[], science_calls=[])
        self.decisions.append(row)
        self.save()
        images = []
        try:
            for view in VIEWS:
                with urlopen(f'{self.camera_endpoint}/world/{self.world}/camera/{view}?revision={observation["revision"]}', timeout=20) as response:
                    raw = response.read()
                    revision = int(response.headers['X-Observation-Revision'])
                    step = int(response.headers['X-Physics-Step'])
                    sha = response.headers['X-Image-SHA256']
                    if response.headers.get_content_type() != 'image/png':
                        raise ValueError('Actual native PNG image required')
                if revision != observation['revision'] or hashlib.sha256(raw).hexdigest() != sha:
                    raise ValueError('Camera revision/bytes differ from public observation')
                name = f'revision-{revision}-{view}.png'
                (self.output/name).write_bytes(raw)
                qa = qualify_image(raw)
                row['images'].append(dict(world=self.world, view=view, revision=revision, step=step, image=name, image_sha256=sha, visibility_qa=qa))
                self.save()
                if qa['status'] != 'passed':
                    raise ValueError('Fixed-view visibility QA failed; no substitute image or guessed action inserted')
                images.append(dict(view=view, content=dict(type='image_url', image_url=dict(url='data:image/png;base64,'+base64.b64encode(raw).decode()))))
            if len({i['step'] for i in row['images']}) != 1:
                raise ValueError('Views do not share one frozen physical step')
            def visual_infer(messages, **settings):
                call = dict(messages=deepcopy(messages), settings=settings, status='requesting')
                row['vision_calls'].append(call)
                self.save()
                result = self.vision.infer(messages, **settings)
                call.update(status='completed', inference=result)
                self.save()
                return result
            visual_prompt = perception_messages(images)
            description = visual_infer(visual_prompt, max_tokens=512)
            relation = visual_infer(relation_messages(visual_prompt, description['text']), max_tokens=512,
                                    allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(RELATIONS))])
            selected = json.loads(relation['text'])
            if set(selected) != {'choice'} or type(selected['choice']) is not int or selected['choice'] not in range(len(RELATIONS)):
                raise ValueError('Actual vision model did not return its declared spatial category')
            row['visual_evidence'] = dict(description=description['text'], relation_id=selected['choice'], relation=RELATIONS[selected['choice']],
                                          world=self.world, observation_revision=observation['revision'], physics_step=row['images'][0]['step'],
                                          measured_contact_force=None, source='actual_local_Cosmos_camera_inference')
            menu = placement_command_menu(self.world, observation['revision'])
            history = [dict(command=r.get('command'), explanation=r.get('explanation')) for r in self.decisions[:-1]]
            prompt = science_messages(observation, menu, history, row['visual_evidence'])
            row.update(menu=menu, status='deciding')
            self.save()
            def science_infer(messages, **settings):
                call = dict(messages=deepcopy(messages), settings=settings, status='requesting')
                row['science_calls'].append(call)
                self.save()
                result = self.science.infer(messages, **settings)
                call.update(status='completed', inference=result)
                self.save()
                return result
            explanation = science_infer(prompt+[dict(role='user', content='State briefly what the current evidence means for trusting the experimental conclusion and the next operation you propose.')], max_tokens=256)
            row['explanation'] = explanation['text']
            choice = science_infer(prompt+[dict(role='assistant', content=explanation['text']),
                                           dict(role='user', content='Select one operation from the complete numbered menu. Return only {"choice": <integer>}. No correction or automatic recovery will be added.')],
                                   max_tokens=64, allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(menu))])
            selected = json.loads(choice['text'])
            if set(selected) != {'choice'} or type(selected['choice']) is not int or selected['choice'] not in range(len(menu)):
                raise ValueError('Actual scientific actor did not return an unchanged menu entry')
            row.update(command=deepcopy(menu[selected['choice']]), status='selected')
            self.last_revision = observation['revision']
            self.save()
            return deepcopy(row['command'])
        except BaseException as exc:
            row.update(status='failed', error=repr(exc))
            self.save()
            raise
