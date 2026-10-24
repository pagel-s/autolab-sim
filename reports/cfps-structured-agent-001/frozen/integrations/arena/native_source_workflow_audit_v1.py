"""Independent reference qualification of native published-source workflows.

Rigid handling, balance, custody, guard, archive and reset execution are native.
The material numerator is a historical published author measurement. This audit
does not qualify new deformation, a constitutive material, RL training, a model
policy or model-selected scientific recovery.
"""
import json
import math
from pathlib import Path

import numpy as np

from labenv.native_source_episode_assessment_v1 import (
    ARCHIVE_SHA256,DOMAIN,KIND,assess_episode,digest,require,same,finite)
from labenv.native_boundary_lifecycle_audit_v1 import SDK

ENTRY='integrations/arena/qualify_native_source_workflow_v1.py'
REQUIRED_SOURCES={ENTRY,'integrations/arena/native_source_workflow_audit_v1.py',
    'integrations/arena/furnished_source_workflow_v1.py','integrations/arena/furnished_scientific_core_v1.py',
    'labenv/native_source_episode_assessment_v1.py','labenv/native_measurement_domain_v1.py',
    'labenv/native_recorded_compression_v1.py','labenv/native_source_skill_protocol_v1.py',
    'labenv/native_recorded_compression_v2.py',
    'labenv/native_array_readback_v1.py','labenv/balance_evidence_v1.py','labenv/native_dynamics.py',
    'labenv/native_specimens.py','labenv/__init__.py'}


def inertia(mass):
    x,y,z=.035,.03,.04
    return [mass*(y*y+z*z)/12.,0.,0.,0.,mass*(x*x+z*z)/12.,0.,0.,0.,mass*(x*x+y*y)/12.]


def scene_and_reset_checks(record,network):
    """Reconstruct registration coverage and selected/neighbor scientific resets."""
    registration=record['native_scene_registration'];n=record['num_envs']
    sensors={f'obstacle_contact_{i}'for i in range(19)}
    bodies=registration['actuator_bodies'];lineage=record['reset_scientific_lineage']
    checks=dict(
        actual_nineteen_registered_monitors=set(registration['monitored_body_sensor_names'])==sensors
            and len(registration['monitored_robot_bodies'])==19
            and registration['monitored_contact_partners']==network['contact_partners'],
        actual_native_actuators_in_each_world=len(bodies)==2*n
            and {(b['world'],b['entity'])for b in bodies}=={(i,name)for i in range(n)for name in('compression_crosshead','compression_guard')}
            and all(b['kinematic_rigid_body']is True for b in bodies)
            and set(registration['actuator_entities'])=={'compression_crosshead','compression_guard'},
        explicit_selected_reset_scientific_snapshots=bool(lineage)and any(r['other_worlds']for r in lineage),
        native_scientific_reset_has_no_hidden_physics_step=bool(lineage)and all(
            type(r['physics_step_before'])is int and r['physics_step_before']==r['physics_step_after']for r in lineage),
        selected_reset_clears_measurement_and_acceptance=bool(lineage),
        neighboring_scientific_lineage_preserved=bool(lineage))
    for row in lineage:
        ids,others=row['worlds'],row['other_worlds']
        require(all(type(i)is int for i in ids+others)and len(ids)==len(set(ids))and len(others)==len(set(others))
            and set(ids).isdisjoint(others)and set(ids+others)==set(range(n)), 'Reset must partition actual native worlds')
        require(len(row['before'])==len(row['after'])==n,'Reset scientific snapshots must cover all native worlds')
        checks['neighboring_scientific_lineage_preserved'] &= all(row['before'][i]==row['after'][i]for i in others)
        checks['selected_reset_clears_measurement_and_acceptance'] &= all(
            row['after'][i]['mass']is None and row['after'][i]['assay']is None and row['after'][i]['assay_job_id']is None
            and row['after'][i]['support_revision']==0 and row['after'][i]['accepted']is False
            and row['after'][i]['scientific_valid']is False and row['after'][i]['evaluation']is None
            and row['after'][i]['loaded_station']==network['transfer']['source']for i in ids)
    return checks


