"""Budgeted model-directed program revision and fresh physical rehearsal tools.

The agent chooses whether/what to rehearse, which new records to inspect, how to
revise and when to finalize. Invalid proposals yield explicit syntax refusals;
there is no inserted program, recovery recipe, automatic retry or score feedback.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import time

from .model_choice import parse_model_choice
from .native_control_audit import contains_private_fields
from .scientific_program import validate_program,program_contract
from .scientific_program_format import program_json_schema
from .program_rehearsal_reservation import generate_cases


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


class ProgramRehearsalAgent:
    def __init__(self,model,output,task,initial_program,profiles,physical_tool,*,max_decisions=8,max_rehearsals=2,max_proposals=3):
        validate_program(initial_program)
        if any(type(v)is not int or not 1<=v<=16 for v in(max_decisions,max_rehearsals,max_proposals)):
            raise ValueError('Explicit bounded campaign budgets required')
        if contains_private_fields(task)or contains_private_fields(profiles):raise ValueError('Only public device/uncertainty contracts may reach the agent')
        if not isinstance(profiles,list)or not profiles or len({p['id']for p in profiles})!=len(profiles):raise ValueError('Distinct public physical profiles required')
        for profile in profiles:generate_cases(profile,0,split='development',prefix='public-contract-validation')
        keys=('goal','apparatus','ports','routes','balance_port','compression_port','archive_port','target_strain','supported_strain','syntax','operation_contracts')
        self.model=model;self.output=Path(output);self.task={key:deepcopy(task[key])for key in keys if key in task};self.current=deepcopy(initial_program);self.profiles=deepcopy(profiles);self.physical=physical_tool
        self.limit=max_decisions;self.rehearsals=max_rehearsals;self.proposals=max_proposals;self.view=None
        if self.output.exists():raise ValueError('Fresh program campaign journal required')
        self.report=dict(schema_version='program-rehearsal-agent-1',status='planning',task=deepcopy(self.task),public_profiles=deepcopy(profiles),
            initial_program=deepcopy(initial_program),max_decisions=max_decisions,max_rehearsals=max_rehearsals,max_proposals=max_proposals,
            decisions=[],versions=[dict(program=deepcopy(initial_program),sha256=digest(initial_program),origin='previous_actual_model')],
            rehearsals=[],inspection_receipts=[],physical_qualification=False,scientific_validity_evaluated=False,comparative_rehearsal_benefit_established=False)

    def save(self):
        self.output.parent.mkdir(parents=True,exist_ok=True);temp=self.output.with_suffix('.tmp');temp.write_text(json.dumps(self.report,indent=2,allow_nan=False)+'\n');temp.replace(self.output)

    def infer(self,row,messages,**settings):
        call=dict(messages=deepcopy(messages),settings=deepcopy(settings),status='requesting');row['calls'].append(call);self.save();start=time.monotonic()
        try:
            result=self.model.infer(messages,**settings);call.update(status='completed',inference=result);return result
        except BaseException as exc:call.update(status='failed',error=repr(exc));raise
        finally:call['wall_seconds']=time.monotonic()-start;self.save()

    def run(self):
        self.save()
        try:
            for index in range(self.limit):
                # Preconditions/budgets are public; unavailable tools return explicit
                # refusals rather than secretly steering selection toward a policy.
                menu=[dict(tool='revise_program'),*[dict(tool='rehearse_program',profile=p['id'])for p in self.profiles],
                    *[dict(tool='read_rehearsal_record',rehearsal=r,world=i)for r in range(max(1,len(self.report['rehearsals'])))for i in range(4)],dict(tool='execute_final')]
                offset=index%len(menu);menu=menu[offset:]+menu[:offset]
                history=[dict(selected=r['selected'],explanation=r['explanation'],result=r.get('public_result'))for r in self.report['decisions']if'selected'in r]
                context=dict(stage='PLAN_REHEARSE_REVISE',public_device_contract=deepcopy(self.task),current_program=deepcopy(self.current),current_program_sha256=digest(self.current),
                    program_contract=program_contract(),output_json_schema=program_json_schema(),uncertainty_profiles=deepcopy(self.profiles),
                    remaining=dict(decisions=self.limit-index,rehearsals=self.rehearsals-len(self.report['rehearsals']),
                        proposals=max(0,self.proposals-sum(r.get('selected',{}).get('tool')=='revise_program'for r in self.report['decisions']))),
                    rehearsal_catalog=[dict(rehearsal=i,profile=r['profile'],program_sha256=r['program_sha256'],world_count=4,measurement_source='new_native_physical_execution')for i,r in enumerate(self.report['rehearsals'])],
                    last_requested_public_record=deepcopy(self.view),inspection_receipts=deepcopy(self.report['inspection_receipts']),history=history,choices=dict(enumerate(menu)),
                    tool_contracts=dict(revise_program='Submit a complete replacement graph as JSON. A syntax refusal consumes a proposal; no repair or replacement is inserted.',
                        rehearse_program='Spend a credit to execute the current graph in four NEW native laboratories sampled from the selected declared uncertainty profile. This may wait for the physical queue. It returns an index of fresh public records, never scientific scores.',
                        read_rehearsal_record='Read the exact public observations of the selected world and completed rehearsal. Earlier rehearsals remain readable. This is a reread, not another physical experiment. Before any rehearsal it is explicitly refused.',
                        execute_final='Finalize the unchanged current graph for separate hidden evaluation. No evaluation observations or scores return to this planning stage.'),
                    scope='Choose what to test and how to revise. Scientific validity is evaluated independently after execution. Operational freshness alone does not certify measurement accuracy. Seeds, realized configurations, true masses and final evaluation cases/scores are excluded.')
                if contains_private_fields(context):raise ValueError('Private field reached agent context')
                messages=[dict(role='system',content='Develop a scientific experimental program through explicit tools. Decide what physical uncertainty to test and how to respond to public evidence. Protect the scientific conclusion. No diagnostic policy is supplied or executed for you.'),dict(role='user',content=json.dumps(context))]
                row=dict(context=deepcopy(context),choices=deepcopy(menu),calls=[],status='requesting');self.report['decisions'].append(row);self.save()
                explanation=self.infer(row,messages+[dict(role='user',content='In one or two sentences explain your next planning, fresh-rehearsal, record-reading or finalization choice.')],max_tokens=128)
                row['explanation']=explanation['text'];self.save()
                response=self.infer(row,messages+[dict(role='assistant',content=explanation['text']),dict(role='user',content='Select one numbered tool. Return only {"choice": <integer>}. The selected tool is used unchanged.')],
                    max_tokens=64,allowed_outputs=[json.dumps(dict(choice=i))for i in range(len(menu))])
                choice=parse_model_choice(response['text'],range(len(menu)))
                if set(choice)!={'choice'}:raise ValueError('Exact numbered tool choice required')
                selected=deepcopy(menu[choice['choice']]);row.update(status='selected',selected=selected);self.save()
                tool=selected['tool']
                if tool=='execute_final':
                    self.report.update(status='finalized',final_program=deepcopy(self.current),final_program_sha256=digest(self.current));self.save();return deepcopy(self.current)
                if tool=='revise_program':
                    count=sum(r.get('selected',{}).get('tool')==tool for r in self.report['decisions'])
                    if count>self.proposals:row['public_result']=dict(status='refused',reason='proposal_budget_exhausted');self.save();continue
                    proposal=self.infer(row,messages+[dict(role='assistant',content=explanation['text']),dict(role='user',content='Return exactly one complete scientific-program-1 JSON object following output_json_schema. nodes is an object of named string IDs; command/condition are nested objects and comparisons have exact units. Choose your own program. No markdown or Python. This is a replacement graph for fresh rooms, not an appended patch.')],max_tokens=2048)
                    try:program=json.loads(proposal['text']);validate_program(program)
                    except (ValueError,TypeError,KeyError)as exc:
                        row['public_result']=dict(status='refused',reason='program_syntax',detail=str(exc));self.save();continue
                    self.current=deepcopy(program);self.report['versions'].append(dict(program=deepcopy(program),sha256=digest(program),origin='actual_model_revision',decision=index))
                    row['public_result']=dict(status='replaced',program_sha256=digest(program));self.save();continue
                if tool=='rehearse_program':
                    if len(self.report['rehearsals'])>=self.rehearsals:row['public_result']=dict(status='refused',reason='rehearsal_budget_exhausted');self.save();continue
                    if any(r['profile']==selected['profile']for r in self.report['rehearsals']):
                        row['public_result']=dict(status='refused',reason='frozen_profile_already_consumed');self.save();continue
                    row.update(status='waiting_for_physical_rehearsal',requested_program_sha256=digest(self.current));self.save()
                    public=self.physical(deepcopy(self.current),selected['profile'],len(self.report['rehearsals']))
                    if(not isinstance(public,dict)or set(public)!={'schema_version','scope','worlds','execution_error','physics_steps'}
                        or public.get('schema_version')!='native-rehearsal-evidence-4'or public.get('execution_error')is not None or contains_private_fields(public)
                        or type(public.get('physics_steps'))is not int or public['physics_steps']<=0
                        or len(public.get('worlds',[]))!=4 or any(w.get('id')!=i or set(w)!={'id','observations','completed'}
                            or not isinstance(w['observations'],list)or type(w['completed'])is not bool for i,w in enumerate(public['worlds']))):
                        raise ValueError('Four complete new public physical rehearsal records required')
                    self.report['rehearsals'].append(dict(profile=selected['profile'],program_sha256=digest(self.current),public=deepcopy(public),public_sha256=digest(public),decision=index))
                    row.update(status='completed',public_result=dict(status='new_physical_records_available',rehearsal=len(self.report['rehearsals'])-1,world_count=4,program_sha256=digest(self.current)))
                    self.view=None;self.save();continue
                if not self.report['rehearsals']:row['public_result']=dict(status='refused',reason='no_completed_rehearsal');self.save();continue
                rehearsal=selected['rehearsal'];world=selected['world'];self.view=deepcopy(self.report['rehearsals'][rehearsal]['public']['worlds'][world])
                receipt=dict(rehearsal=rehearsal,world=world,record_sha256=digest(self.view),new_physical_execution=False,
                    previous_reads=sum(r['rehearsal']==rehearsal and r['world']==world for r in self.report['inspection_receipts']))
                self.report['inspection_receipts'].append(receipt);row['public_result']=dict(status='public_record_read',**receipt);self.save()
            raise ValueError('Agent exhausted its decision budget without finalization; no evaluation or fallback program inserted')
        except BaseException as exc:self.report.update(status='failed',error=repr(exc));self.save();raise
