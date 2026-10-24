"""Independently bind native cameras, Cosmos evidence, CPU decisions and physics.

Useful recovery, execution integrity and causal visual benefit are separate.
The camera QA is limited to a declared-color procedural fixture.
"""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
from .fixed_visual_evidence_v2 import VIEWS, RELATIONS, qualify_image, perception_messages, relation_messages
from .structured_visual_science_v2 import science_messages
from .native_placement_agent import placement_command_menu
from .native_control_audit import contains_private_fields
from .native_session_audit import audit_run
from .quantized_cpu_inference import audit_wire


def audit(folder):
    folder = Path(folder).resolve()
    base = audit_run(folder)
    checks = base['checks']
    files = {}
    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
    def read(name, lines=False):
        path = (folder/name).resolve()
        if not path.is_relative_to(folder):
            raise ValueError('Paired actor evidence escaped owner')
        raw = path.read_bytes()
        files[name] = hashlib.sha256(raw).hexdigest()
        return [json.loads(line) for line in raw.splitlines() if line.strip()] if lines else json.loads(raw)
    expected_vision = []
    error = None
    useful = []
    try:
        root = read('qualification.json')
        physical = read('session/physical/qualification.json')
        runtime = read('model/service/runtime.json')
        owner = read('model/owner.json')
        checkpoint = read('frozen/reports/cosmos-native-checkpoint.json')
        check('actual_local_Cosmos_owns_runtime_and_stopped', root['vision_model'] == runtime['model'] == owner['model'] == 'nvidia/Cosmos3-Edge'
              and root['vision_revision'] == runtime['revision'] == owner['revision'] == checkpoint['revision']
              and owner['path'].endswith('/snapshots/'+checkpoint['revision'])
              and runtime['status'] == 'stopped' and runtime['allocated_bytes'] > 0
              and root['owned_model_shutdown'] == owner['shutdown'] and owner['shutdown']['stopped'] is True)
        for episode in physical['completed_episodes']:
            world = episode['id']
            rel = f'actors/world-{world}'
            agent = read(rel+'/agent.json')
            client = read(f'session/client-world-{world}.json')
            actions = [a for a in client['events'] if a.get('kind') == 'action']
            decisions = agent['decisions']
            selected = [d for d in decisions if d['status'] == 'selected']
            check(f'world-{world}-all_actual_scientific_actions_delivered_unchanged', len(selected) == len(actions) > 0
                  and all(d['command'] == a['command'] and d['observation'] == a['observation'] for d, a in zip(selected, actions)))
            camera_records = {(r['revision'], r['view']): r for r in episode['diagnostic_camera_records']}
            science_calls = []
            history = []
            for index, decision in enumerate(decisions):
                prefix = f'world-{world}-decision-{index}-'
                observation = decision['observation']
                images = []
                image_hashes = []
                check(prefix+'same_fixed_camera_policy', [i['view'] for i in decision['images']] == list(VIEWS)
                      and len({i['step'] for i in decision['images']}) == 1)
                for image in decision['images']:
                    source = camera_records[(observation['revision'], image['view'])]
                    path = folder/rel/image['image']
                    raw = path.read_bytes()
                    files[str(path.relative_to(folder))] = hashlib.sha256(raw).hexdigest()
                    camera_path = folder/'session/physical'/source['path']
                    check(prefix+image['view']+'-actual_own_world_bytes_and_visibility', image['world'] == world
                          and image['revision'] == observation['revision'] and image['step'] == source['step']
                          and image['image_sha256'] == source['image_sha256'] == hashlib.sha256(raw).hexdigest()
                          and camera_path.read_bytes() == raw and qualify_image(raw) == image['visibility_qa']
                          and image['visibility_qa']['status'] == 'passed')
                    images.append(dict(view=image['view'], content=dict(type='image_url', image_url=dict(url='data:image/png;base64,'+base64.b64encode(raw).decode()))))
                    image_hashes.append(image['image_sha256'])
                calls = decision['vision_calls']
                prompt = perception_messages(images)
                check(prefix+'image_only_perception_without_sensors_or_task_recipe', len(calls) == 2
                      and calls[0]['messages'] == prompt and calls[0]['settings'] == dict(max_tokens=512)
                      and calls[1]['messages'] == relation_messages(prompt, calls[0]['inference']['text'])
                      and calls[1]['settings'] == dict(max_tokens=512, allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(RELATIONS))]))
                choice = json.loads(calls[1]['inference']['text'])['choice']
                visual = dict(description=calls[0]['inference']['text'], relation_id=choice, relation=RELATIONS[choice],
                              world=world, observation_revision=observation['revision'], physics_step=decision['images'][0]['step'],
                              measured_contact_force=None, source='actual_local_Cosmos_camera_inference')
                check(prefix+'visual_description_never_promoted_to_force_truth', decision['visual_evidence'] == visual)
                for call in calls:
                    r = call['inference']
                    check(prefix+'actual_completed_vision_call_'+str(len(expected_vision)), call['status'] == 'completed')
                    expected_vision.append((tuple(image_hashes), r['text'], r['input_tokens'], r['output_tokens']))
                menu = placement_command_menu(world, observation['revision'])
                prompt = science_messages(observation, menu, history, visual)
                calls = decision['science_calls']
                check(prefix+'full_original_action_menu_and_public_context', decision['menu'] == menu and len(menu) == 9
                      and not contains_private_fields(json.loads(prompt[1]['content']))
                      and len(calls) == 2 and calls[0]['messages'] == prompt+[dict(role='user', content='State briefly what the current evidence means for trusting the experimental conclusion and the next operation you propose.')]
                      and calls[0]['settings'] == dict(max_tokens=256)
                      and calls[1]['messages'] == prompt+[dict(role='assistant', content=calls[0]['inference']['text']), dict(role='user', content='Select one operation from the complete numbered menu. Return only {"choice": <integer>}. No correction or automatic recovery will be added.')]
                      and calls[1]['settings'] == dict(max_tokens=64, allowed_outputs=[json.dumps(dict(choice=i)) for i in range(9)]))
                selected_id = json.loads(calls[1]['inference']['text'])['choice']
                check(prefix+'actual_scientific_choice_never_replaced', decision['command'] == menu[selected_id])
                science_calls.extend([dict(status=c['status'], messages=c['messages'], settings=c['settings'], inference=c['inference']) for c in calls])
                history.append(dict(command=decision['command'], explanation=decision['explanation']))
            wire = audit_wire(folder/f'inference/world-{world}', science_calls, model=agent['science_model'], revision=agent['science_revision'])
            check(f'world-{world}-actual_native_CPU_token_wire', wire['execution_integrity_passed'])
            useful.append(episode['terminal_evaluation']['scientifically_valid'] is True
                          and any(e.get('outcome') in ('loading_recovery_completed', 'support_withdrawal_completed') for e in episode['events']))
        served = read('model/service/calls.jsonl', lines=True)
        actual = [(tuple(c['image_sha256']), c['text'], c['usage']['prompt_tokens'], c['usage']['completion_tokens']) for c in served]
        check('all_and_only_actual_Cosmos_images_replies_and_usage', bool(expected_vision) and Counter(actual) == Counter(expected_vision)
              and runtime['calls'] == len(served))
        for name, sha in root['frozen_source_sha256'].items():
            path = folder/'frozen'/name
            check('frozen_source_'+name, hashlib.sha256(path.read_bytes()).hexdigest() == sha)
        for name, sha in root['input_sha256'].items():
            path = folder/'frozen'/name
            check('frozen_input_'+name, hashlib.sha256(path.read_bytes()).hexdigest() == sha)
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        error = repr(exc)
        check('complete_readable_paired_actor_evidence', False)
    integrity = bool(checks) and all(c['passed'] for c in checks)
    base.update(status='failed' if not integrity else 'qualified_with_truncations' if base['scientific_unscored_episodes'] else 'invalid_science' if base['scientific_invalid_episodes'] else 'passed',
                execution_integrity_passed=integrity, useful_model_selected_recovery=integrity and any(useful),
                visual_benefit_established=False, empirical_generality_qualified=False,
                fixed_view_policy=list(VIEWS), error=error, scope=__doc__)
    base['input_sha256'].update(files)
    return base
