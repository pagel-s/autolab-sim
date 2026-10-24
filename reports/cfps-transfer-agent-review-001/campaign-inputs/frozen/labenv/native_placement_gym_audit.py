"""Bind expanded Gym action/observation traces to actual native client evidence.

This audits the scientific-skill bridge, not a learned robot policy or the full
Arena manager/runner. Native physical/scientific acceptance remains independent.
"""
import hashlib
import json
from pathlib import Path
from .native_gym import RECOVERY_ACTIONS,encode_observation
from .native_session_audit import write_audit as write_session_audit


def controller_checks(controller,client):
    prefix=f'world_{client["world"]}_gym_'
    actions=[row for row in client['events'] if row['kind']=='action']
    reset=next(row for row in client['events'] if row['kind']=='reset')
    public=[reset['observation'],*[row['next_observation'] for row in actions]]
    def encode(obs):return {key:value.tolist() if hasattr(value,'tolist') else value for key,value in encode_observation(obs).items()}
    codes=controller.get('gym_actions',[])
    return [dict(name=prefix+'stationary_unmasked_actions_delivered',passed=
        controller.get('world')==client['world'] and controller.get('gym_action_schema')=='native-science-actions-2-regrasp'
        and len(codes)==len(actions) and all(type(code)is int and 0<=code<len(RECOVERY_ACTIONS) for code in codes)
        and [RECOVERY_ACTIONS[code] for code in codes]==[row['command'] for row in actions]),
        dict(name=prefix+'all_encoded_public_observations_match',passed=
            controller.get('gym_observation_spaces_checked') is True and controller.get('gym_encoded_observations')==[encode(row) for row in public])]


def write_audit(folder):
    folder=Path(folder).resolve();result=write_session_audit(folder)
    root=json.loads((folder/'qualification.json').read_text());checks=result['checks']
    checks.append(dict(name='explicit_expanded_gym_interface',passed=root.get('interface')=='gym' and root.get('profile')=='placement'))
    paths=[]
    for controller in root['controllers']:
        path=folder/f'session/client-world-{controller["world"]}.json';paths.append(path)
        checks.extend(controller_checks(controller,json.loads(path.read_text())))
    integrity=all(row['passed'] for row in checks)
    result.update(execution_integrity_passed=integrity,status=result['status'] if integrity else 'failed',scope=__doc__)
    source=Path(__file__);gym=source.with_name('native_gym.py');directory=folder/'gym-auditor';directory.mkdir(exist_ok=True)
    result['bridge_audit_sources_sha256']={}
    for path in (source,gym):
        copy=directory/path.name;copy.write_bytes(path.read_bytes());result['bridge_audit_sources_sha256'][path.name]=hashlib.sha256(copy.read_bytes()).hexdigest();paths.append(copy)
    result['input_sha256'].update({str(path.relative_to(folder)):hashlib.sha256(path.read_bytes()).hexdigest() for path in paths})
    (folder/'gym-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result
