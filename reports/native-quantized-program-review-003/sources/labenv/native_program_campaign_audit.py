"""Independent native-model wire, causal tool replay and physical campaign audit.

Replays the agent with recorded model replies and independently reconstructed
public physics records. It executes no inference or simulation. Failed and
incomplete campaigns stay separate from physically and scientifically valid runs.
"""
from copy import deepcopy
import hashlib,json,tempfile
from pathlib import Path

from .program_campaign_audit import link_phases
from .program_rehearsal_agent import ProgramRehearsalAgent,digest
from .program_rehearsal_reservation import validate_reservation,public_profiles
from .quantized_cpu_inference import audit_wire
from .room_scientific import public_room_evidence
from .scientific_program_physical_audit import audit_run as audit_physical
from .scientific_program_assessment import author_bound


def without_wall_times(value):
    if isinstance(value,dict):return {k:without_wall_times(v)for k,v in value.items()if k!='wall_seconds'}
    if isinstance(value,list):return [without_wall_times(v)for v in value]
    return value


def admission_links(agent,reservation,initial,case_bank):
    expected={row['public']['id']:row['cases']for row in reservation['profiles']}
    expected['evaluation']=reservation['evaluation']['cases']
    return [dict(name='initial_graph_is_exact_verified_predecessor',passed=agent['initial_program']==initial),
            dict(name='case_banks_are_exact_sampler_reservation',passed=case_bank==expected)]


def qualification_flags(passed,linked):
    return dict(execution_integrity_passed=passed,
        fresh_rehearsals_qualified=passed and linked.get('fresh_rehearsals_qualified',False),
        final_transfer_qualified=passed and linked.get('final_transfer_qualified',False),
        scientific_success_qualified=passed and linked.get('scientific_success_qualified',False))


def replay_agent(agent,task,profiles,phase_records):
    calls=[c for row in agent['decisions']for c in row['calls']]
    class RecordedReplies:
        def __init__(self):self.index=0
        def infer(self,messages,**settings):
            if self.index>=len(calls):raise ValueError('Replay attempted an unrecorded inference')
            call=calls[self.index];self.index+=1
            if call['status']!='completed'or messages!=call['messages']or settings!=call['settings']:raise ValueError('Agent messages/settings differ from exact recorded call')
            return deepcopy(call['inference'])
    model=RecordedReplies();used=[]
    def physical(program,profile,iteration):
        name=f'rehearsal-{iteration:03d}';record=phase_records[name]
        if record['program']!=program or record['profile']!=profile:raise ValueError('Agent selected a different physical program/profile')
        used.append(name);return deepcopy(record['public'])
    with tempfile.TemporaryDirectory()as tmp:
        replay=ProgramRehearsalAgent(model,Path(tmp)/'agent.json',task,agent['initial_program'],profiles,physical,
            max_decisions=agent['max_decisions'],max_rehearsals=agent['max_rehearsals'],max_proposals=agent['max_proposals'])
        try:replay.run()
        except ValueError:
            if replay.report.get('status')!='failed'or agent.get('status')!='failed':raise
        # Compare the persisted representation: numbered menu keys serialize as
        # strings in JSON while they are integers in the in-memory controller.
        persisted=json.loads(json.dumps(replay.report,allow_nan=False))
        if model.index!=len(calls)or without_wall_times(persisted)!=without_wall_times(agent):raise ValueError('Recorded tool choices, public records or causal program state differ from independent replay')
    return dict(execution_integrity_passed=True,actual_model_calls=len(calls),completed_rehearsals_verified=used,finalization_requested=agent['status']=='finalized')


