"""Independent execution and scientific scoring of multi-episode native sessions.

Truncation is a valid environment transition, not a successful experiment. These
checks audit actual requests, public contexts, physical custody, job epochs and
terminal rewards without prescribing the controller's diagnostic sequence.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from .native_control_audit import contains_private_fields, source_snapshots_intact
from .native_numeric_audit import result_matches
from .native_scientific_plan import compile_plan, public_rehearsal_evidence,validate_physical_cases
from .native_specimens import true_mass,cuboid_inertia,validate_specimens,DIMENSIONS_M
from .native_recorded_audit import record_matches
from .native_placement import validate_placement_cases
from .native_placement_audit import audit_placement
from .native_support_audit import invalidates_measurements,audit_support


def audit_episode(physical,episode,trace,physical_folder=None):
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    i=episode['id'];epoch=episode['epoch'];prefix=f'world_{i}_epoch_{epoch}_'
    events=episode.get('events',[]);plan=episode.get('requested_commands',[])
    check(prefix+'support_actuator_physical_effect_contract',audit_support(events)['passed'])
    actions=[r for r in trace.get('events',[]) if r.get('kind')=='action' and r.get('epoch')==epoch]
    gates=[k for k,e in enumerate(events) if e.get('action')=='await_scientific_action']
    operations=[e for e in events if e.get('command',{}).get('requested_action')]
    completed=[e for e in events if e.get('outcome')=='operation_finished']
    check(prefix+'attempt_budget',0<len(plan)<=physical.get('command_budget',0))
    syntax=True
    for command in plan:
        try:compile_plan(dict(schema_version='native-scientific-plan-1',commands=[command] if command.get('action')=='accept_result' else [command,dict(action='accept_result')]))
        except (ValueError,TypeError,AttributeError):syntax=False
    check(prefix+'syntax_without_prescribed_recovery',syntax)
    check(prefix+'exact_requested_operations',[e['command']['requested_action'] for e in operations]==plan and [r.get('command') for r in actions]==plan)
    check(prefix+'one_result_for_every_attempt',len(completed)==len(plan) and
        [e.get('attempt_id') for e in completed]==[f'world-{i}-epoch-{epoch}-command-{k+1}' for k in range(len(plan))] and
        [e['command'].get('attempt_id') for e in operations]==[e['attempt_id'] for e in completed])
    def finite(value):return type(value) in (int,float) and math.isfinite(value)
    def stable(quality):
        return (isinstance(quality,dict) and quality.get('robot_clear') is True and
            finite(quality.get('finger_force_N')) and 0<=quality['finger_force_N']<=.001 and
            finite(quality.get('observed_linear_speed_m_s')) and 0<=quality['observed_linear_speed_m_s']<=.001 and
            finite(quality.get('force_span_fraction')) and 0<=quality['force_span_fraction']<=.02 and
            quality.get('max_force_span_fraction')==.02 and quality.get('motion_speed_limit_m_s')==.001 and
            quality.get('required_stable_samples')==15 and quality.get('stable_samples',0)>=15 and quality.get('sampling_hz')==30)
    check(prefix+'every_released_mass_has_qualified_acquisition',all(stable(e.get('quality')) for e in events if e.get('outcome')=='mass'))
    public=len(actions)==len(plan) and len(gates)>=len(plan)
    for k,row in enumerate(actions):
        if k>=len(gates):public=False;break
        obs=row.get('observation',{});response=row.get('response',{})
        expected=public_rehearsal_evidence(dict(control_protocol_version=2,worlds=[dict(id=i,events=events[:gates[k]+1])]))['worlds'][0]['observations']
        public=public and set(obs)=={'id','revision','status','observations','commands'} and obs.get('id')==i and obs.get('status')=='awaiting_action' and obs.get('observations')==expected and obs.get('commands')==plan[:k]
        public=public and response.get('world')==i and response.get('epoch')==epoch and response.get('accepted_revision')==obs.get('revision') and response.get('command_number')==k+1 and response.get('attempt_id')==f'world-{i}-epoch-{epoch}-command-{k+1}'
        public=public and row.get('status')=='completed' and not contains_private_fields(obs)
        if k:public=public and obs.get('revision')==actions[k-1]['next_observation']['revision']
    check(prefix+'public_only_exact_contexts_and_delivery',public)
    mass=None;assay=None;revision=0;accepted=None;numeric=True;lineage=True;refusals=True;jobs=[];requested_force=None;loading=None;loaded=True
    for e in events:
        if invalidates_measurements(events,e):revision+=1;mass=assay=None
        elif e.get('outcome')=='loading_recovery_started':
            revision+=1;mass=assay=None;lineage=lineage and e.get('revision')==revision
        elif e.get('action')=='weigh':mass=None
        elif e.get('action')=='assay':assay=None;requested_force=e['command'].get('force_N')
        elif e.get('outcome')=='mass':
            mass=e
            lineage=lineage and e.get('revision')==revision and type(e.get('mass_kg')) in (float,int) and math.isfinite(e['mass_kg']) and e['mass_kg']>0
        elif e.get('outcome')=='assay_submitted':
            jobs.append(e.get('job_id'))
            if physical.get('process_provider')=='recorded_compression':
                body=physical['specimens']['specimens'][i]
                numeric=numeric and e.get('parameters')==dict(specimen_id=body['id'],compression=body['compression'])
            else:numeric=numeric and e.get('parameters',{}).get('force_N')==requested_force
            if physical.get('session_evidence_version',1)>=2:
                loaded=loaded and loading is not None and loading.get('step')==e.get('step')
                if loading is not None:
                    loaded=loaded and all(finite(loading.get(k)) for k in ('position_error_m','finger_contact_N','pan_contact_N','total_support_contact_N'))
                    loaded=loaded and 0<=loading.get('position_error_m',1)<=.01 and 0<=loading.get('finger_contact_N',1)<=.001 and loading.get('pan_contact_N',0)>=.005 and loading.get('total_support_contact_N',0)>=(.005 if physical.get('specimens') is not None else .04)
                loading=None
        elif e.get('outcome')=='assay_loading_observation':loading=e
        elif e.get('outcome')=='assay':
            assay=e
            if physical.get('process_provider')=='recorded_compression':
                body=physical['specimens']['specimens'][i]
                matched=physical_folder is not None and record_matches(dict(specimen_id=body['id'],compression=body['compression']),e.get('result',{}),physical_folder) and math.isclose(body['mass_kg'],e.get('result',{}).get('recorded_mass_kg',0),rel_tol=1e-10,abs_tol=1e-12)
            else:matched=result_matches(physical.get('process_provider','linear'),requested_force,e.get('result',{}),require_valid_domain=False)
            numeric=numeric and e.get('job_id') in jobs and matched
        elif e.get('outcome')=='operation_finished' and e.get('reason')=='current_mass_and_assay_required':
            refusals=refusals and e.get('status')=='refused' and (mass is None or assay is None)
        elif e.get('outcome')=='operation_finished' and e.get('reason')=='force_outside_provider_range':
            refusals=refusals and e.get('status')=='refused' and physical.get('process_provider')=='hyperelastic' and requested_force is not None and requested_force < -3.5*(4e5*(.035*.03))
        elif e.get('outcome')=='result_accepted':
            lineage=lineage and mass is not None and assay is not None and accepted is None
            if mass is not None and assay is not None:
                result=assay['result'];energy=result.get('author_reported_toughness_J') if physical.get('process_provider')=='recorded_compression' else result.get('elastic_strain_energy_J')
                lineage=lineage and e.get('mass_kg')==mass['mass_kg'] and e.get('revision')==revision and e.get('energy_J')==energy
            accepted=e
    check(prefix+'numerical_job_load_and_result',numeric)
    if physical.get('session_evidence_version',1)>=2:check(prefix+'every_job_has_actual_loaded_released_custody',loaded)
    check(prefix+'fresh_measurement_lineage_and_refusals',lineage and refusals)
    check(prefix+'instrument_job_epoch_ownership',len(jobs)==len(set(jobs)) and all(isinstance(j,str) and j.startswith(f'world-{i}-epoch-{epoch}-job-') for j in jobs))
    valid=None
    if accepted is not None:
        result=assay.get('result',{}) if assay else {}
        domain=result.get('source_integrity_verified') is True if physical.get('process_provider')=='recorded_compression' else result.get('within_declared_domain',result.get('within_declared_small_strain_domain')) is True
        valid=bool(lineage and numeric and domain and mass is not None and abs(mass['mass_kg']/true_mass(physical,i)-1)<=.05)
    terminal=episode.get('terminal_evaluation',{});status=terminal.get('status');complete=status in ('archived','science_completed')
    check(prefix+'independent_scientific_score',terminal.get('scientifically_valid') is valid and episode.get('scientific_evaluation',{}).get('scientifically_valid') is valid)
    check(prefix+'terminal_semantics',terminal.get('world')==i and terminal.get('epoch')==epoch and terminal.get('operational_success') is complete and terminal.get('terminated') is complete and terminal.get('truncated') is (not complete) and episode.get('operations_completed') is complete)
    check(prefix+'terminal_boundary_evidence',any(e.get('outcome')==(physical['requested_stage']+'_complete' if complete else 'episode_truncated' if status=='budget_exhausted' else 'episode_aborted') for e in events) and (accepted is not None if complete else accepted is None))
    if status=='budget_exhausted':check(prefix+'budget_truncation_not_automatic_acceptance',len(plan)==physical['command_budget'] and terminal.get('termination_reason')=='command_budget')
    if physical.get('requested_stage')=='workflow':
        grasps=[e for e in events if e.get('outcome')=='bilateral_grasp'];lifts=[e for e in events if e.get('outcome')=='lift_verified'];deposits=[e for e in events if e.get('outcome')=='verified_deposit']
        handoffs=2 if complete else 1
        expected=handoffs+sum(e.get('outcome')=='loading_recovery_completed' for e in events)
        expected_stations={'measurement','archive'} if complete else {'measurement'}
        if physical.get('placement_cases') is not None and not complete and not any(e.get('station')=='measurement' for e in deposits):expected_stations=set()
        check(prefix+'physical_custody_and_handoffs',len(grasps)==expected and len(lifts)==expected and all(len(e.get('finger_forces_N',[]))==2 and min(e['finger_forces_N'])>.01 for e in grasps) and all(e.get('measured_lift_m',0)>.07 for e in lifts) and {e.get('station') for e in deposits}==expected_stations and all(e.get('error_m',1)<=.01 and e.get('support_force_N',0)>=(.005 if physical.get('specimens') is not None else .04) for e in deposits) and sum(e.get('outcome')=='docked' for e in events)>=handoffs)
    if physical.get('placement_cases') is not None or any(e.get('action')=='recenter' for e in events):checks.extend(audit_placement(physical,episode,physical_folder))
    if physical.get('specimens') is not None:
        body=physical['specimens']['specimens'][i];seen=[e for e in events if e.get('outcome')=='specimen_dynamics_observation']
        check(prefix+'actual_specimen_mass_and_inertia',len(seen)==1 and seen[0].get('specimen_id')==body['id'] and abs(seen[0].get('mass_kg',0)/body['mass_kg']-1)<1e-5 and len(seen[0].get('inertia_kg_m2',[]))==9 and all(math.isclose(a,b,rel_tol=1e-5,abs_tol=1e-14) for a,b in zip(seen[0]['inertia_kg_m2'],cuboid_inertia(body['mass_kg']))))
    peak=physical.get('peak_workstation_contact_N',[float('inf')]*physical.get('num_envs',0))[i]
    reward=float(complete and valid is True and 0<=peak<=1.)
    check(prefix+'terminal_reward_independently_recomputed',terminal.get('reward')==reward and bool(actions) and actions[-1].get('terminal_evaluation')==terminal)
    return dict(world=i,epoch=epoch,scientifically_valid=valid,operational_success=complete,reward=reward,checks=checks)


def audit_run(folder):
    folder=Path(folder).resolve();session=folder/'session';physical_folder=session/'physical'
    root=json.loads((folder/'qualification.json').read_text());owned=json.loads((session/'session.json').read_text());physical=json.loads((physical_folder/'qualification.json').read_text())
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    check('native_gpu_session_completed',root.get('status')=='executed' and owned.get('status')=='completed' and owned.get('returncode')==0 and owned.get('shutdown',{}).get('stopped') is True and physical.get('status')=='evaluated' and physical.get('gpu_dynamics_enabled') is True and physical.get('all_episodes_terminal') is True)
    check('protocol_and_owner_identity',physical.get('control_protocol_version')==2 and owned.get('health',{}).get('session_id')==owned.get('session_id')==physical.get('control_session_id'))
    for name,path,manifest in (('coordinator',folder,root.get('source_sha256',{})),('session',session,owned.get('source_sha256',{})),('native',physical_folder,physical.get('source_sha256',{}))):
        check(name+'_executed_source_snapshots_intact',source_snapshots_intact(path,manifest))
    n=physical.get('num_envs',0);cap=physical.get('episodes_per_world',0);episodes=physical.get('completed_episodes',[])
    check('exact_independent_episode_set',n>0 and cap>0 and len(episodes)==n*cap and Counter((e.get('id'),e.get('epoch')) for e in episodes)==Counter((i,k) for i in range(n) for k in range(cap)))
    peaks=physical.get('peak_workstation_contact_N',[])
    check('monitored_contact_bounds',len(peaks)==n and all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=1 for v in peaks))
    traces={i:json.loads((session/f'client-world-{i}.json').read_text()) for i in range(n)}
    results=[]
    for episode in episodes:
        i=episode['id'];epoch=episode['epoch'];result=audit_episode(physical,episode,traces[i],physical_folder);checks.extend(result.pop('checks'));results.append(result)
        check(f'world_{i}_epoch_{epoch}_closed_journal_unchanged',json.loads((physical_folder/f'episodes/world-{i}-epoch-{epoch}.json').read_text())==episode)
    resets=physical.get('episode_resets',[])
    check('exact_per_world_reset_set',Counter((r.get('world'),r.get('epoch')) for r in resets)==Counter((i,k) for i in range(n) for k in range(1,cap)))
    check('reset_preserves_other_worlds',all(r.get('terminal_boundary') is True and r.get('immediate_other_state_unchanged') is True and set(r.get('other_worlds',[]))==set(range(n))-{r.get('world')} for r in resets))
    if root.get('profile')=='reset':check('reset_while_another_world_active',any(r.get('other_worlds_active') for r in resets))
    terminal=json.loads((physical_folder/'terminal-evaluations.json').read_text())
    check('separate_terminal_evaluations_match',sorted(terminal,key=lambda e:(e['world'],e['epoch']))==sorted([e['terminal_evaluation'] for e in episodes],key=lambda e:(e['world'],e['epoch'])))
    counts=dict(scientific_valid_episodes=sum(r['scientifically_valid'] is True for r in results),scientific_invalid_episodes=sum(r['scientifically_valid'] is False for r in results),scientific_unscored_episodes=sum(r['scientifically_valid'] is None for r in results))
    check('reported_episode_counts',all(physical.get(k)==v for k,v in counts.items()))
    if root.get('profile') in ('budget','reset'):check('deliberately_bad_policy_remains_unscored',next((r for r in results if r['world']==0 and r['epoch']==0),{}).get('scientifically_valid') is None)
    if root.get('profile')=='refusal':check('early_accept_really_refused',any(e.get('outcome')=='operation_finished' and e.get('status')=='refused' for w in episodes for e in w['events']))
    if root.get('profile')=='provider-refusal':check('out_of_range_load_really_refused_without_aborting_siblings',any(e.get('outcome')=='operation_finished' and e.get('reason')=='force_outside_provider_range' for w in episodes for e in w['events']) and counts['scientific_valid_episodes']==n*cap)
    if root.get('profile')=='support-endpoint':
        check('absolute_endpoint_and_no_effect_in_every_reset_episode',cap==2 and counts['scientific_valid_episodes']==n*cap and all(
            sum(e.get('outcome')=='support_withdrawal_started' for e in w['events'])==1 and
            sum(e.get('outcome')=='support_withdrawal_no_effect' for e in w['events'])==1 and
            any(e.get('outcome')=='operation_finished' and e.get('status')=='no_effect' and e.get('reason')=='support_already_parked' for e in w['events']) for w in episodes))
        check('no_effect_never_fabricates_missing_measurements',all(any(e.get('outcome')=='operation_finished' and e.get('status')=='refused' and e.get('reason')=='current_mass_and_assay_required' for e in w['events']) for w in episodes if w['id']%2))
    if root.get('interface')=='arena-policy':
        expected_sources={'native_scientific_policy.py','upstream_policy_base.py','native_gym.py'}
        check('arena_policy_and_gym_sources_frozen',expected_sources<=set(root.get('source_sha256',{})))
        codes=[dict(action='weigh'),dict(action='inspect_support'),dict(action='withdraw_support'),
            *[dict(action='elastic_test',force_N=force) for force in (-30.,-100.,-1000.,-10000.,-50000.)],dict(action='accept_result')]
        for controller in root.get('controllers',[]):
            i=controller.get('world');actions=[]
            for row in traces.get(i,{}).get('events',[]):
                if row.get('kind')!='action':continue
                if i==0 and row.get('epoch')==0 and root.get('profile') in ('budget','reset'):continue
                if i==0 and root.get('profile')=='refusal' and not actions and row['command']==dict(action='accept_result'):continue
                if i==0 and root.get('profile')=='provider-refusal' and not actions and row['command']==dict(action='elastic_test',force_N=-50000.):continue
                actions.append(row.get('command'))
            recorded=controller.get('arena_policy_actions')
            check(f'world_{i}_upstream_policy_actions_really_delivered',controller.get('gym_observation_spaces_checked') is True and isinstance(recorded,list) and all(type(code)is int and 0<=code<len(codes) for code in recorded) and [codes[code] for code in recorded]==actions and len(controller.get('arena_policy_resets',[]))==cap)
    files=[folder/'qualification.json',session/'session.json',physical_folder/'qualification.json',physical_folder/'terminal-evaluations.json',*session.glob('client-world-*.json'),*physical_folder.glob('episodes/*.json')]
    for name in ('station-network.json','backend-config.json','trajectory.jsonl','progress.json','public-control-final.json','public-observations.json'):
        if (physical_folder/name).is_file():files.append(physical_folder/name)
    files.extend(physical_folder.glob('world-*/*.png'))
    files.extend(physical_folder.glob('recorded-curves/*.json'))
    if physical.get('placement_cases') is not None:
        data=physical['placement_cases'];validate_placement_cases(data,n)
        placement_files=[session/'frozen-placement-cases.json',physical_folder/'placement-cases.json']
        check('frozen_placement_cases_are_actual_inputs',all(json.loads(p.read_text())==data for p in placement_files))
        files.extend(placement_files)
    if physical.get('specimens') is not None:
        data=physical['specimens'];validate_specimens(data,n)
        specimen_files=[session/'frozen-specimens.json',physical_folder/'specimens.json']
        check('explicit_specimens_are_the_actual_inputs',all(json.loads(p.read_text())==data for p in specimen_files))
        dynamics=physical.get('specimen_dynamics',{})
        masses=dynamics.get('body_mass_kg',[]);inertias=dynamics.get('body_inertia_kg_m2',[])
        check('physical_specimen_loading_range_and_dimensions',physical.get('minimum_loaded_contact_N')==.005 and dynamics.get('dimensions_m')==list(DIMENSIONS_M)
            and len(masses)==len(inertias)==n and all(math.isclose(masses[i],row['mass_kg'],rel_tol=1e-5) and len(inertias[i])==9 and all(math.isclose(a,b,rel_tol=1e-5,abs_tol=1e-14) for a,b in zip(inertias[i],cuboid_inertia(row['mass_kg']))) for i,row in enumerate(data['specimens'])))
        files.extend(specimen_files)
    if physical.get('session_evidence_version',1)>=3:
        samples=[json.loads(line) for line in (physical_folder/'trajectory.jsonl').read_text().splitlines() if line.strip()]
        for episode in episodes:
            i=episode['id'];epoch=episode['epoch'];end=max(e['step'] for e in episode['events'])
            matching=[row for row in samples if row.get('boundary')==dict(kind='episode_end',world=i,epoch=epoch) and row.get('steps')==end]
            check(f'world_{i}_epoch_{epoch}_terminal_pose_recorded',len(matching)==1 and any(w.get('id')==i and w.get('epoch')==epoch and w.get('done') is True and w.get('operations_completed') is episode['operations_completed'] for w in matching[0]['worlds']))
        for reset in resets:
            i=reset['world'];epoch=reset['epoch']
            matching=[row for row in samples if row.get('boundary')==dict(kind='episode_reset',world=i,epoch=epoch) and reset['step']<row.get('steps',-1)<=reset['step']+8]
            check(f'world_{i}_epoch_{epoch}_reset_pose_recorded_after_physics',len(matching)==1 and any(w.get('id')==i and w.get('epoch')==epoch and w.get('done') is False for w in matching[0]['worlds']))
    if physical.get('physical_cases') is not None:
        case_files=[session/'frozen-physical-cases.json',physical_folder/'physical-cases.json'];valid_cases=True
        try:
            validate_physical_cases(physical['physical_cases'],n)
            valid_cases=all(json.loads(file.read_text())==physical['physical_cases'] for file in case_files)
        except (OSError,ValueError,KeyError):valid_cases=False
        check('frozen_physical_cases_are_the_actual_executed_inputs',valid_cases)
        files.extend(file for file in case_files if file.is_file())
    if root.get('controller')=='local_model':
        from .native_agent import command_menu,public_messages
        from .model_choice import parse_model_choice,selected_command
        runtime=json.loads((folder/'model/runtime.json').read_text());expected_calls=[]
        check('pinned_local_model_owned_and_stopped',runtime.get('model')==root.get('model') and runtime.get('revision')==root.get('model_revision') and runtime.get('status')=='stopped' and runtime.get('allocated_bytes',0)>0 and runtime.get('gpu_lease',{}).get('inherited') is True and root.get('owned_model_shutdown',{}).get('stopped') is True)
        for name,key in (('source.py','source_sha256'),('gpu_lease.py','gpu_lease_source_sha256'),('choice_reasoning.py','reasoning_helper_sha256')):
            source=folder/'model'/name
            check('local_model_'+name+'_intact',source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==runtime.get(key))
            files.append(source)
        for episode in episodes:
            i=episode['id'];epoch=episode['epoch'];file=folder/f'agent-world-{i}-epoch-{epoch}.json'
            agent=json.loads(file.read_text());files.append(file);decisions=agent.get('decisions',[])
            actions=[r for r in traces[i]['events'] if r.get('kind')=='action' and r.get('epoch')==epoch]
            check(f'world_{i}_epoch_{epoch}_actual_model_choices',len(decisions)==len(actions)>0 and all(d.get('status')=='selected' and d.get('observation')==r.get('observation') and d.get('command')==r.get('command') for d,r in zip(decisions,actions)))
            history=[];prompts=True;grammar=True
            for decision in decisions:
                obs=decision['observation'];menu=command_menu(i,obs['revision']);messages=public_messages(obs,menu,history)
                calls=decision.get('calls',[]);explain=agent.get('public_explanation_call') is True
                prompts=prompts and decision.get('choices')==menu and len(calls)==(2 if explain else 1)
                if explain and calls:
                    expected=messages+[dict(role='user',content='In at most two sentences, state what the current evidence means for trusting the result and the next operation you propose. This is a public decision explanation, not an execution command.')]
                    prompts=prompts and calls[0].get('messages')==expected and decision.get('explanation')==calls[0].get('inference',{}).get('text')
                    messages+=[dict(role='assistant',content=decision.get('explanation'))]
                messages+=[dict(role='user',content='Select one operation from the numbered choices above. Return only {"choice": <integer>}. Your actual selected operation will be executed; no automatic correction is added.')]
                if not calls:grammar=False;continue
                prompts=prompts and calls[-1].get('messages')==messages and calls[-1].get('request_settings',{}).get('allowed_outputs')==[json.dumps(dict(choice=k)) for k in range(len(menu))]
                try:grammar=grammar and selected_command(parse_model_choice(calls[-1]['inference']['text'],range(len(menu))),menu)==decision.get('command')
                except (ValueError,KeyError):grammar=False
                for call in calls:
                    result=call.get('inference',{});expected_calls.append((result.get('text'),result.get('input_tokens'),result.get('output_tokens')))
                history.append(dict(command=decision.get('command'),explanation=decision.get('explanation')))
            check(f'world_{i}_epoch_{epoch}_public_prompts_and_unmasked_menu',prompts and grammar and not contains_private_fields([d.get('observation') for d in decisions]))
        served=[json.loads(line) for line in (folder/'model/calls.jsonl').read_text().splitlines() if line.strip()]
        actual=[(r.get('response'),r.get('usage',{}).get('prompt_tokens'),r.get('usage',{}).get('completion_tokens')) for r in served]
        check('all_actual_local_service_responses_and_usage_match',bool(expected_calls) and Counter(actual)==Counter(expected_calls))
        files.extend(folder/'model'/name for name in ('calls.jsonl','runtime.json'))
    for path,manifest in ((folder,root.get('source_sha256',{})),(session,owned.get('source_sha256',{})),(physical_folder,physical.get('source_sha256',{}))):files.extend(path/name for name in manifest)
    passed=all(c['passed'] for c in checks)
    return dict(schema_version='native-session-audit-1',status='qualified_with_truncations' if passed and counts['scientific_unscored_episodes'] else 'invalid_science' if passed and counts['scientific_invalid_episodes'] else 'passed' if passed else 'failed',execution_integrity_passed=passed,scope=__doc__,**counts,checks=checks,episodes=results,input_sha256={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_run(folder);root=Path(__file__).resolve().parents[1]
    sources=[Path(__file__),*(root/'labenv'/name for name in ('native_numeric_audit.py','native_scientific_plan.py','native_support_audit.py','native_control_audit.py','native_experiment_audit.py','native_agent.py','model_choice.py','native_specimens.py','native_recorded_audit.py','native_placement.py','native_placement_audit.py')),root/'scripts/recorded_materials.py']
    directory=folder/'session-auditor';directory.mkdir(exist_ok=True)
    for source in sources:
        file=directory/source.name;file.write_bytes(source.read_bytes())
        result['input_sha256'][str(file.relative_to(folder))]=hashlib.sha256(file.read_bytes()).hexdigest()
    (folder/'session-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result
