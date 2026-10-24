"""Independent terminal evidence for model-selected rehearsal and final transfer.

Physical execution, final scientific success, revision after inspecting evidence
and comparative rehearsal benefit are separate. This audit never establishes the
latter from one campaign or upgrades a changed program to a correct diagnosis.
"""
import hashlib
import json
from pathlib import Path

from .program_rehearsal_prefix_audit import audit as audit_prefix
from .scientific_program_physical_audit import audit_run as audit_physical
from .room_scientific import public_room_evidence


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def link_phases(campaign,agent,prefix,records):
    """Cross-phase acceptance rules; independent reviewers supply the records."""
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    check('agent_explicitly_finalized',agent.get('status')=='finalized'and prefix.get('execution_integrity_passed')is True and prefix.get('finalization_requested')is True)
    check('unchanged_final_graph',digest(agent['final_program'])==agent['final_program_sha256']==campaign['final_program_sha256'])
    rehearsals=agent['rehearsals'];names=[f'rehearsal-{i:03d}'for i in range(len(rehearsals))]+['final-execution']
    check('all_and_only_requested_physical_phases',[p['name']for p in campaign['phases']]==names==list(records))
    check('rehearsals_independently_reconstructed',prefix.get('completed_rehearsals_verified')==names[:-1]and len(rehearsals)<=2)
    expected_programs=[r['program_sha256']for r in rehearsals]+[agent['final_program_sha256']]
    for i,name in enumerate(names):
        phase=campaign['phases'][i];record=records[name]
        check(name+'_role_program_and_completion',phase['name']==name and phase['role']==('evaluation'if name=='final-execution'else'development_rehearsal')
            and phase['status']=='completed'and phase['physical_execution_qualified']is True
            and phase['program_sha256']==expected_programs[i]==digest(record['program']))
        a=record['assessment'];body=record['physical']
        check(name+'_four_terminal_native_worlds',a.get('execution_integrity_passed')is True and body.get('all_episodes_terminal')is True and body.get('num_envs')==4
            and body.get('episodes_per_world')==1 and len(body.get('completed_episodes',[]))==4
            and sorted(e['id']for e in body['completed_episodes'])==list(range(4)))
        check(name+'_counts_and_simulation_cost',all(phase[k]==a[k]for k in('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes'))
            and sum(a[k]for k in('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes'))==4
            and type(body['steps'])is int and body['steps']>0 and phase['physics_steps']==body['steps'])
    inspected=[i for i,row in enumerate(agent['decisions'])if row.get('public_result',{}).get('status')=='public_record_read']
    revisions=[i for i,row in enumerate(agent['decisions'])if row.get('public_result',{}).get('status')=='replaced']
    final=records['final-execution']['assessment'];valid=final['scientific_valid_episodes'];invalid=final['scientific_invalid_episodes'];unscored=final['scientific_unscored_episodes']
    physical=bool(checks)and all(r['passed']for r in checks)
    return dict(checks=checks,execution_integrity_passed=physical,fresh_rehearsals_qualified=physical and bool(rehearsals),
        final_transfer_qualified=physical,scientific_success_qualified=physical and valid==4 and invalid==unscored==0,
        record_inspection_preceded_revision=any(a<b for a in inspected for b in revisions),
        program_changed=agent['final_program']!=agent['initial_program'],final_scientific_valid=valid,final_scientific_invalid=invalid,final_scientific_unscored=unscored,
        shared_physics_steps=sum(r['physical']['steps']for r in records.values()),
        comparative_rehearsal_benefit_established=False,mechanistic_diagnosis_qualified=False,empirically_validated=False)