def audit(folder,root,owner_folder):
    root=Path(root).resolve();folder=Path(folder).resolve();owner_folder=Path(owner_folder).resolve();checks=[];inputs={};linked={};error=None;wire=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(path,raw=False):
        path=Path(path).resolve()
        if not path.is_relative_to(root):raise ValueError('Owned repository evidence required')
        data=path.read_bytes();inputs[str(path.relative_to(root))]=hashlib.sha256(data).hexdigest();return data if raw else json.loads(data)
    try:
        campaign=read(folder/'campaign.json');agent=read(folder/'agent.json');owner=read(owner_folder/'command/owner.json');launch=read(owner_folder/'launch.json')
        check('exact_native_backend_and_scope',campaign['schema_version']=='program-rehearsal-campaign-2'and campaign['model_backend']=='native_cpu_gguf'and campaign['local_models_only']is True
            and campaign['evaluation_cases_passed_to_model']is False and campaign['scientific_scores_passed_to_model']is False and campaign['comparative_rehearsal_benefit_established']is False)
        check('actual_terminal_owned_process',owner['status']=='exited'and owner['stopped']is True and owner.get('termination_signal')is None and not owner.get('interruption_signal')
            and owner['owned_pid']==campaign['coordinator_pid']and owner['coordinator_pid']==launch['jobs'][0]['pid']
            and type(owner['owned_start_ticks'])is int and owner['owned_start_ticks']>0
            and type(launch['jobs'][0]['start_ticks'])is int and launch['jobs'][0]['start_ticks']>0
            and owner['command'][-2:]==['--output',str(folder)]
            and launch['jobs'][0]['command'][-len(owner['command']):]==owner['command'])
        for name,sha in campaign['source_sha256'].items():check('source_'+name,hashlib.sha256(read(root/name,True)).hexdigest()==sha==hashlib.sha256(read(folder/'sources'/name,True)).hexdigest())
        for name,sha in campaign['frozen_input_sha256'].items():check('frozen_'+name,hashlib.sha256(read(folder/name,True)).hexdigest()==sha)
        reservation=validate_reservation(read(folder/'frozen/reservation.json'));task=read(folder/'frozen/task.json')
        predecessor=folder/'frozen/initial-author-review';predecessor_review=read(predecessor/'audit.json')
        check('verified_initial_authorship_reconstructs',author_bound(root,predecessor,predecessor_review))
        initial=read(predecessor/'author/program.json');bank={row['public']['id']:read(folder/'frozen/cases'/(row['public']['id']+'.json'))for row in reservation['profiles']}
        bank['evaluation']=read(folder/'frozen/cases/evaluation.json');checks.extend(admission_links(agent,reservation,initial,bank))
        calls=[c for row in agent['decisions']for c in row['calls']]
        wire=audit_wire(folder/'model-wire',calls,model=campaign['model'],revision=campaign['model_revision']);check('actual_native_wire_reconstructs',wire['execution_integrity_passed'])
        for name,sha in wire['input_sha256'].items():check('wire_bound_'+name,hashlib.sha256(read(folder/'model-wire'/name,True)).hexdigest()==sha)
        phases={}
        for i,phase in enumerate(campaign['phases']):
            name=phase['name'];is_final=name=='final-execution'
            if not is_final and name!=f'rehearsal-{i:03d}':raise ValueError('Ordered known phase name required')
            path=folder/name;body=read(path/'session/physical/qualification.json');assessment=audit_physical(path);program=read(path/'program.json')
            check(name+'_independent_physical_audit',assessment==read(path/'program-audit.json')and assessment['execution_integrity_passed'])
            profile=None if is_final else agent['rehearsals'][i]['profile'];cases=folder/'frozen/cases'/('evaluation.json'if is_final else profile+'.json')
            check(name+'_exact_preinference_cases',phase['cases_sha256']==hashlib.sha256(read(cases,True)).hexdigest()and body['physical_cases']==read(cases)==read(path/'session/frozen-physical-cases.json'))
            public=public_room_evidence(body);check(name+'_exact_released_projection',public==read(path/'public-observations.json'))
            phases[name]=dict(program=program,physical=body,assessment=assessment,public=public,profile=profile)
        prefix=replay_agent(agent,task,public_profiles(reservation),phases);check('complete_causal_tool_and_program_replay',prefix['execution_integrity_passed'])
        check('explicit_finalization_and_successful_process_exit',campaign['status']=='completed'and owner['returncode']==0 and agent['status']=='finalized')
        if agent['status']=='finalized':
            check('exact_finalized_program',read(folder/'final-program.json')==agent['final_program'])
            linked=link_phases(campaign,agent,prefix,phases);checks.extend(linked.pop('checks'))
            check('evaluation_after_agent_finalization',campaign['evaluation_finished_after_agent_finalization']is True)
            check('reported_summary_reconstructs',campaign['model_calls']==len(calls)and campaign['rehearsals_requested']==len(agent['rehearsals'])and campaign['program_changed']==(agent['final_program']!=agent['initial_program']))
        linked['costs']=dict(model_calls=len(calls),input_tokens=sum(c['inference']['input_tokens']for c in calls),output_tokens=sum(c['inference']['output_tokens']for c in calls),inference_seconds=sum(c['inference']['seconds']for c in calls))
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError)as exc:error=repr(exc);check('complete_independent_campaign_evidence',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    return {**linked,'status':'completed_scientifically_valid'if passed and linked.get('scientific_success_qualified')else'completed_invalid_or_unscored'if passed else'not_qualified',
        **qualification_flags(passed,linked),
        'comparative_rehearsal_benefit_established':False,'mechanistic_diagnosis_qualified':False,'empirically_validated':False,'checks':checks,'error':error,
        'wire_assessment':wire,'input_sha256':inputs,'audit_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'scope':__doc__}
