"""Independent bounded source-model execution, including honest unresolved prefixes.

One world and one episode are assessed without inserting a reference plan. Actual
local-model choices, held native clocks, apply-time buffers, source retrieval,
body properties and independent token decoding are bound to retained evidence.
Published author energy is historical; rigid contact weighing is native. Neither
new deformation nor comparative agent benefit is qualified by this assessment.
"""
import hashlib
import json
import math
from pathlib import Path
import numpy as np
from labenv.native_source_episode_assessment_v1 import (
    ARCHIVE_SHA256, DOMAIN, KIND, digest, require, same, finite)
from labenv.native_source_run_assessment_v2 import assess_prefix, actor_checks
from labenv.native_source_prerequisite_v1 import verify_source_prerequisite
from labenv.scientific_skill_actor_v2 import source_contract
from labenv.native_token_assessment import assess_text
from labenv.quantized_cpu_inference import audit_wire
from labenv.native_boundary_lifecycle_audit_v1 import SDK
from integrations.arena.native_source_workflow_audit_v1 import inertia, scene_and_reset_checks

ENTRY = 'integrations/arena/qualify_native_source_scientist_v1.py'
POLICY = 'integrations/arena/native_source_scientist_policy_v1.py'
REQUIRED_SOURCES = {ENTRY, POLICY, 'integrations/arena/native_source_scientist_audit_v1.py',
    'integrations/arena/furnished_source_workflow_v1.py', 'integrations/arena/furnished_scientific_core_v1.py',
    'labenv/native_source_run_assessment_v2.py', 'labenv/native_source_prerequisite_v1.py',
    'labenv/scientific_skill_actor_v2.py', 'labenv/native_recorded_compression_v2.py',
    'labenv/native_recorded_compression_v1.py', 'labenv/native_measurement_domain_v1.py',
    'labenv/native_source_skill_protocol_v1.py', 'labenv/native_source_episode_assessment_v1.py',
    'labenv/native_array_readback_v1.py', 'labenv/balance_evidence_v1.py', 'labenv/native_dynamics.py',
    'labenv/native_specimens.py', 'labenv/__init__.py', 'labenv/environment.py', 'labenv/scenario.py',
    'labenv/quantized_cpu_inference.py', 'labenv/native_token_assessment.py', 'labenv/owned_command.py',
    'labenv/adaptive_source_closure_v3.py', 'labenv/adaptive_source_closure_v2.py',
    'scripts/qualify_native_token_integrity.py', 'labenv/native_source_episode_assessment_v1.py',
    'integrations/arena/native_source_workflow_audit_v1.py', 'labenv/native_control_prerequisites_v1.py'}

