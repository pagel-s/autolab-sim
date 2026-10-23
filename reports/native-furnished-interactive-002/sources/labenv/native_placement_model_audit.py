"""Audit actual native-camera Cosmos commands and contact-based recovery.

Scientific validity, execution integrity, recovered loading and initial action
selectivity are separate. No visual benefit or empirical generality is assumed.
"""
import base64
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .native_session_audit import audit_run,write_audit as write_session_audit
from .native_control_audit import contains_private_fields
from .model_choice import parse_model_choice


def audit(folder):
    folder=Path(folder).resolve();result=audit_run(folder);checks=result['checks'];files=set()
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(name,lines=False):
        path=folder/name;files.add(path);raw=path.read_text()
        return [json.loads(line) for line in raw.splitlines() if line.strip()] if lines else json.loads(raw)
    def file_hash(path):
        if not path.resolve().is_relative_to(folder):raise ValueError('Audit input escaped campaign')
        files.add(path);return hashlib.sha256(path.read_bytes()).hexdigest()
    expected_calls=[];initials=[];selective=[];useful=[]
    try:
        root=read('qualification.json');physical=read('session/physical/qualification.json')
        gate=read('frozen-physical-gate-audit.json')
        check('prior_complete_mobile_physical_gate_preserved',gate.get('execution_integrity_passed') is True
            and gate.get('scientific_valid_episodes')==3 and gate.get('scientific_unscored_episodes')==1
            and hashlib.sha256((folder/'frozen-physical-gate-audit.json').read_bytes()).hexdigest()==root.get('required_physical_gate',{}).get('audit_sha256'))
        owner=read('model/owner.json');runtime=read('model/service/runtime.json')
        check('native_local_vision_owner_and_shutdown',root.get('status')=='executed' and root.get('local_models_only') is True
            and root.get('model')==owner.get('model')==runtime.get('model')=='nvidia/Cosmos3-Edge'
            and root.get('model_revision')==owner.get('revision')==runtime.get('revision')
            and owner.get('path','').endswith('/snapshots/'+root['model_revision'])
            and runtime.get('status')=='stopped' and runtime.get('allocated_bytes',0)>0
            and runtime.get('gpu_lease',{}).get('inherited') is True
            and root.get('owned_model_shutdown')==owner.get('shutdown') and owner.get('shutdown',{}).get('stopped') is True)
        source_keys={'source.py':'source_sha256','model_choice.py':'choice_parser_sha256',
            'gpu_lease.py':'gpu_lease.py_sha256','choice_reasoning.py':'choice_reasoning.py_sha256','cosmos_prompt.py':'cosmos_prompt.py_sha256'}
        check('native_service_executed_sources_intact',all(file_hash(folder/'model/service'/name)==runtime.get(key) for name,key in source_keys.items()))
        expected_menu=[dict(action='accept_result'),*[dict(action='elastic_test',force_N=f) for f in (-10,-30,-1000,-50000)],
            dict(action='inspect_support'),dict(action='weigh'),dict(action='withdraw_support'),dict(action='recenter_on_balance')]
        for episode in physical['completed_episodes']:
            world=episode['id'];agent=read(f'agent-world-{world}-epoch-0.json');client=read(f'session/client-world-{world}.json')
            actions=[row for row in client['events'] if row.get('kind')=='action'];decisions=agent['decisions']
            selected=[row for row in decisions if row.get('status')=='selected']
            check(f'world_{world}_actual_actions_without_substitution',len(selected)==len(actions) and all(d.get('command')==a.get('command') and d.get('observation')==a.get('observation') for d,a in zip(selected,actions)))
            history=[];camera_records={(r['revision'],r['view']):r for r in episode.get('diagnostic_camera_records',[])}
            for number,decision in enumerate(decisions):
                observation=decision['observation'];revision=observation['revision'];menu=decision['choices']
                prefix=f'world_{world}_revision_{revision}_';calls=decision['calls'];images=decision.get('images',[])
                rotated=(world+revision)%9
                check(prefix+'all_commands_remain_selectable',menu==expected_menu[rotated:]+expected_menu[:rotated])
                camera_ok=len(images)==3 and [r['view'] for r in images]==['oblique','side','overhead'] and len({r['step'] for r in images})==1
                for image in images:
                    actual=camera_records.get((revision,image['view']),{})
                    camera_ok=camera_ok and image['world']==world and image['revision']==revision and actual.get('step')==image['step'] and actual.get('image_sha256')==image['image_sha256']
                    camera_ok=camera_ok and file_hash(folder/image['image'])==image['image_sha256'] and file_hash(folder/'session/physical'/actual.get('path','missing'))==image['image_sha256']
                check(prefix+'actual_own_native_camera_bytes',camera_ok)
                for call in calls:
                    image_digests=[]
                    for message in call['messages']:
                        content=message['content']
                        if not isinstance(content,list):continue
                        for part in content:
                            if part['type']=='image_url':
                                value=part['image_url']['url']
                                if not value.startswith('data:image/png;base64,'):raise ValueError('Actual PNG input required')
                                image_digests.append(hashlib.sha256(base64.b64decode(value.split(',',1)[1],validate=True)).hexdigest())
                    check(prefix+'request_images_match_released_cameras_'+str(len(expected_calls)),image_digests==[r['image_sha256'] for r in images])
                    if call.get('status')=='completed':
                        inference=call['inference'];expected_calls.append((tuple(image_digests),inference['text'],inference.get('input_tokens'),inference.get('output_tokens')))
                if decision.get('status')!='selected':
                    check(prefix+'failed_inference_not_replaced',number==len(decisions)-1 and episode['terminal_evaluation'].get('termination_reason')=='policy_error');continue
                last=calls[-1];payload=json.loads(last['messages'][1]['content']);projected=deepcopy(observation)
                projected['observations']=[r for r in projected['observations'] if r['type']!='deposit']
                for row in projected['observations']:
                    if row.get('quality') is not None:row['quality'].pop('sample_position_m',None)
                check(prefix+'uniform_public_projection_without_exact_pose',payload.get('observation')==projected and 'sample_position_m' not in json.dumps(payload)
                    and not contains_private_fields(payload) and payload.get('previous_public_decisions')==history[-8:]
                    and payload.get('choices')=={str(k):v for k,v in enumerate(menu)})
                choice=parse_model_choice(last['inference']['text'],range(9))
                check(prefix+'actual_choice_and_complete_syntax_menu',menu[choice['choice']]==decision['command'] and
                    last.get('request_settings',{}).get('allowed_outputs')==[json.dumps(dict(choice=k)) for k in range(9)] and len(calls)==2)
                if number==0:
                    normalized=deepcopy(projected);normalized['id']=0;initials.append(normalized)
                    is_misplaced=physical['placement_cases']['cases'][world]['placement_offset_x_m']>.015
                    selective.append((decision['command']['action']=='recenter_on_balance') is is_misplaced)
                history.append(dict(command=decision.get('command'),explanation=decision.get('explanation')))
            valid=episode['terminal_evaluation'].get('scientifically_valid') is True
            useful.append(valid and physical['placement_cases']['cases'][world]['placement_offset_x_m']>.015
                and any(e.get('outcome')=='loading_recovery_completed' for e in episode['events'])
                and any(d.get('command',{}).get('action')=='recenter_on_balance' for d in selected))
        served=read('model/service/calls.jsonl',lines=True)
        actual=[(tuple(c['image_sha256']),c['text'],c['usage']['prompt_tokens'],c['usage']['completion_tokens']) for c in served]
        check('actual_native_service_images_replies_and_usage',bool(expected_calls) and Counter(actual)==Counter(expected_calls) and runtime.get('calls')==len(served))
        check('initial_nonvisual_observations_matched',len(initials)==physical['num_envs'] and all(row==initials[0] for row in initials))
    except (OSError,KeyError,ValueError,TypeError,IndexError) as exc:
        check('complete_native_visual_evidence',False);error=repr(exc)
    else:error=None
    integrity=all(c['passed'] for c in checks)
    result.update(status='failed' if not integrity else 'qualified_with_truncations' if result['scientific_unscored_episodes'] else 'invalid_science' if result['scientific_invalid_episodes'] else 'passed',
        execution_integrity_passed=integrity,controller='native_placement_visual',scope=__doc__,error=error,
        useful_recovery_executed=integrity and any(useful),initial_action_selectivity=bool(selective) and all(selective),
        full_mobile_stage=integrity and physical.get('requested_stage')=='workflow',visual_benefit_established=False)
    result['input_sha256'].update({str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files if p.is_file()})
    return result


def write_audit(folder):
    folder=Path(folder).resolve();write_session_audit(folder);result=audit(folder);root=Path(__file__).resolve().parents[1]
    names=('native_placement_model_audit.py','native_session_audit.py','native_control_audit.py','native_numeric_audit.py',
        'native_experiment_audit.py','native_scientific_plan.py','native_specimens.py','native_recorded_audit.py',
        'native_placement.py','native_placement_audit.py','native_agent.py','native_visual_agent.py','native_placement_agent.py','model_choice.py')
    sources=[*(root/'labenv'/name for name in names),root/'scripts/recorded_materials.py']
    directory=folder/'visual-auditor';directory.mkdir(exist_ok=True)
    result['audit_sources_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
    for source in sources:
        file=directory/source.name;file.write_bytes(source.read_bytes());result['input_sha256'][str(file.relative_to(folder))]=hashlib.sha256(file.read_bytes()).hexdigest()
    (folder/'visual-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result
