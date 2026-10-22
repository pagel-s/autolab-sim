"""Independent audit of public native controller delivery and model provenance.

No recovery sequence is required. Actual requested commands, public sensor
projections, source snapshots and returned model choices are checked separately
from physical/numerical evaluation. This does not establish visual benefit.
"""
from collections import Counter
import hashlib
import json
from pathlib import Path
from .native_experiment_audit import audit as scientific_audit
from .native_scientific_plan import public_rehearsal_evidence


def contains_private_fields(value):
    forbidden={'scientific_evaluation','scientifically_valid','relative_mass_error','true_mass_kg',
        'hidden_mass','physical_cases','support_height_delta_m','final_score','specimens','recorded_mass_kg','source_parameters','specimen_dynamics',
        'placement_cases','placement_offset_x_m'}
    if isinstance(value,dict):return bool(set(value)&forbidden) or any(contains_private_fields(v) for v in value.values())
    if isinstance(value,list):return any(contains_private_fields(v) for v in value)
    return False


def source_snapshots_intact(folder,manifest):
    return bool(manifest) and all((folder/name).resolve().is_relative_to(folder.resolve()) and (folder/name).is_file()
        and hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in manifest.items())


def audit_transcripts(physical,controllers):
    checks=[]
    for world in physical.get('worlds',[]):
        i=world['id'];trace=controllers.get(i,{}).get('calls',[])
        plans=physical.get('requested_scientific_plans',{}).get(str(i),[])
        gates=[index for index,e in enumerate(world.get('events',[])) if e.get('action')=='await_scientific_action']
        public=True
        for k,row in enumerate(trace):
            if k>=len(gates):public=False;break
            expected=public_rehearsal_evidence(dict(worlds=[dict(id=i,events=world['events'][:gates[k]+1])]))['worlds'][0]['observations']
            public=public and row.get('observation')==dict(id=i,revision=k+1,status='awaiting_action',observations=expected,commands=plans[:k])
            public=public and row.get('response',{}).get('world')==i and row.get('response',{}).get('accepted_revision')==k+1
        checks.extend([dict(name=f'world_{i}_controller_commands_delivered_exactly',passed=bool(trace) and [r.get('command') for r in trace]==plans),
            dict(name=f'world_{i}_only_own_released_sensor_context',passed=bool(trace) and public and not contains_private_fields([r.get('observation') for r in trace]))])
    return checks