def token_checks(folder, root, token_folder, actor, read):
    """Bind all terminal calls to actual independent same-generation decoding."""
    checks = []
    def check(name, value): checks.append(dict(name=name, passed=bool(value)))
    token_folder = Path(token_folder).resolve(); runtime = read(folder/'model-wire/runtime.json'); proof = read(folder/'model-wire/ready-proof.json')
    lifetime = read(folder/'token-command/owner.json')
    command = lifetime['command']
    check('independent_token_worker_exact_unsignalled_owned_lifetime', lifetime.get('status') == 'exited' and lifetime.get('returncode') == 0
          and lifetime.get('stopped') is True and not lifetime.get('termination_signal') and not lifetime.get('interruption_signal') and not lifetime.get('forced_kill')
          and len(command) == 9 and command[:3] == [str(root/'vendor/IsaacLab/.venv/bin/python'),'-u',str(root/'scripts/qualify_native_token_integrity.py')]
          and command[3:6] == ['--output',str(token_folder),'--service'] and command[7:] == ['--wire',str(folder/'model-wire')]
          and Path(command[6]).resolve().is_relative_to(root/'reports'))
    result = read(token_folder/'qualification.json')
    for name, expected in result['input_sha256'].items():
        path = (token_folder/name).resolve()
        if not path.is_relative_to(token_folder): raise ValueError('Token evidence escaped review folder')
        check('token_artifact:'+name, hashlib.sha256(read(path,raw=True)).hexdigest() == expected)
    check('independent_token_only_review_no_generation_or_scientific_promotion', result['token_text_integrity_passed'] is True
          and result['inference_started'] is False and result['physics_started'] is False and result['scientific_success_qualified'] is False
          and result['generation_authentication_qualified'] is False)
    identity = dict(pid=proof['pid'], start_ticks=proof['start_ticks'], command=runtime['native_command'], model_mapped=True, cpu_only=True, owns_loopback=True)
    check('token_review_exact_mapped_model_and_generation', runtime['model']=='qwen3-30b-a3b-cpu-q4km-native'
          and runtime['revision']=='e4d4bafdfb96a411a163846265362aceb0b9c63a'
          and result['model'] == runtime['model'] and result['revision'] == runtime['revision']
          and result['model_sha256'] == runtime['model_sha256'] and result['final_identity'] == identity)
    requests = read(token_folder/'tokenizer-requests.json')
    check('token_routes_are_only_actual_same_generation_metadata_and_decoding', bool(requests) and all(
        r['route'] in ('/props', '/v1/models', '/tokenize', '/detokenize') and r['before'] == r['after'] == identity for r in requests))
    props = [r for r in requests if r['method'] == 'GET' and r['route'] == '/props']
    models = [r for r in requests if r['method'] == 'GET' and r['route'] == '/v1/models']
    if len(props) != 1 or len(models) != 1: raise ValueError('One actual tokenizer metadata exchange required')
    props = props[0]['response']; models = [r for r in models[0]['response']['data'] if r['id'] == runtime['model']]
    check('actual_vocabulary_model_path_and_EOS_metadata', len(models) == 1 and models[0]['meta']['n_vocab'] == result['vocabulary_size']
          and props['model_alias'] == runtime['model'] and props['model_path'] == runtime['native_command'][runtime['native_command'].index('-m')+1]
          and props['eos_token'] == result['eos_text'])
    eos = [r for r in requests if r['route'] == '/tokenize' and r['payload'] == dict(content=props['eos_token'], add_special=False, parse_special=True)]
    check('actual_EOS_ID_bound', len(eos) == 1 and eos[0]['response']['tokens'] == [result['eos_id']])
    prefixes = result['original_prefixes']; paths = sorted((folder/'model-wire').glob('call-*/record.json'))
    check('all_terminal_calls_not_just_successful_prefix', len(prefixes) == 1 and prefixes[0]['source'] == str((folder/'model-wire').relative_to(root))
          and len(paths) == len(actor['calls']) == len(actor['decisions']) == len(prefixes[0]['completed_call_prefix']) == len(result['assessments']) and bool(paths))
    prefix = prefixes[0]
    for name, expected in prefix['metadata_sha256'].items():
        raw = read(folder/'model-wire'/name,raw=True); copied = read(token_folder/'prefixes/prefix-000'/name,raw=True)
        check('exact_token_prefix_metadata:'+name, hashlib.sha256(raw).hexdigest() == expected and raw == copied)
    for i, path in enumerate(paths):
        source = read(path); entry = prefix['completed_call_prefix'][i]; copied_path = (token_folder/entry['path']).resolve()
        if not copied_path.is_relative_to(token_folder): raise ValueError('Copied token call escaped review')
        raw = read(copied_path,raw=True); copied = read(copied_path)
        check(f'token-call-{i}:exact_complete_actor_and_wire_record', source == copied == actor['calls'][i]
              and source['index'] == i and source['status'] == 'completed' and entry['source'] == str(path.relative_to(root))
              and entry['sha256'] == hashlib.sha256(raw).hexdigest())
        decoded = [r for r in requests if r['route'] == '/detokenize' and r['payload'] == dict(tokens=source['native_response']['tokens'])]
        if not decoded: raise ValueError('Actual generated IDs were not independently decoded')
        independent = assess_text(source, decoded[0]['response']['content'], vocabulary_size=result['vocabulary_size'], eos_id=result['eos_id'], eos_text=result['eos_text'])
        check(f'token-call-{i}:decoded_exact_reply_and_EOS', independent['token_text_integrity_passed'] and result['assessments'][i] == dict(record=entry['path'], assessment=independent))
    check('retained_valid_ID_and_wrong_text_adversaries_rejected', {r['name'] for r in result['retained_mutations']} == {
        'out_of_vocabulary_token', 'substituted_valid_vocabulary_token', 'changed_native_and_agent_text'}
        and all(r['rejected'] is True for r in result['retained_mutations']))
    return checks