def audit(folder,root,prefix_folder,owner_folder):
    folder=Path(folder).resolve();root=Path(root).resolve();prefix_folder=Path(prefix_folder).resolve();owner_folder=Path(owner_folder).resolve()
    checks=[];inputs={};error=None;linked={};phases={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(path,raw=False):
        path=Path(path).resolve()
        if not path.is_relative_to(root/'reports'):raise ValueError('Owned report evidence required')
        data=path.read_bytes();inputs[str(path.relative_to(root))]=hashlib.sha256(data).hexdigest();return data if raw else json.loads(data)
    try:
        campaign=read(folder/'campaign.json');agent=read(folder/'agent.json')
        owner=read(owner_folder/'command/owner.json');launch=read(owner_folder/'launch.json')
        check('terminal_owned_campaign_without_signal_or_exit_failure',campaign['status']=='completed'and owner['status']=='exited'and owner['returncode']==0 and owner['stopped']is True
            and owner.get('termination_signal')is None and not owner.get('interruption_signal')and owner['owned_pid']==campaign['coordinator_pid']
            and launch['jobs'][0]['pid']==owner['coordinator_pid']and type(owner['owned_start_ticks'])is int
            and owner['command'][-2:]==['--output',str(folder)])
        check('bounded_claims_and_separate_evaluation',campaign['physical_phases_qualified']is True and campaign['physical_qualification']is False
            and campaign['empirically_validated']is False and campaign['comparative_rehearsal_benefit_established']is False
            and campaign['evaluation_cases_passed_to_model']is False and campaign['scientific_scores_passed_to_model']is False
            and campaign['evaluation_finished_after_agent_finalization']is True)
        for name,sha in campaign['source_sha256'].items():
            path=(root/name).resolve()
            if not path.is_relative_to(root):raise ValueError('Owned application source required')
            actual=hashlib.sha256(path.read_bytes()).hexdigest();inputs[name]=actual
            check('source_'+name,actual==sha==hashlib.sha256(read(folder/'sources'/name,True)).hexdigest())
        for name,sha in campaign['frozen_input_sha256'].items():check('frozen_'+name,hashlib.sha256(read(folder/name,True)).hexdigest()==sha)
        snapshot=read(prefix_folder/'snapshot.json');check('final_prefix_belongs_to_same_campaign',snapshot['parent_campaign']==str(folder.relative_to(root)))
        captured=read(prefix_folder/'campaign.json')
        check('terminal_manifests_match_live_captured_admission',all(campaign[k]==captured[k]for k in('source_sha256','frozen_input_sha256','model','model_revision','started_utc','coordinator_pid')))
        prefix=audit_prefix(prefix_folder,root);saved=read(prefix_folder/'qualification.json')
        check('final_actual_model_prefix_recomputes',prefix==saved and prefix['execution_integrity_passed']is True)
        check('terminal_agent_is_exact_pre_evaluation_agent',read(prefix_folder/'agent.json')==agent)
        check('no_extra_post_finalization_model_call',read(prefix_folder/'model-wire/calls.jsonl',True)==read(folder/'model-wire/calls.jsonl',True))
        check('final_graph_is_the_model_finalization',read(folder/'final-program.json')==agent['final_program'])
        check('reported_rehearsal_and_revision_counts_are_reconstructed',campaign['rehearsals_requested']==len(agent['rehearsals'])and campaign['program_changed']==(agent['final_program']!=agent['initial_program']))
        for phase in campaign['phases']:
            name=phase['name']
            if name!='final-execution'and not(name.startswith('rehearsal-')and name[10:].isdigit()and len(name)==13):raise ValueError('Known physical phase required')
            path=folder/name;program=read(path/'program.json');body=read(path/'session/physical/qualification.json');physical=audit_physical(path)
            check(name+'_independent_assessment_recomputes',physical==read(path/'program-audit.json'))
            expected_cases=folder/'frozen/cases'/('evaluation.json'if name=='final-execution'else agent['rehearsals'][int(name[-3:])]['profile']+'.json')
            check(name+'_exact_frozen_cases',phase['cases_sha256']==hashlib.sha256(read(expected_cases,True)).hexdigest()
                and body['physical_cases']==read(expected_cases)==read(path/'session/frozen-physical-cases.json'))
            check(name+'_exact_public_projection',read(path/'public-observations.json')==public_room_evidence(body))
            phases[name]=dict(program=program,physical=body,assessment=physical)
        linked=link_phases(campaign,agent,prefix,phases);checks.extend(linked.pop('checks'))
        calls=[c for row in agent['decisions']for c in row['calls']if c['status']=='completed']
        costs=dict(model_calls=len(calls),input_tokens=sum(c['inference']['input_tokens']for c in calls),output_tokens=sum(c['inference']['output_tokens']for c in calls),
            inference_seconds=sum(c['inference']['seconds']for c in calls))
        check('declared_model_call_count_reconstructed',campaign['model_calls']==len(calls)==prefix['actual_model_calls'])
        linked['costs']=costs
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError)as exc:error=repr(exc);check('complete_terminal_campaign_evidence',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    status='completed_scientifically_valid'if passed and linked.get('scientific_success_qualified')else'completed_invalid_or_unscored'if passed else'not_qualified'
    return {**linked,'status':status,'execution_integrity_passed':passed,'fresh_rehearsals_qualified':passed and linked.get('fresh_rehearsals_qualified',False),
        'final_transfer_qualified':passed,'scientific_success_qualified':passed and linked.get('scientific_success_qualified',False),
        'comparative_rehearsal_benefit_established':False,'mechanistic_diagnosis_qualified':False,'empirically_validated':False,
        'checks':checks,'error':error,'input_sha256':inputs,'audit_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'scope':__doc__}