def audit(folder,root,*,owner_record=None):
    folder,root=Path(folder).resolve(),Path(root).resolve();require(folder.is_relative_to(root/'reports'),'Owned native report required')
    checks,inputs,external,episodes=[],{},{},[];error=None
    result=dict(schema_version='native-source-workflow-assessment-1',status='failed_checks',
        native_source_retrieval_workflow_qualified=False,physical_source_execution_integrity_qualified=False,
        published_source_lineage_qualified=False,terminal_supervisor_qualified=False,
        native_elastic_assay_qualified=False,new_material_response=False,new_physical_material_measurements=0,
        actual_model_policy_qualified=False,model_selected_recovery_qualified=False,rl_training_qualified=False,
        empirical_fidelity_qualified=False,checks=checks,input_sha256=inputs,external_input_sha256=external,
        episode_assessments=episodes,scope=__doc__)
    def capture(path):
        path=Path(path).resolve();require(path.is_relative_to(root),'Source evidence escaped project')
        sha=digest(path)
        if path.is_relative_to(folder):inputs[str(path.relative_to(folder))]=sha
        else:external[str(path.relative_to(root))]=sha
        return sha
    def read(path):
        path=Path(path).resolve();capture(path)
        return json.loads(path.read_bytes(),parse_constant=lambda value:(_ for _ in()).throw(ValueError('Nonfinite JSON:'+value)))
    def check(name,value):checks.append(dict(name=name,passed=bool(value)));require(value,name)
    def close_arrays(a,b,label,rtol=1e-5,atol=1e-12):
        a,b=np.asarray(a),np.asarray(b)
        require(a.shape==b.shape and np.isfinite(a).all()and np.isfinite(b).all()and np.allclose(a,b,rtol=rtol,atol=atol),label)
    try:
        admission=read(folder/'admission.json');record=read(folder/'execution.json');worker=read(folder/'worker/owner.json')
        network=read(folder/'network.json');specimens=read(folder/'specimens.json');plan=read(folder/'plan.json')
        check('predeclared_reference_source_domain',admission.get('schema_version')=='native-source-workflow-admission-1'
            and admission.get('control_mode')==record.get('control_mode')=='reference'
            and admission.get('num_envs')==record.get('num_envs')==2 and admission.get('episodes_per_world')==2
            and admission.get('training_reward_enabled')is False and admission.get('native_elastic_assay_qualified')is False
            and admission.get('new_material_response')is False and admission.get('model_selected_recovery')is False
            and admission.get('configuration_entrypoint')=='integrations/arena/furnished_source_workflow_v1.py'
            and admission.get('measurement_domain',{}).get('id')==DOMAIN
            and admission['measurement_domain'].get('source_kind')=='recorded_data'
            and admission['measurement_domain'].get('objective_unit')=='J/kg')
        required_inputs={'manager-room.usdc','source-room.usdc','source-network.json','source-scene-adjustments.json',
            'network.json','backend.json','plan.json','specimens.json','source-contract-input.json','input-origin-bindings.json','control-prerequisites.json'}
        check('explicit_owned_source_and_input_inventory',REQUIRED_SOURCES<=set(admission['source_sha256'])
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
        origins=read(folder/'input-origin-bindings.json')
        check('declared_original_input_binding_scope',origins.get('schema_version')=='native-source-workflow-inputs-1'
            and origins.get('archive',{}).get('original_path')=='.cache/datasets/CrossedBarrel.zip'
            and origins['archive'].get('sha256')==ARCHIVE_SHA256 and origins['archive'].get('full_archive_copied')is False)
        for item in origins['inputs']:
            relative=Path(item['original_path']);require(not relative.is_absolute()and'..'not in relative.parts,'Canonical original input required')
            check('original_input:'+str(relative),capture(root/relative)==item['sha256'])
            if item.get('copied_path'):
                copied=(folder/item['copied_path']).resolve();require(copied.is_relative_to(folder),'Copied original input escaped report')
                check('retained_original_input:'+item['copied_path'],capture(copied)==item['sha256'])
        check('actual_pinned_author_archive',capture(root/origins['archive']['original_path'])==ARCHIVE_SHA256)
        import zipfile
        with zipfile.ZipFile(root/origins['archive']['original_path'])as archive:
            members=origins['archive']['selected_original_members']
            check('both_selected_original_curves_and_parameters_retained',len(members)==3 and len({m['archive_member']for m in members})==3
                and any(m['archive_member']=='parameterspace.csv'for m in members))
            for item in members:
                path=(folder/item['copied_path']).resolve();require(path.is_relative_to(folder/'published-inputs'),'Original author member escaped retained source directory')
                check('original_author_member:'+item['archive_member'],capture(path)==item['sha256']
                    and path.read_bytes()==archive.read(item['archive_member']))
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
        expected_worker=[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',str(root/ENTRY),'--worker','--output',str(folder)]
        check('clean_exact_actual_native_worker',worker.get('command')==expected_worker and worker.get('status')=='exited'
            and worker.get('returncode')==0 and worker.get('stopped')is True and not worker.get('termination_signal')and not worker.get('interruption_signal')
            and type(worker.get('owned_pid'))is int and worker['owned_pid']>0 and type(worker.get('owned_start_ticks'))is int and worker['owned_start_ticks']>0)
        check('actual_native_interface_clock_and_neutral_reward',record.get('status')=='completed'and record.get('physics_started')is True
            and record.get('environment_class')=='IsaacLabArenaManagerBasedRLEnv'and record.get('action_terms')==['laboratory']
            and record.get('reward_terms')==[]and record.get('physics_dt_s')==1/240 and record.get('decimation')==8
            and record.get('physics_stepper')=='upstream_ManagerBasedRLEnv.step_only'and record.get('cached_result_replay_used')is False
            and type(record.get('physics_step_start'))is int and type(record.get('physics_step_end'))is int
            and 0<=record['physics_step_start']<record['physics_step_end']
            and record.get('gpu_lease',{}).get('path')==str(root/'reports/.lab-gpu-owner.lock')and record['gpu_lease'].get('holder_pid')==worker['owned_pid'])
        check('historical_source_scope_not_new_material_or_model_recovery',record.get('source_kind')=='recorded_data'
            and record.get('published_compression_retrieval')is True and record.get('new_physical_material_measurements')==0
            and record.get('native_elastic_assay_qualified')is False and record.get('new_material_response')is False
            and record.get('training_reward_enabled')is False and record.get('learned_policy')is False
            and record.get('model_selected_recovery')is False and record.get('empirical_fidelity')is False
            and record.get('material_readbacks')==[])
        contract=read(folder/'recorded-source-contract.json');initial_contract=read(folder/'source-contract-input.json')
        rows=specimens['specimens'];require(len(rows)==2 and len({r['id']for r in rows})==2,'Two exact source specimens required')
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
        close_arrays(dynamics['actual_handling_dimensions_m'],[[.035,.03,.04]]*2,'Actual handling envelope changed',rtol=1e-6,atol=1e-9)
        com=np.asarray(dynamics['actual_center_of_mass_and_principal_axes_pose_m_xyzw'])
        check('actual_center_of_mass_is_centered_with_finite_principal_axis_pose',com.shape==(2,7)and np.isfinite(com).all()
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
        check('construction_reset_and_loading_actual_properties_retained',bool(properties)
            and properties[0].get('stage')=='construction'and any(r.get('stage')=='recorded-loading'for r in properties)
            and all(any(r.get('stage')==f'reset-world-{world}'for r in properties)for world in range(2)))
        for data in properties:
            close_arrays(data['actual_body_mass_kg'],expected_masses,'Actual source instrument body mass changed')
            close_arrays(data['actual_body_inertia_kg_m2'],expected_inertias,'Actual source instrument inertia changed')
        completed=record.get('completed_episodes',[])
        check('four_actual_completed_epochs_and_upstream_metrics',len(completed)==4 and record.get('metrics',{}).get('num_episodes')==4
            and record['metrics'].get('success_rate')==1. and all(len([e for e in completed if e['id']==i])==2
                and len({e['epoch']for e in completed if e['id']==i})==2 for i in range(2)))
        jobs=[]
        for episode in completed:
            assessed=assess_episode(episode,network,rows[episode['id']],folder,root,capture);episodes.append(assessed)
            check(f'independent_valid_source_conclusion:world-{assessed["world"]}:epoch-{assessed["epoch"]}',assessed['scientifically_valid'])
            jobs.extend(r['job_id']for r in assessed['source_retrievals'])
        check('unique_actual_job_namespace_across_worlds_and_resets',len(jobs)==len(set(jobs))and len(jobs)>=4)
        batches=record.get('instrument_batches',[])
        check('actual_job_dispatches_match_completed_source_retrievals',bool(batches)
            and sorted(job for batch in batches for job in batch['job_ids'])==sorted(jobs)
            and all(batch['size']==len(batch['job_ids'])and type(batch['step'])is int for batch in batches))
        expected_results={e['job_id']:e['result']for episode in completed for e in episode['events']if e.get('outcome')=='assay'}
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
        check('actual_loading_readback_inputs_retained',bool(loading))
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
        for episode in completed:
            events=episode['events'];world,epoch=episode['id'],episode['epoch']
            own=[r for r in loading if r['world']==world and r['epoch']==epoch]
            for event in [e for e in events if e.get('outcome')=='recorded_loading_readback']:
                check('loading_event_bound_to_raw:'+event['artifact']['path'],sum(r['artifact']==event['artifact']and r['step']==event['step']
                    and r['phase']==event['phase']and r['job_id']==event['job_id']for r in own)==1)
            require(len([e for e in events if e.get('outcome')=='recorded_loading_readback'])==len(own),'Unprojected or duplicated loading input evidence')
            for outcome,phase in [('recorded_loading_observation','initial_loading'),('recorded_guard_closed','verify_guard'),
                    ('recorded_source_result_observed','wait'),('assay','verify_open')]:
                for event in [e for e in events if e.get('outcome')==outcome]:
                    check(f'physical_loading_boundary:{world}:{epoch}:{event["step"]}:{phase}',sum(r['phase']==phase and r['step']==event['step']for r in own)==1)
        check('actual_observed_guard_files_bound',bool(record.get('recorded_instrument_readbacks')))
        for row in record['recorded_instrument_readbacks']:
            artifact=row['artifact'];path=(folder/artifact['path']).resolve();require(path.is_relative_to(folder/'recorded-instrument-readbacks'),'Guard readback escaped retained directory')
            check('actual_guard_readback:'+artifact['path'],capture(path)==artifact['sha256']and read(path)=={k:v for k,v in row.items()if k!='artifact'})
        check('all_guard_events_are_actual_owned_readbacks',all(any(all(e.get(k)==r.get(k)for k in('world','epoch','step','phase','job_id','guard_pose_m_xyzw','crosshead_pose_m_xyzw'))
            for r in record['recorded_instrument_readbacks'])for episode in completed for e in episode['events']if e.get('outcome')in('recorded_guard_closed','recorded_guard_opened')))
        resets=record.get('resets',[]);check('selected_native_reset_isolation_exercised',bool(resets)and any(r.get('other_worlds')for r in resets))
        for row in resets:
            check('actual_reset_isolation:'+str(row['step'])+':'+str(row['worlds']),row.get('neighbor_state_and_jobs_unchanged')is True
                and all(row['before'][name][world]==row['after'][name][world]for name in row['before']for world in row['other_worlds']))
        for name,value in scene_and_reset_checks(record,network).items():check(name,value)
        frames=read(folder/'trajectories.json')
        check('actual_nonempty_grounded_body_trajectories',len(frames)>10 and all(type(f['step'])is int and
            len(f['robot_root_pose_m_xyzw'])==len(f['sample_pose_m_xyzw'])==2 and all(.12<pose[2]<.25 and all(finite(x)for x in pose)
            for pose in f['robot_root_pose_m_xyzw'])for f in frames))
        check('actual_robot_workstation_contacts_bounded',len(record.get('peak_workstation_contact_N',[]))==2
            and all(finite(v)and 0<=v<=1. for v in record['peak_workstation_contact_N']))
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
            options=child[5:];require(len(options)%2==0,'Exact paired source-runner arguments required')
            pairs=list(zip(options[::2],options[1::2]));allowed={'--output','--specimens','--after-owner-record','--required-qualification'}
            require(all(k in allowed for k,_ in pairs)and len([v for k,v in pairs if k=='--output'])==1
                and len([v for k,v in pairs if k=='--specimens'])==1 and len([v for k,v in pairs if k=='--after-owner-record'])==len(dependencies)
                and next(v for k,v in pairs if k=='--output')==str(folder),'Actual source runner output/flags changed')
            check('exact_outer_cli_prerequisite_and_dependency_binding',
                sorted(str(Path(v).resolve().relative_to(root))for k,v in pairs if k=='--required-qualification')==sorted(q['path']for q in qualifications)
                and [str(Path(v).resolve().relative_to(root))for k,v in pairs if k=='--after-owner-record']==[d['path']for d in dependencies])
            original_specimens=next(v for k,v in pairs if k=='--specimens')
            check('actual_source_runner_specimens_input_bound',capture(Path(original_specimens))==capture(folder/'specimens.json'))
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
    except (OSError,ValueError,KeyError,TypeError,IndexError,ZeroDivisionError,StopIteration)as exc:error=repr(exc)
    passed=error is None and bool(checks)and all(c['passed']for c in checks)
    result.update(status='passed'if passed else'failed_checks',error=error,
        native_source_retrieval_workflow_qualified=passed,physical_source_execution_integrity_qualified=passed,
        published_source_lineage_qualified=passed,scientifically_valid_episodes=sum(e['scientifically_valid']for e in episodes))
    if not passed:
        for key,value in list(result.items()):
            if key.endswith('_qualified')and isinstance(value,bool):result[key]=False
    return result