def audit_run(folder):
    folder=Path(folder);root_raw=(folder/'qualification.json').read_bytes();root=json.loads(root_raw)
    physical_raw=(folder/'physical/qualification.json').read_bytes();physical=json.loads(physical_raw)
    result=scientific_audit(physical);checks=result['checks']
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    check('coordinator_terminal_and_worker_exited',root.get('status') in ('passed','failed') and root.get('native_returncode')==0)
    check('executed_native_sources_intact',source_snapshots_intact(folder/'physical',physical.get('source_sha256',{})))
    check('executed_controller_sources_intact',source_snapshots_intact(folder,root.get('source_sha256',{})))
    controllers={}
    for world in physical.get('worlds',[]):
        try:controllers[world['id']]=json.loads((folder/f'controller-world-{world["id"]}.json').read_text())
        except (OSError,ValueError):pass
    checks.extend(audit_transcripts(physical,controllers))
    if root.get('controller') in ('model','cosmos'):
        expected_inputs=[];expected_vision=[]
        for world in physical.get('worlds',[]):
            i=world['id'];agents={}
            try:agents=json.loads((folder/f'agent-world-{i}.json').read_text())
            except (OSError,ValueError):pass
            decisions=agents.get('decisions',[]);trace=controllers.get(i,{}).get('calls',[])
            check(f'world_{i}_actual_model_choices_not_replaced',bool(decisions) and len(decisions)==len(trace)
                and all(a.get('status')=='selected' and a.get('command')==c.get('command') and a.get('observation')==c.get('observation') for a,c in zip(decisions,trace)))
            for decision in decisions:
                for call in decision.get('calls',[]):
                    inference=call.get('inference',{});expected_inputs.append((inference.get('text'),inference.get('input_tokens'),inference.get('output_tokens')))
                if root.get('controller')=='cosmos':
                    images=decision.get('images',[])
                    actual={(r['revision'],r['view']):r for r in world.get('diagnostic_camera_records',[])}
                    intact=len(images)==3 and len({r.get('step') for r in images})==1
                    for image in images:
                        record=actual.get((image.get('revision'),image.get('view')),{});file=folder/image['image']
                        intact=intact and file.resolve().is_relative_to(folder.resolve()) and record.get('image_sha256')==image.get('image_sha256') and file.is_file() and hashlib.sha256(file.read_bytes()).hexdigest()==image['image_sha256']
                        native=folder/'physical'/record.get('path','missing')
                        intact=intact and native.resolve().is_relative_to((folder/'physical').resolve()) and native.is_file() and hashlib.sha256(native.read_bytes()).hexdigest()==record.get('image_sha256')
                    check(f'world_{i}_revision_{decision.get("observation",{}).get("revision")}_native_camera_bytes',intact)
                    for call in decision.get('calls',[]):
                        inference=call.get('inference',{});expected_vision.append((tuple(r['image_sha256'] for r in images),inference.get('text'),inference.get('input_tokens'),inference.get('output_tokens')))
        if root.get('external_model_endpoint'):
            check('external_provider_responses_recorded',bool(expected_inputs) and all(
                c.get('inference',{}).get('transport')=='openai_compatible_http' and c.get('inference',{}).get('model')
                for world in physical.get('worlds',[]) for r in json.loads((folder/f'agent-world-{world["id"]}.json').read_text()).get('decisions',[]) for c in r.get('calls',[])))
            result['model_deployment_scope']='External provider responses and operator-declared identity; checkpoint weights were not inspected. This is not local native-model provenance.'
        else:
            try:runtime=json.loads((folder/'model/runtime.json').read_text())
            except (OSError,ValueError):runtime={}
            shutdown=root.get('owned_model_shutdown',{})
            check('pinned_native_model_and_owned_shutdown',runtime.get('model')==root.get('model') and runtime.get('revision')==root.get('model_revision')
                and runtime.get('status')=='stopped' and shutdown.get('stopped') is True and runtime.get('allocated_bytes',0)>0
                and runtime.get('gpu_lease',{}).get('inherited') is True and physical.get('gpu_lease',{}).get('inherited') is True)
            source=folder/'model/source.py'
            check('model_service_source_snapshot_intact',source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==runtime.get('source_sha256'))
            try:served=[json.loads(line) for line in (folder/'model/calls.jsonl').read_text().splitlines() if line.strip()]
            except (OSError,ValueError):served=[]
            actual=[(c.get('text',c.get('response')),c.get('usage',{}).get('prompt_tokens'),c.get('usage',{}).get('completion_tokens')) for c in served]
            check('actual_service_responses_match_all_agent_calls',bool(expected_inputs) and Counter(expected_inputs)==Counter(actual))
            if root.get('controller')=='cosmos':
                actual_vision=[(tuple(c.get('image_sha256',[])),c.get('text'),c.get('usage',{}).get('prompt_tokens'),c.get('usage',{}).get('completion_tokens')) for c in served]
                check('actual_native_model_image_inputs_match',bool(expected_vision) and Counter(expected_vision)==Counter(actual_vision))
    integrity=all(c['passed'] for c in checks)
    result.update(status='passed' if integrity and result['scientific_invalid_worlds']==0 else 'invalid_science' if integrity else 'failed',
        operation_integrity_passed=integrity,scope=__doc__,controller=root.get('controller','reference'),
        input_sha256={'qualification.json':hashlib.sha256(root_raw).hexdigest(),'physical/qualification.json':hashlib.sha256(physical_raw).hexdigest()})
    files=[*folder.glob('controller-world-*.json'),*folder.glob('agent-world-*.json'),
        *(folder/name for name in root.get('source_sha256',{})),*(folder/'physical'/name for name in physical.get('source_sha256',{}))]
    for name in ('runtime.json','calls.jsonl','source.py'):
        if (folder/'model'/name).is_file():files.append(folder/'model'/name)
    for world in physical.get('worlds',[]):
        files.extend(folder/'physical'/r['path'] for r in world.get('diagnostic_camera_records',[]))
    files.extend(folder.glob('agent-world-*.png'))
    for file in files:
        if file.resolve().is_relative_to(folder.resolve()) and file.is_file():
            result['input_sha256'][str(file.relative_to(folder))]=hashlib.sha256(file.read_bytes()).hexdigest()
    return result
