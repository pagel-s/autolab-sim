"""Independent full-room physical and causal audit of conditional programs.

The strict arbitrary-plan episode/profile checks are retained here as a separate
program profile because program stop/error paths may legitimately contain zero
device commands and a native abort acknowledgement. No source native trace is
rewritten. The sole terminal record may therefore be an actual action, program
abort or reset; independent program replay checks which one is justified.

Integrity is separate from operational success, scientific validity and any
comparison establishing rehearsal benefit. Synthetic constitutive physics is
not experimental validation of a real material.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import numpy as np

from .architected_geometry import build_mesh
from .native_control_audit import contains_private_fields,source_snapshots_intact
from .room_scientific import compile_room_plan,public_room_evidence,validate_room_network
from .native_support_audit import invalidates_measurements,audit_support
from .spatial_fem import elastic_evidence


from .room_plan_audit import finite,stable,audit_job
from .scientific_program import validate_program
from .scientific_program_audit import audit_trace


def audit_episode(physical,episode,trace,network,base,read,bind,*,cameras_required=False):
    checks=[]
    def check(name,value):checks.append(dict(name=f'world-{episode["id"]}-{name}',passed=bool(value)))
    i=episode['id'];epoch=episode['epoch'];events=episode['events'];commands=episode['requested_commands']
    syntax=True
    for command in commands:
        try:compile_room_plan(dict(schema_version='native-scientific-plan-1',commands=[command] if command.get('action')=='accept_result' else [command,dict(action='accept_result')]))
        except (ValueError,TypeError,AttributeError):syntax=False
    check('attempt_syntax_without_prescribed_terminal_action',syntax)
    actions=[r for r in trace['events'] if r.get('kind')=='action' and r.get('epoch')==epoch]
    operations=[e for e in events if e.get('command',{}).get('requested_action')]
    finished=[e for e in events if e.get('outcome')=='operation_finished'];gates=[k for k,e in enumerate(events) if e.get('action')=='await_scientific_action']
    attempts=[f'world-{i}-epoch-{epoch}-command-{k+1}' for k in range(len(commands))]
    check('exact_unchanged_commands_and_attempts',0<=len(commands)<=physical['command_budget'] and [r['command'] for r in actions]==commands
        and [e['command']['requested_action'] for e in operations]==commands and [e['command']['attempt_id'] for e in operations]==attempts and [e['attempt_id'] for e in finished]==attempts)
    public=len(actions)==len(commands) and len(gates)>=len(actions)
    for k,row in enumerate(actions):
        if k>=len(gates):public=False;break
        obs=row['observation'];response=row['response'];expected=public_room_evidence(dict(control_protocol_version=2,worlds=[dict(id=i,events=events[:gates[k]+1])]))['worlds'][0]['observations']
        public=public and set(obs)=={'id','revision','status','observations','commands'} and obs['id']==i and obs['status']=='awaiting_action' and obs['observations']==expected and obs['commands']==commands[:k] and not contains_private_fields(obs)
        public=public and row['status']=='completed' and response==dict(world=i,epoch=epoch,accepted_revision=obs['revision'],command_number=k+1,attempt_id=attempts[k])
        if k:public=public and obs['revision']==actions[k-1]['next_observation']['revision']
    check('public_only_exact_contexts_and_delivery',public)
    check('qualified_stable_mass_acquisition',all(stable(e.get('quality')) and finite(e.get('mass_kg')) and e['mass_kg']>0 for e in events if e.get('outcome')=='mass'))
    custody=[];station='preparation';in_hand=False;lifted=False;custody_ok=True
    for e in events:
        if e.get('outcome')=='bilateral_grasp':
            custody_ok=custody_ok and not in_hand and len(e.get('finger_forces_N',[]))==2 and all(finite(v) and v>.01 for v in e['finger_forces_N']);in_hand=True;lifted=False
        elif e.get('outcome')=='lift_verified':custody_ok=custody_ok and in_hand and finite(e.get('measured_lift_m')) and e['measured_lift_m']>.07;lifted=True
        elif e.get('outcome')=='verified_deposit':
            custody_ok=custody_ok and in_hand and lifted and finite(e.get('error_m')) and 0<=e['error_m']<=.01 and finite(e.get('support_force_N')) and e['support_force_N']>.005
            station=e['station'];custody.append(station);in_hand=False;lifted=False
    check('actual_grasp_lift_release_custody',custody_ok and not in_hand and bool(custody) and custody[0]==network['transfer']['destination'])
    submitted=[e for e in events if e.get('outcome')=='assay_submitted'];assays=[e for e in events if e.get('outcome')=='assay'];refused=[e for e in events if e.get('outcome')=='spatial_result_refused']
    jobs=[e['job_id'] for e in submitted]
    check('unique_owned_jobs_and_exact_outcomes',len(jobs)==len(set(jobs)) and all(j.startswith(f'world-{i}-epoch-{epoch}-job-') for j in jobs)
        and Counter(jobs)==Counter(e['job_id'] for e in assays+refused))
    numeric=True
    for k,assay in enumerate(assays):
        job=next(e for e in submitted if e['job_id']==assay['job_id'])
        numeric=audit_job(physical,episode,job,assay,network,base,read,bind,lambda name,value:check(f'job-{k}-{name}',value),cameras_required=cameras_required) and numeric
    # Freshness is invalidated by an intervention or a new acquisition/assay,
    # while ordinary custody-preserving specimen transport retains prior readings.
    check('support_actuator_physical_effect_contract',audit_support(events)['passed'])
    mass=None;assay=None;revision=0;accepted=None;lineage=True
    for e in events:
        if invalidates_measurements(events,e) or e.get('outcome')=='loading_recovery_started':revision+=1;mass=assay=None
        elif e.get('action')=='weigh':mass=None
        elif e.get('action')=='assay':assay=None
        elif e.get('outcome')=='mass':mass=e;lineage=lineage and e['revision']==revision
        elif e.get('outcome')=='assay':assay=e
        elif e.get('outcome')=='result_accepted':
            lineage=lineage and accepted is None and mass is not None and assay is not None
            if mass is not None and assay is not None:lineage=lineage and e['revision']==revision and e['mass_kg']==mass['mass_kg'] and e['energy_J']==assay['result']['elastic_strain_energy_J']
            accepted=e
        elif e.get('outcome')=='operation_finished' and e.get('reason')=='current_mass_and_assay_required':lineage=lineage and e['status']=='refused' and (mass is None or assay is None)
    check('fresh_observation_and_acceptance_lineage',lineage)
    valid=None
    if accepted is not None:
        valid=bool(lineage and numeric and assay is not None and mass is not None and assay['result']['within_declared_domain']is True
            and abs(mass['mass_kg']/physical['specimens']['specimens'][i]['mass_kg']-1)<=.05)
    terminal=episode['terminal_evaluation'];complete=terminal['status']=='archived';peak=physical['peak_workstation_contact_N'][i]
    check('independent_scientific_score',terminal.get('scientifically_valid')is valid and episode.get('scientific_evaluation',{}).get('scientifically_valid')is valid)
    check('terminal_completion_and_archive_custody',terminal['world']==i and terminal['epoch']==epoch and terminal['operational_success']is complete and terminal['terminated']is complete and terminal['truncated']is (not complete)
        and episode['operations_completed']is complete and (accepted is not None and station==network['spatial_instrument']['archive_station'] if complete else accepted is None))
    if terminal['status']=='budget_exhausted':check('budget_exhaustion_is_not_success',len(commands)==physical['command_budget'] and terminal['termination_reason']=='command_budget')
    terminal_records=[r for r in trace['events']if r.get('terminal_evaluation')is not None]
    check('reward_matches_independent_science_and_actual_terminal_delivery',terminal['reward']==float(complete and valid is True and 0<=peak<=1)
        and len(terminal_records)==1 and terminal_records[0]['terminal_evaluation']==terminal
        and terminal_records[0].get('kind')in('action','program_abort','reset'))
    return dict(world=i,scientifically_valid=valid,operational_success=complete,checks=checks)


def audit_physical_profile(folder):
    folder=Path(folder).resolve();base=folder/'session/physical';inputs={};checks=[];results=[]
    def bind(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Evidence escaped its owned run')
        inputs[str(path.relative_to(folder))]=hashlib.sha256(path.read_bytes()).hexdigest();return inputs[str(path.relative_to(folder))]
    def read(path):bind(path);return json.loads(Path(path).read_text())
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    error=None
    try:
        root=read(folder/'qualification.json');owner=read(folder/'session/session.json');physical=read(base/'qualification.json');network=validate_room_network(read(base/'station-network.json'))
        check('actual_owned_native_gpu_workflow_completed',root['status']=='executed' and root['stage']=='workflow' and owner['status']=='completed' and owner['returncode']==0 and owner['shutdown']['stopped']is True
            and physical['status']=='evaluated' and physical['gpu_dynamics_enabled']is True and physical['all_episodes_terminal']is True and physical['process_provider']=='spatial')
        check('protocol_and_session_identity',physical['control_protocol_version']==2 and owner['session_id']==owner['health']['session_id']==physical['control_session_id'])
        for label,path,manifest in [('controller',folder,root['source_sha256']),('session',folder/'session',owner['source_sha256']),('native',base,physical['source_sha256'])]:
            check(label+'_executed_sources_preserved',source_snapshots_intact(path,manifest))
            for name in manifest:bind(path/name)
        for name,digest in owner['scene_input_sha256'].items():check('frozen_scene_'+name,bind(folder/'session'/name)==digest)
        check('actual_network_matches_frozen_input',bind(base/'station-network.json')==owner['scene_input_sha256']['frozen-station-network.json'])
        n=physical['num_envs'];episodes=physical['completed_episodes']
        networks=[network]*n
        if physical.get('world_bundle'):
            from .room_worlds import load_bundle
            from scripts.audit_room_world_scene import assess
            world_file=folder/'session/frozen-worlds/worlds.json';bundle=load_bundle(world_file,n);networks=bundle['networks']
            assignment=assess(base,world_file,scene_only=False)
            checks.extend(dict(name='heterogeneous-'+c['name'],passed=c['passed']) for c in assignment['checks'])
            for name,digest in assignment['input_sha256'].items():
                path=Path(__file__).resolve().parents[1]/name
                check('world_assignment_evidence_bound_'+str(path.relative_to(folder)),bind(path)==digest)
        check('exact_independent_world_set',n>0 and len(episodes)==n and physical['episodes_per_world']==1 and Counter((e['id'],e['epoch']) for e in episodes)==Counter((i,0) for i in range(n)))
        check('complete_contact_monitor_coverage',physical['contact_monitoring']['partners']==network['contact_partners'] and len(physical['contact_monitoring']['bodies'])==19)
        check('monitored_contact_bounds',len(physical['peak_workstation_contact_N'])==n and all(finite(v) and 0<=v<=1 for v in physical['peak_workstation_contact_N']))
        if physical.get('physical_cases')is not None:
            from .native_scientific_plan import validate_physical_cases
            validate_physical_cases(physical['physical_cases'],n)
            check('frozen_cases_are_actual_inputs',read(folder/'session/frozen-physical-cases.json')==physical['physical_cases']==read(base/'physical-cases.json'))
        for i,row in enumerate(network.get('spatial_architectures',[])):
            handling=read(base/f'architecture-world-{i}.json');mesh=build_mesh(handling['dimensions_m'],row['geometry']);mass=mesh['volume_m3']*row['solid_density_kg_m3']
            check(f'world-{i}-geometry_derived_mass_inertia',np.allclose(handling['dimensions_m'],physical['specimen_dynamics']['dimensions_m'],rtol=1e-7,atol=0)
                and physical['specimens']['specimens'][i]['id']==row['id'] and math.isclose(physical['specimens']['specimens'][i]['mass_kg'],mass,rel_tol=1e-6)
                and math.isclose(physical['specimen_dynamics']['body_mass_kg'][i],mass,rel_tol=1e-5)
                and np.allclose(physical['specimen_dynamics']['body_inertia_kg_m2'][i],np.asarray(mesh['inertia_per_kg_m2']).reshape(9)*mass,rtol=1e-5,atol=1e-12)
                and handling['mesh_sha256']==mesh['mesh_sha256'])
        for episode in episodes:
            i=episode['id'];check(f'world-{i}-unchanged_closed_journal',read(base/f'episodes/world-{i}-epoch-0.json')==episode)
            result=audit_episode(physical,episode,read(folder/f'session/client-world-{i}.json'),networks[i],base,read,bind,cameras_required='--cameras'in owner['command'])
            checks.extend(result.pop('checks'));results.append(result)
        check('separate_terminal_evaluations',sorted(read(base/'terminal-evaluations.json'),key=lambda e:e['world'])==sorted([e['terminal_evaluation'] for e in episodes],key=lambda e:e['world']))
        if (folder/'plan.json').exists():
            plan=read(folder/'plan.json');compile_room_plan(plan)
            check('every_world_executed_exact_submitted_plan',root['plan_sha256']==bind(folder/'plan.json') and physical['command_budget']==len(plan['commands']) and all(e['requested_commands']==plan['commands'] for e in episodes))
        counts={key:sum(r['scientifically_valid']is value for r in results) for key,value in [('scientific_valid_episodes',True),('scientific_invalid_episodes',False),('scientific_unscored_episodes',None)]}
        check('reported_scientific_counts',all(physical[k]==v for k,v in counts.items()))
    except (OSError,KeyError,ValueError,TypeError,IndexError,StopIteration) as exc:error=repr(exc);check('complete_readable_evidence',False);counts={}
    integrity=bool(checks) and all(c['passed'] for c in checks)
    status='failed' if not integrity else 'qualified_with_truncations' if counts.get('scientific_unscored_episodes') else 'invalid_science' if counts.get('scientific_invalid_episodes') else 'passed'
    return dict(status=status,execution_integrity_passed=integrity,checks=checks,**counts,error=error,input_sha256=inputs,scope=__doc__)



def audit_run(folder):
    folder=Path(folder).resolve();result=audit_physical_profile(folder);checks=result['checks'];inputs=result['input_sha256']
    def bind(path):
        path=Path(path).resolve()
        if not path.is_relative_to(folder):raise ValueError('Program audit evidence escaped its run')
        raw=path.read_bytes();inputs[str(path.relative_to(folder))]=hashlib.sha256(raw).hexdigest();return raw
    def read(path):return json.loads(bind(path))
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    try:
        root=read(folder/'qualification.json');program=read(folder/'program.json');physical=read(folder/'session/physical/qualification.json')
        validate_program(program)
        check('explicit_program_origin_and_no_success_upgrade',root['program_origin']in('reference','model_authored')
            and root['controller']==('reference_program'if root['program_origin']=='reference'else'model_authored_program')
            and root['physical_qualification']is False and root['scientific_validity_claimed']is False
            and root['comparative_rehearsal_benefit_established']is False
            and root['program_sha256']==hashlib.sha256(bind(folder/'program.json')).hexdigest()
            and physical['command_budget']==program['max_commands'])
        interpreter=root['source_sha256']['scientific_program.py']
        for episode in physical['completed_episodes']:
            world=episode['id'];journal=read(folder/f'program-world-{world}.json');trace=read(folder/f'session/client-world-{world}.json')
            check(f'world_{world}_exact_executed_interpreter',journal['source_sha256']==interpreter
                and hashlib.sha256(bind(folder/f'program-world-{world}.source.py')).hexdigest()==interpreter)
            causal=audit_trace(program,journal,trace,episode['terminal_evaluation'],require_native_abort=True)
            checks.extend(dict(name=f'world_{world}_'+c['name'],passed=c['passed'])for c in causal['checks'])
            check(f'world_{world}_complete_causal_program_trace',causal['causal_integrity_passed'])
        check('each_world_has_one_independent_program_journal',len(physical['completed_episodes'])==root['num_worlds']
            and root['episodes_per_world']==physical['episodes_per_world']==1)
    except (OSError,ValueError,KeyError,TypeError,IndexError)as exc:
        result['error']=repr(exc);check('complete_program_execution_evidence',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    result.update(execution_integrity_passed=passed,physical_execution_qualified=passed,
        scientific_success_qualified=passed and result.get('scientific_invalid_episodes',1)==0 and result.get('scientific_unscored_episodes',1)==0,
        comparative_rehearsal_benefit_established=False,empirically_validated=False,scope=__doc__)
    result['status']='failed'if not passed else'qualified_with_truncations'if result.get('scientific_unscored_episodes')else'invalid_science'if result.get('scientific_invalid_episodes')else'passed'
    result['audit_source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    return result