def audit(folder,root,token_folder=None,*,owner_record=None):
    folder,root=Path(folder).resolve(),Path(root).resolve();require(folder.is_relative_to(root/'reports'),'Owned native report required')
    checks,inputs,external,episodes=[],{},{},[];error=None
    result=dict(schema_version='native-source-model-independent-assessment-1',status='failed_checks',
        execution_integrity_passed=False,native_actual_model_interface_qualified=False,
        native_source_model_workflow_qualified=False,physical_source_execution_integrity_qualified=False,
        published_source_lineage_qualified=False,terminal_supervisor_qualified=False,
        native_elastic_assay_qualified=False,new_material_response=False,new_physical_material_measurements=0,
        model_selected_recovery_qualified=False,rl_training_qualified=False,empirical_fidelity_qualified=False,
        comparative_agent_benefit_established=False,discovery_established=False,
        neighboring_world_reset_isolation_qualified=False,realtime_autonomy_qualified=False,
        model_generation_authentication_qualified=False,checks=checks,input_sha256=inputs,external_input_sha256=external,
        episode_assessments=episodes,scope=__doc__)
    record={}; actor={}; outcome='unverified'; token_passed=False
    def capture(path):
        path=Path(path).resolve();require(path.is_relative_to(root),'Source evidence escaped project')
        sha=digest(path)
        if path.is_relative_to(folder):inputs[str(path.relative_to(folder))]=sha
        else:external[str(path.relative_to(root))]=sha
        return sha
    def read(path,raw=False):
        path=Path(path).resolve();capture(path)
        if raw:return path.read_bytes()
        return json.loads(path.read_bytes(),parse_constant=lambda value:(_ for _ in()).throw(ValueError('Nonfinite JSON:'+value)))
    def check(name,value):checks.append(dict(name=name,passed=bool(value)));require(value,name)
    def close_arrays(a,b,label,rtol=1e-5,atol=1e-12):
        a,b=np.asarray(a),np.asarray(b)
        require(a.shape==b.shape and np.isfinite(a).all()and np.isfinite(b).all()and np.allclose(a,b,rtol=rtol,atol=atol),label)
    try:
        admission=read(folder/'admission.json');record=read(folder/'execution.json');worker=read(folder/'worker/owner.json')
        network=read(folder/'network.json');specimens=read(folder/'specimens.json');plan=read(folder/'plan.json')
        actor=read(folder/'actor.json')
        check('predeclared_actual_model_one_world_source_domain',admission.get('schema_version')=='native-source-model-admission-1'
            and admission.get('control_mode')==record.get('control_mode')=='actual_local_model'
            and admission.get('num_envs')==record.get('num_envs')==1 and admission.get('episodes_per_world')==1
            and admission.get('training_reward_enabled') is False and admission.get('native_elastic_assay_qualified') is False
            and admission.get('new_material_response') is False and admission.get('model_selected_recovery') is False
            and admission.get('reference_scientific_sequence_used') is False and admission.get('model_actor') is True
            and admission.get('worker_entrypoint')==ENTRY and admission.get('policy_entrypoint')==POLICY
            and admission.get('clock_policy')==record.get('clock_policy')=='decision_boundary_hold'
            and admission.get('max_decisions')==14 and admission.get('max_tokens_per_decision')==64
            and admission.get('expected_decimation')==8 and admission.get('expected_physics_dt_s')==1/240
            and admission.get('configuration_entrypoint')=='integrations/arena/furnished_source_workflow_v1.py'
            and admission.get('measurement_domain')==source_contract()['measurement_domain']
            and read(folder/'task.json')==source_contract()
            and plan==dict(schema_version='native-source-scientific-plan-1',commands=[dict(action='accept_result')]))
        required_inputs={'manager-room.usdc','source-room.usdc','source-network.json','source-scene-adjustments.json',
            'network.json','backend.json','plan.json','task.json','specimens.json','original-specimens.json',
            'specimen-selection.json','source-contract-input.json','source-prerequisite.json','published-inputs.json',
            'control-prerequisites.json','model-service/runtime.json','model-service/ready-proof.json','model-service/preparation.json'}
        check('explicit_owned_source_and_input_inventory',REQUIRED_SOURCES<=set(admission['source_sha256']) and set(admission['native_source_registry'])<=set(admission['source_sha256'])
            and set(admission['sdk_sha256'])==set(SDK.values())and required_inputs<=set(admission['frozen_input_sha256']))
        for group,copies in [('source_sha256','sources'),('sdk_sha256','sdk')]:
            for name,sha in admission[group].items():
                relative=Path(name);require(not relative.is_absolute()and'..'not in relative.parts,'Canonical source/SDK identity required')
                copied=(folder/copies/relative).resolve();require(copied.is_relative_to(folder/copies),'Source/SDK copy escaped its own retained directory')
                check(group+':'+name,capture(root/relative)==sha==capture(copied))
        for name,sha in admission['frozen_input_sha256'].items():
            relative=Path(name);require(not relative.is_absolute()and'..'not in relative.parts,'Canonical frozen input required')
            path=(folder/relative).resolve();require(path.is_relative_to(folder),'Frozen input escaped report')
            check('frozen_input:'+name,capture(path)==sha)
        check('actual_four_imported_upstream_modules_bound',set(record.get('actual_sdk_sources',{}))==set(SDK)
            and all(record['actual_sdk_sources'][module]==dict(path=name,sha256=admission['sdk_sha256'][name])for module,name in SDK.items()))
        for name,sha in admission['external_input_sha256'].items():
            relative=Path(name);require(not relative.is_absolute() and '..' not in relative.parts,'Canonical original input identity required')
            check('external_input:'+name,capture(root/relative)==sha)
        source_prerequisite=verify_source_prerequisite(root,folder)
        check('fresh_terminal_reference_and_all_raw_source_prerequisites_bound',source_prerequisite==admission.get('source_prerequisite'))
        capture(folder/'source-prerequisite.json')
        for name,sha in source_prerequisite['original_sha256'].items():check('original_reference:'+name,capture(root/name)==sha)
        for name,sha in source_prerequisite['copied_sha256'].items():check('retained_reference:'+name,capture(folder/name)==sha)
        original=read(folder/'original-specimens.json');selection=read(folder/'specimen-selection.json')
        selected=[r for r in original['specimens'] if r['id']==admission['selected_specimen_id']]
        expected=dict(original);expected['specimens']=selected
        qualified=read(folder/'source-prerequisites/report/specimens.json')
        qualified_rows=[r for r in qualified['specimens'] if r['id']==admission['selected_specimen_id']]
        check('explicit_one_row_subset_of_original_and_qualified_reference',len(selected)==len(qualified_rows)==1
            and selected==qualified_rows and specimens==expected
            and specimens.get('schema_version')==qualified.get('schema_version')
            and selection==dict(schema_version='native-source-model-selection-1',selected_specimen_id=admission['selected_specimen_id'],
                original_sha256=capture(folder/'original-specimens.json'),selected_sha256=capture(folder/'specimens.json')))
        archive=root/'.cache/datasets/CrossedBarrel.zip'
        check('actual_pinned_author_archive',capture(archive)==ARCHIVE_SHA256)
        import zipfile
        published=read(folder/'published-inputs.json')
        with zipfile.ZipFile(archive) as original_archive:
            members=published['members']
            check('selected_original_curve_and_parameters_retained',published['archive_sha256']==ARCHIVE_SHA256
                and len(members)==2 and {m['archive_member'] for m in members}=={'parameterspace.csv',read(folder/'source-contract-input.json')['bindings'][0]['source_member']})
            for item in members:
                path=(folder/item['copied_path']).resolve();require(path.is_relative_to(folder/'published-inputs'),'Original source member escaped retained boundary')
                check('original_author_member:'+item['archive_member'],capture(path)==item['sha256'] and path.read_bytes()==original_archive.read(item['archive_member']))
        check('template_is_geometry_only_and_actual_scene_bytes_match',capture(folder/'manager-room.usdc')==capture(folder/'source-room.usdc')==record.get('manager_room_sha256'))
        source_network=read(folder/'source-network.json');expected_network=json.loads(json.dumps(source_network));expected_network.pop('spatial_architectures',None)
        expected_network['room']['process_limits']=network['room']['process_limits']
        check('source_controller_geometry_network_unchanged_except_declared_process_scope',network==expected_network)
        from labenv.native_control_prerequisites_v1 import verify_control_prerequisites
        controls=verify_control_prerequisites(root,folder);capture(folder/'control-prerequisites.json')
        check('actual_typed_controls_are_not_material_qualification',controls.get('bounded_controls_qualified')is True
            and controls.get('complete_mobile_workflow_qualified')is False and admission.get('control_prerequisites')==controls)
        for prerequisite in controls['prerequisites'].values():
            for item in prerequisite['artifacts']:
                capture(root/item['original_path']);capture(folder/item['copied_path'])
        qualifications=admission.get('required_qualification_inputs',[])
        check('two_exact_frozen_control_qualification_inputs',len(qualifications)==2 and
            {q['path']for q in qualifications}=={str(Path(p['source_folder'])/'qualification.json')for p in controls['prerequisites'].values()})
        for item in qualifications:
            name=Path(item['path']);require(not name.is_absolute()and'..'not in name.parts,'Canonical prerequisite qualification path required')
            check('required_qualification:'+item['path'],capture(root/name)==item['sha256'])
        dependencies=admission.get('declared_owner_dependencies',[])
        check('resource_owner_dependency_is_explicitly_frozen',isinstance(dependencies,list)and len(dependencies)<=1)
        for item in dependencies:
            name=Path(item['path']);copied=Path(item['copied_path'])
            require(not name.is_absolute()and'..'not in name.parts and not copied.is_absolute()and'..'not in copied.parts,
                    'Canonical explicit owner dependency/copy required')
            check('frozen_resource_owner_dependency:'+str(name),capture(root/name)==item['sha256']==capture(folder/copied))
        expected_worker=[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',str(root/ENTRY),'--worker','--output',str(folder),'--model-service',str(root/admission['model_service'])]
        check('clean_exact_actual_native_worker',worker.get('command')==expected_worker and worker.get('status')=='exited'
            and worker.get('returncode')==0 and worker.get('stopped')is True and not worker.get('termination_signal')and not worker.get('interruption_signal')
            and type(worker.get('owned_pid'))is int and worker['owned_pid']>0 and type(worker.get('owned_start_ticks'))is int and worker['owned_start_ticks']>0)
        check('actual_native_interface_clock_and_neutral_reward',record.get('status') in ('completed','unresolved_budget') and record.get('physics_started')is True
            and record.get('environment_class')=='IsaacLabArenaManagerBasedRLEnv'and record.get('action_terms')==['laboratory']
            and record.get('reward_terms')==[]and record.get('physics_dt_s')==1/240 and record.get('decimation')==8
            and record.get('physics_stepper')=='upstream_ManagerBasedRLEnv.step_only'and record.get('cached_result_replay_used')is False
            and type(record.get('physics_step_start'))is int and type(record.get('physics_step_end'))is int
            and 0<=record['physics_step_start']<record['physics_step_end']
            and record.get('gpu_lease',{}).get('path')==str(root/'reports/.lab-gpu-owner.lock')and record['gpu_lease'].get('holder_pid')==worker['owned_pid'])
        check('historical_source_scope_not_new_material_or_presumed_recovery',record.get('source_kind')=='recorded_data'
            and record.get('published_compression_retrieval')is True and record.get('new_physical_material_measurements')==0
            and record.get('native_elastic_assay_qualified')is False and record.get('new_material_response')is False
            and record.get('training_reward_enabled')is False and record.get('learned_policy')is False
            and record.get('model_selected_recovery')is False and record.get('empirical_fidelity')is False
            and record.get('material_readbacks')==[])
        contract=read(folder/'recorded-source-contract.json');initial_contract=read(folder/'source-contract-input.json')
        rows=specimens['specimens'];require(len(rows)==1 and rows[0]['id']==admission['selected_specimen_id'],'One exact selected source specimen required')
        check('frozen_contract_and_actual_factory_bind_same_private_source_specimens',contract==initial_contract==record.get('recorded_specimen_contract')
            and contract.get('schema_version')=='native-recorded-specimen-contract-1'and contract.get('measurement_kind')==KIND
            and contract.get('native_specimens')==specimens==record.get('specimens')and contract.get('private_evaluator_input')is True
            and contract.get('native_elastic_assay_qualified')is False)
        expected_masses=[r['mass_kg']for r in rows];expected_inertias=[inertia(m)for m in expected_masses]
        close_arrays(contract['masses_kg'],expected_masses,'Input source masses changed',rtol=0,atol=0)
        close_arrays(contract['inertias_kg_m2'],expected_inertias,'Input cuboid inertia changed',rtol=1e-12,atol=1e-15)
        dynamics=record['native_source_dynamics'];check('properties_assigned_before_factory',dynamics.get('provisioned_before_workflow_construction')is True
            and dynamics.get('native_stage_meters_per_unit')==1. and dynamics.get('native_collision_proxy')=='USD unit cube with declared meter scales')
        close_arrays(dynamics['actual_body_mass_kg'],expected_masses,'Actual provisioned source masses changed')
        close_arrays(dynamics['actual_body_inertia_kg_m2'],expected_inertias,'Actual provisioned source inertias changed',atol=1e-12)
        close_arrays(dynamics['actual_handling_dimensions_m'],[[.035,.03,.04]],'Actual handling envelope changed',rtol=1e-6,atol=1e-9)
        com=np.asarray(dynamics['actual_center_of_mass_and_principal_axes_pose_m_xyzw'])
        check('actual_center_of_mass_is_centered_with_finite_principal_axis_pose',com.shape==(1,7)and np.isfinite(com).all()
            and np.max(np.abs(com[:,:3]))<=1e-7 and np.allclose(np.linalg.norm(com[:,3:],axis=1),1.,rtol=0,atol=1e-6))
        for name,item in dynamics['sdk_sources'].items():
            original=Path(item['path']).resolve();require(original.is_relative_to(root),'Actual dynamics SDK source outside project')
            check('actual_dynamics_sdk:'+name,capture(original)==item['sha256']==capture(folder/'dynamics-sdk-sources'/name))
        for label in ('before','after'):
            data=record['body_readbacks'][label]
            close_arrays(data['mass_kg'],expected_masses,'Actual before/after body mass changed:'+label)
            close_arrays(data['inertia_kg_m2'],expected_inertias,'Actual before/after inertia changed:'+label)
            check('body_readback_clock:'+label,type(data['step'])is int and record['physics_step_start']<=data['step']<=record['physics_step_end'])
        properties=record.get('recorded_specimen_property_readbacks',[])
        check('construction_reset_and_loading_actual_properties_retained',bool(properties) and properties[0].get('stage')=='construction'
            and any(r.get('stage')=='reset-world-0' for r in properties))
        for data in properties:
            close_arrays(data['actual_body_mass_kg'],expected_masses,'Actual source instrument body mass changed')
            close_arrays(data['actual_body_inertia_kg_m2'],expected_inertias,'Actual source instrument inertia changed')
        completed=record.get('completed_episodes',[])
        check('at_most_one_actual_terminal_source_episode',len(completed)<=1 and len(record.get('worlds',[]))==1)
        episode=completed[0] if completed else None
        world=episode if episode is not None else record['worlds'][0]
        assessed=assess_prefix(world,network,rows[0],folder,root,capture,completed_episode=episode)
        episodes.append(assessed);outcome=assessed['outcome']
        check('terminal_status_and_upstream_metrics_separate_science_from_completion',
            (record['status']=='completed')==(episode is not None)
            and (record['status']!='unresolved_budget' or outcome=='open_prefix')
            and (episode is None and record.get('metrics')=={} or episode is not None
                and record.get('metrics',{}).get('num_episodes')==1
                and record['metrics'].get('success_rate')==(1. if assessed['scientifically_valid'] is True else 0.)))
        events=world['events']
        extra=actor_checks(actor,events,record.get('scientific_actions',[]),record.get('native_source_action_buffers',[]),
            record.get('model_delivery_clocks',[]),network,execution_status=record['status'])
        checks.extend(extra);require(bool(extra) and all(r['passed'] for r in extra),'Independent actor/held-clock/consumed-buffer assessment failed')
        check('actual_model_start_choices_only',record.get('policy_starts')==[dict(step=d['step_before'],worlds=[0],request_id=d['request_id'])
            for d in actor['decisions'] if d['choice']==1])
        jobs=[r['job_id'] for r in assessed['source_retrievals']]
        check('unique_actual_source_job_namespace',len(jobs)==len(set(jobs)))
        if jobs:check('actual_source_instrument_loading_property_readback',any(r.get('stage')=='recorded-loading' for r in properties))
        batches=record.get('instrument_batches',[])
        check('actual_job_dispatches_match_actual_source_retrievals',sorted(job for batch in batches for job in batch['job_ids'])==sorted(jobs)
            and all(batch['size']==len(batch['job_ids'])and type(batch['step'])is int for batch in batches))
        expected_results={e['job_id']:e['result']for e in events if e.get('outcome')=='assay'}
        batch_folders=sorted((folder/'recorded-batches').glob('batch-*'))
        check('all_and_only_actual_source_batches_retained',len(batch_folders)==len(batches))
        for index,(batch_folder,dispatch)in enumerate(zip(batch_folders,batches)):
            check('canonical_source_batch_identity:'+str(index),batch_folder.name==f'batch-{index:03d}')
            data=read(batch_folder/'batch.json')
            check('source_batch_domain_and_job_projection:'+str(index),data.get('schema_version')=='native-recorded-compression-batch-1'
                and data.get('measurement_kind')==KIND and data.get('source_kind')=='recorded_data'
                and data.get('new_physical_material_measurements')==0 and data.get('native_elastic_assay_qualified')is False
                and len(data.get('results',[]))==len(data.get('inputs',[]))==dispatch['size']
                and [r.get('job_id')for r in data['results']]==dispatch['job_ids'])
            for j,(parameters,observation)in enumerate(zip(data['inputs'],data['results'])):
                check('actual_source_batch_observation:'+observation['job_id'],observation==expected_results[observation['job_id']]
                    and parameters==observation['acquisition_parameters']and read(batch_folder/f'job-{j}/observation.json')==observation)
        loading=record.get('recorded_loading_readbacks',[])
        check('actual_loading_readback_inputs_retained_when_requested',bool(loading)==bool(jobs))
        station=next(s for s in network['stations']if s['id']==network['spatial_instrument']['station'])
        for row in loading:
            artifact=row['artifact'];path=(folder/artifact['path']).resolve()
            require(path.is_relative_to(folder/'recorded-loading-readbacks'),'Loading input readback escaped its retained directory')
            check('actual_loading_inputs:'+artifact['path'],capture(path)==artifact['sha256']and read(path)=={k:v for k,v in row.items()if k!='artifact'})
            contact=np.asarray(row['raw_contact_vectors_N']);sample=np.asarray(row['sample_position_m']);hand=np.asarray(row['hand_position_m'])
            require(contact.shape==(6,3)and sample.shape==hand.shape==(3,)and np.isfinite(contact).all()
                and np.isfinite(sample).all()and np.isfinite(hand).all(),'Actual contact/pose loading input shape or finiteness changed')
            position_error=float(np.linalg.norm(sample-np.asarray(station['sample_position_m'])))
            finger=float(np.linalg.norm(contact[:2]));pad=float(np.linalg.norm(contact[5]));clear=bool(hand[0]<station['sample_position_m'][0]-.2)
            same(row['position_error_m'],position_error,'Loading position summary contradicts actual pose inputs',rtol=1e-6)
            same(row['finger_contact_N'],finger,'Loading finger summary contradicts actual raw contacts',rtol=1e-6)
            same(row['pad_contact_N'],pad,'Loading pad summary contradicts actual raw contacts',rtol=1e-6)
            check('actual_released_loading_gate:'+artifact['path'],row['robot_clear']is clear and clear
                and row['loaded_station']==station['id']and position_error<=.01 and finger<=.001 and pad>=.005)
        for actual_world in [world]:
            events=actual_world['events'];world_id,epoch=actual_world['id'],actual_world['epoch']
            own=[r for r in loading if r['world']==world_id and r['epoch']==epoch]
            for event in [e for e in events if e.get('outcome')=='recorded_loading_readback']:
                check('loading_event_bound_to_raw:'+event['artifact']['path'],sum(r['artifact']==event['artifact']and r['step']==event['step']
                    and r['phase']==event['phase']and r['job_id']==event['job_id']for r in own)==1)
            require(len([e for e in events if e.get('outcome')=='recorded_loading_readback'])==len(own),'Unprojected or duplicated loading input evidence')
            for boundary_kind,phase in [('recorded_loading_observation','initial_loading'),('recorded_guard_closed','verify_guard'),
                    ('recorded_source_result_observed','wait'),('assay','verify_open')]:
                for event in [e for e in events if e.get('outcome')==boundary_kind]:
                    check(f'physical_loading_boundary:{world_id}:{epoch}:{event["step"]}:{phase}',sum(r['phase']==phase and r['step']==event['step']for r in own)==1)
        check('actual_observed_guard_files_bound_when_requested',bool(record.get('recorded_instrument_readbacks'))==bool(jobs))
        for row in record['recorded_instrument_readbacks']:
            artifact=row['artifact'];path=(folder/artifact['path']).resolve();require(path.is_relative_to(folder/'recorded-instrument-readbacks'),'Guard readback escaped retained directory')
            check('actual_guard_readback:'+artifact['path'],capture(path)==artifact['sha256']and read(path)=={k:v for k,v in row.items()if k!='artifact'})
        check('all_guard_events_are_actual_owned_readbacks',all(any(all(e.get(k)==r.get(k)for k in('world','epoch','step','phase','job_id','guard_pose_m_xyzw','crosshead_pose_m_xyzw'))
            for r in record['recorded_instrument_readbacks'])for e in events if e.get('outcome')in('recorded_guard_closed','recorded_guard_opened')))
        resets=record.get('resets',[])
        check('actual_selected_world_reset_evidence_without_neighbor_claim',bool(resets) and all(
            r['worlds']==[0] and r['other_worlds']==[] and r['neighbor_state_and_jobs_unchanged'] is True for r in resets))
        scene_checks=scene_and_reset_checks(record,network)
        for name,value in scene_checks.items():
            if name not in ('explicit_selected_reset_scientific_snapshots','neighboring_scientific_lineage_preserved'):check(name,value)
        check('actual_single_world_reset_snapshots',bool(record['reset_scientific_lineage'])
            and all(r['worlds']==[0] and r['other_worlds']==[] for r in record['reset_scientific_lineage']))
        public_resets=record.get('reset_public_control_lineage',[])
        public_fields=('awaiting_action','last_action_result','active_scientific_operation','last_physical_completion','unresolved')
        check('actual_selected_reset_clears_public_control_state',bool(public_resets) and all(r['worlds']==[0]
            and r['other_worlds']==[] and len(r['before'])==len(r['after'])==1 and set(r['after'][0])==set(public_fields)
            and all(v is None for v in r['after'][0].values()) for r in public_resets))
        frames=read(folder/'trajectories.json')
        check('actual_monotonic_grounded_body_trajectories_when_due',isinstance(frames,list)
            and all(type(f['step']) is int and len(f['robot_root_pose_m_xyzw'])==len(f['sample_pose_m_xyzw'])==1
                and all(.12<pose[2]<.25 and len(pose)==7 and all(finite(x) for x in pose) for pose in f['robot_root_pose_m_xyzw'])
                and all(len(p)==7 and all(finite(x) for x in p) for p in f['sample_pose_m_xyzw']) for f in frames)
            and all(b['step']>a['step'] for a,b in zip(frames,frames[1:]))
            and (record['physics_step_end']-record['physics_step_start']<240 or bool(frames)))
        check('actual_robot_workstation_contacts_bounded',len(record.get('peak_workstation_contact_N',[]))==1
            and all(finite(v) and 0<=v<=1. for v in record['peak_workstation_contact_N']))
        for name in ('runtime.json','ready-proof.json','preparation.json'):
            check('same_admitted_model_metadata:'+name,read(folder/'model-wire'/name)==read(folder/'model-service'/name))
        runtime=read(folder/'model-wire/runtime.json')
        wire=audit_wire(folder/'model-wire',actor['calls'],model=runtime['model'],revision=runtime['revision'])
        check('actual_local_native_model_transport',wire.get('execution_integrity_passed') is True)
        for name,sha in wire['input_sha256'].items():check('wire:'+name,capture(folder/'model-wire'/name)==sha)
        for name,sha in {**runtime['source_sha256'],**runtime['libraries']}.items():check('actual_model_source_or_library:'+name,capture(root/name)==sha)
        require(token_folder is not None and Path(token_folder).resolve()==folder/'token-review','Exact owned independent token review required')
        extra=token_checks(folder,root,token_folder,actor,read);checks.extend(extra)
        token_passed=bool(extra) and all(r['passed'] for r in extra);require(token_passed,'Actual all-call token decoding failed')
        # Optional postterminal ownership composes after this in-process audit.
        if owner_record is not None:
            from labenv.contact_acquisition_baseline_v1 import observed_generation
            path=Path(owner_record).resolve();require(path.is_relative_to(root/'reports'),'Exact outer owner must be retained')
            launch=read(path);require(len(launch['jobs'])==1,'One exact outer owner required');job=launch['jobs'][0]
            require(type(job.get('pid'))is int and job['pid']>0 and type(job.get('start_ticks'))is int and job['start_ticks']>0,
                'Positive exact outer supervisor generation required')
            command=job['command'];divider=command.index('--');child=command[divider+1:]
            check('exact_outer_supervisor_and_source_entrypoint',command[:divider+1]==[str(root/'vendor/IsaacLab/.venv/bin/python'),'-X','faulthandler','-u',str(root/'scripts/run_owned_command.py'),
                '--output',str(path.parent/'command'),'--']and child[:5]==[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',str(root/ENTRY)])
            options=child[5:];require(len(options)%2==0,'Exact paired source-model runner arguments required')
            pairs=list(zip(options[::2],options[1::2]));allowed={'--output','--specimens','--specimen-id','--reference-report','--reference-owner','--model-service','--after-owner-record','--required-qualification'}
            mandatory={'--output','--specimens','--specimen-id','--reference-report','--reference-owner','--model-service'}
            check('exact_outer_cli_prerequisites_selection_and_model_service',all(k in allowed for k,_ in pairs)
                and all(len([v for k,v in pairs if k==key])==1 for key in mandatory)
                and next(v for k,v in pairs if k=='--output')==str(folder)
                and next(v for k,v in pairs if k=='--specimen-id')==admission['selected_specimen_id']
                and next(v for k,v in pairs if k=='--model-service')==str(root/admission['model_service'])
                and next(v for k,v in pairs if k=='--reference-report')==str(root/source_prerequisite['report'])
                and next(v for k,v in pairs if k=='--reference-owner')==str(root/source_prerequisite['owner_record'])
                and sorted(str(Path(v).resolve().relative_to(root)) for k,v in pairs if k=='--required-qualification')==sorted(q['path'] for q in qualifications)
                and [str(Path(v).resolve().relative_to(root)) for k,v in pairs if k=='--after-owner-record']==[d['path'] for d in dependencies])
            check('actual_original_specimens_input_bound',capture(Path(next(v for k,v in pairs if k=='--specimens')))==capture(folder/'original-specimens.json'))
            terminal=read(path.parent/'command/owner.json');proof=read(path.parent/'preterminal-live-generations.json')
            check('exact_terminal_outer_source_generation',terminal.get('command')==child and terminal.get('status')=='exited'
                and terminal.get('returncode')==0 and terminal.get('stopped')is True and terminal.get('coordinator_pid')==job['pid']
                and type(terminal.get('owned_pid'))is int and terminal['owned_pid']>0
                and type(terminal.get('owned_start_ticks'))is int and terminal['owned_start_ticks']>0
                and worker.get('coordinator_pid')==terminal.get('owned_pid')and not terminal.get('termination_signal')and not terminal.get('interruption_signal'))
            observed_generation(proof.get('supervisor'),job['pid'],job['start_ticks'],command,root)
            observed_generation(proof.get('child'),terminal['owned_pid'],terminal['owned_start_ticks'],child,root,parent_pid=job['pid'])
            snapshot=proof.get('child_owner_record',{})
            check('actual_observed_outer_child_owner_matches_terminal_generation',snapshot.get('status')=='running'
                and snapshot.get('coordinator_pid')==job['pid']and snapshot.get('command')==child
                and snapshot.get('owned_pid')==terminal['owned_pid']and snapshot.get('owned_start_ticks')==terminal['owned_start_ticks'])
            result['terminal_supervisor_qualified']=True
        check('all_captured_owned_and_original_evidence_still_unchanged',
            all(digest(folder/name)==sha for name,sha in inputs.items())and all(digest(root/name)==sha for name,sha in external.items()))
    except (OSError,ValueError,KeyError,TypeError,IndexError,ZeroDivisionError,StopIteration,ImportError,OverflowError)as exc:error=repr(exc)
    passed=error is None and bool(checks)and all(c['passed']for c in checks)
    valid=passed and outcome=='valid_archive'
    result.update(status='passed' if passed else 'failed_checks',error=error,outcome=outcome,
        execution_integrity_passed=passed,native_actual_model_interface_qualified=passed,
        native_source_model_workflow_qualified=valid,scientifically_valid_conclusion_qualified=valid,
        physical_source_execution_integrity_qualified=passed,published_source_lineage_qualified=passed,
        operational_archive_completed=passed and outcome in ('valid_archive','invalid_science'),
        scientifically_invalid_archive=passed and outcome=='invalid_science',
        actual_model_abstention=passed and outcome=='unresolved_agent',
        actual_model_budget_exhaustion=passed and outcome=='open_prefix',
        token_text_integrity_passed=passed and token_passed,
        scientifically_valid_episodes=sum(e['scientifically_valid'] is True for e in episodes),
        actual_model_calls=len(actor.get('calls',[])),actual_decisions=len(actor.get('decisions',[])),
        physical_simulation_steps=(record['physics_step_end']-record['physics_step_start']) if all(type(record.get(k)) is int for k in ('physics_step_start','physics_step_end')) else None,
        actual_native_end_counter=record.get('physics_step_end'),
        wall_inference_seconds=sum(r.get('wall_seconds',0) for r in actor.get('decisions',[])))
    if not passed:
        for key,value in list(result.items()):
            if key.endswith('_qualified')and isinstance(value,bool):result[key]=False
    return result
