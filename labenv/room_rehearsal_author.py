"""Model-authored room procedures and agent-selected public rehearsal inspection.

Numbered choices supply command syntax only. Every device command stays available,
including premature acceptance and unsupported strain. No command is executed during
authorship, repaired afterward, or inserted when a budget expires.
"""
from copy import deepcopy
import json
from pathlib import Path
import time

from .model_choice import parse_model_choice,selected_command
from .native_control_audit import contains_private_fields
from .room_agent import command_menu,room_task
from .room_scientific import compile_room_plan
from .room_decision_workspace import PRESENTATIONS,author_messages
from .room_draft_contract import inspect_draft
from .room_draft_revision import EDIT_TOOLS,append_draft,edit_draft,rehearsal_receipt
from .room_device_contracts import operation_contracts

MAX_COMMANDS=20
MAX_DECISIONS=32
INFERENCE_BUDGETS=dict(standard=dict(explanation=192,selection=64,proposal=1024),reasoned=dict(explanation=1024,selection=1024,proposal=2048))


def planning_task(network,*,presentation='structured-json-1'):
    task=room_task(network)
    task['scope']='Author one shared procedure for independent furnished laboratories. Authorship does not execute commands. Reference odometry/IK handles physical motion; the constitutive material is synthetic.'
    task['uncertainty']='True masses, support configurations and evaluator scores are hidden. One optional physical rehearsal uses independent development cases. Final evaluation uses separate frozen cases. Only requested public rehearsal records reach revision; no scientific repair or replacement policy is supplied.'
    if presentation in ('evidence-ledger-3','evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):task['balance_port']=network['transfer']['destination']
    if presentation in ('evidence-ledger-5','evidence-ledger-6'):task['operation_contracts']=operation_contracts(task)
    return task


def authoring_menu(task,revision,world_count=0,*,presentation='structured-json-1'):
    rows=[dict(tool='append_command',command=c) for c in command_menu(task,0,0)]
    rows += [dict(tool='inspect_rehearsal_world',world=i) for i in range(world_count)]
    if presentation in ('evidence-ledger-3','evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):rows.append(dict(tool='inspect_draft'))
    if presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):rows.extend(dict(tool=tool) for tool in EDIT_TOOLS)
    if presentation=='evidence-ledger-6':rows.append(dict(tool='propose_complete_plan'))
    offset=revision%len(rows)
    return rows[offset:]+rows[:offset]


def messages_for_authoring(task,commands,history,menu,*,previous=None,world_count=0,view=None,presentation='structured-json-1',draft_view=None,last_edit=None,inspection_receipts=None):
    if presentation not in PRESENTATIONS:raise ValueError('Unknown public presentation')
    if presentation in ('evidence-ledger-2','evidence-ledger-3','evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):
        return author_messages(task,commands,history,menu,previous=previous,world_count=world_count,view=view,max_commands=MAX_COMMANDS,max_decisions=MAX_DECISIONS,draft_view=draft_view,
            editing=presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'),last_edit=last_edit,inspection_receipts=inspection_receipts,explicit_stage=presentation in ('evidence-ledger-5','evidence-ledger-6'),full_proposal=presentation=='evidence-ledger-6')
    packet=dict(task=deepcopy(task),authored_commands=deepcopy(commands),
        previous_public_decisions=deepcopy(history[-4:]),previous_plan=deepcopy(previous),
        planning_only='These are proposed commands, not observations of execution. Selecting accept_result appends that command and finishes authorship; it does not execute or validate the plan.',
        budgets=dict(native_commands_remaining=MAX_COMMANDS-len(commands),authoring_decisions_remaining=MAX_DECISIONS-len(history),rehearsal_worlds_available=world_count),
        rehearsal_inspection='Select an inspect_rehearsal_world tool to read that development room. Only the most recently requested world is included in the next prompt. Raw public records are retained. Evaluation cases and scores are never supplied.',
        public_rehearsal_world=deepcopy(view),choices={i:c for i,c in enumerate(menu)})
    if contains_private_fields(packet):raise ValueError('Private fields cannot enter procedure authorship')
    return [dict(role='system',content='Design an executable scientific procedure through public device capabilities. Protect the requested scientific conclusion. Choose your own diagnostics and operations; no particular recovery sequence is mandatory.'),dict(role='user',content=json.dumps(packet))]


def rehearsal_choice_messages(task,plan):
    return [dict(role='system',content='Choose whether to spend the available independent physical rehearsal before final execution. The choice is yours; no rehearsal or recovery is forced.'),
        dict(role='user',content=json.dumps(dict(task=task,plan=plan,rehearsal_credits=1,
            choices={0:dict(tool='execute_final'),1:dict(tool='rehearse_plan')},
            consequence='Rehearse runs this exact plan in separate development rooms, then lets you inspect their public observations and author a final plan. Execute skips that stage. Neither option reveals evaluation cases or scores.')))]


def proposal_messages(messages,explanation):
    return deepcopy(messages)+[dict(role='assistant',content=explanation),dict(role='user',content=
        'You selected propose_complete_plan. Return exactly one JSON object with schema_version="native-scientific-plan-1" and commands (1..20 command objects). Include exactly one accept_result as the last command. This is your complete procedure from initial delivery in a fresh room, not a patch appended to the previous experiment. Use the public command syntax and choose your own procedure. Your JSON replaces the current unexecuted draft unchanged. No markdown, repair, fallback or additional rehearsal credit.')]


def propose(model,messages,row,*,on_update,budget='standard'):
    call=dict(messages=proposal_messages(messages,row['explanation']),request_settings=dict(max_tokens=INFERENCE_BUDGETS[budget]['proposal']),status='requesting')
    row['calls'].append(call);on_update();started=time.monotonic()
    try:
        response=model.infer(call['messages'],**call['request_settings']);call.update(status='completed',inference=response)
        plan=json.loads(response['text']);compile_room_plan(plan);return plan
    except BaseException as exc:
        if call['status']!='completed':call.update(status='failed',error=repr(exc))
        row['proposal_error']=repr(exc);raise
    finally:call['wall_seconds']=time.monotonic()-started;on_update()


def choose(model,messages,choices,record,*,on_update=None,budget='standard'):
    """Record both actual calls, with no inference retry or semantic replacement."""
    record.update(calls=[],status='requesting')
    def infer(prompt,**settings):
        call=dict(messages=deepcopy(prompt),request_settings=settings,status='requesting');record['calls'].append(call)
        if on_update:on_update()
        started=time.monotonic()
        try:
            result=model.infer(prompt,**settings);call.update(status='completed',inference=result);return result
        except BaseException as exc:call.update(status='failed',error=repr(exc));raise
        finally:
            call['wall_seconds']=time.monotonic()-started
            if on_update:on_update()
    explanation=infer(messages+[dict(role='user',content='In at most two sentences, explain the evidence and the next planning or inspection choice. No commands have been executed by this authorship call.')],max_tokens=INFERENCE_BUDGETS[budget]['explanation'])
    record['explanation']=explanation['text']
    prompt=messages+[dict(role='assistant',content=explanation['text']),dict(role='user',content='Select one numbered choice. Return only {"choice": <integer>}. Your choice will be used unchanged; no automatic correction is added.')]
    response=infer(prompt,max_tokens=INFERENCE_BUDGETS[budget]['selection'],allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(choices))])
    selected=deepcopy(selected_command(parse_model_choice(response['text'],range(len(choices))),choices))
    record.update(status='selected',selected=selected)
    return selected


class RoomProcedureAuthor:
    def __init__(self,model,output,task,*,previous=None,rehearsal=None,presentation='structured-json-1',inference_budget='standard'):
        if presentation not in PRESENTATIONS:raise ValueError('Unknown public presentation')
        if inference_budget not in INFERENCE_BUDGETS:raise ValueError('Explicit declared inference budget required')
        self.inference_budget=inference_budget
        if (previous is None)!=(rehearsal is None):raise ValueError('Previous plan and public rehearsal must be paired')
        if previous is not None:compile_room_plan(previous)
        if rehearsal is not None and (set(rehearsal)!={'schema_version','scope','worlds','execution_error','physics_steps'}
                or rehearsal.get('schema_version')!='native-rehearsal-evidence-4' or rehearsal.get('execution_error')is not None or contains_private_fields(rehearsal)):
            raise ValueError('Only complete public physical rehearsal records may reach revision')
        if rehearsal is not None and (not isinstance(rehearsal.get('worlds'),list) or not rehearsal['worlds']
                or any(not isinstance(w,dict) or set(w)!={'id','observations','completed'} or type(w.get('id'))is not int or w['id']!=i
                    or not isinstance(w.get('observations'),list) or type(w.get('completed'))is not bool for i,w in enumerate(rehearsal['worlds']))):
            raise ValueError('Ordered own-world public rehearsal records required')
        self.model=model;self.output=Path(output);self.task=deepcopy(task);self.previous=deepcopy(previous);self.rehearsal=deepcopy(rehearsal);self.presentation=presentation
        self.report=dict(status='authoring',interface='room-procedure-tools-1',task=deepcopy(task),previous_plan=deepcopy(previous),decisions=[])
        if presentation!='structured-json-1':self.report['presentation']=presentation
        if inference_budget!='standard':self.report['inference_budget']=inference_budget
        self.commands=[];self.history=[];self.view=None;self.draft_view=None;self.last_edit=None;self.inspection_receipts=[]

    def save(self):
        temp=self.output.with_suffix('.tmp');temp.write_text(json.dumps(self.report,indent=2)+'\n');temp.replace(self.output)

    def run(self):
        count=len(self.rehearsal['worlds']) if self.rehearsal is not None else 0
        try:
            for revision in range(MAX_DECISIONS):
                menu=authoring_menu(self.task,revision,count,presentation=self.presentation)
                messages=messages_for_authoring(self.task,self.commands,self.history,menu,previous=self.previous,world_count=count,view=self.view,presentation=self.presentation,draft_view=self.draft_view,
                    last_edit=self.last_edit,inspection_receipts=self.inspection_receipts)
                row=dict(messages=messages,choices=menu);self.report['decisions'].append(row);self.save()
                try:selection=choose(self.model,messages,menu,row,on_update=self.save,budget=self.inference_budget)
                finally:self.save()
                self.history.append(dict(selected=selection,explanation=row['explanation']))
                if selection['tool']=='propose_complete_plan':
                    plan=propose(self.model,messages,row,on_update=self.save,budget=self.inference_budget);before=deepcopy(self.commands);self.commands=deepcopy(plan['commands'])
                    row['draft_replacement']=dict(tool='propose_complete_plan',commands_before=before,commands_after=deepcopy(self.commands),execution='not_executed')
                    self.report.update(status='authored',plan=deepcopy(plan),draft_commands=deepcopy(self.commands));self.save();return plan
                if selection['tool']=='inspect_rehearsal_world':
                    self.view=deepcopy(self.rehearsal['worlds'][selection['world']])
                    if self.presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):
                        receipt=rehearsal_receipt(self.view,self.inspection_receipts);self.inspection_receipts.append(receipt);row['rehearsal_inspection_receipt']=deepcopy(receipt);self.save()
                    continue
                if selection['tool']=='inspect_draft':
                    self.draft_view=inspect_draft(self.task,self.commands);row['draft_inspection']=deepcopy(self.draft_view);self.save();continue
                if self.presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6') and selection['tool']in EDIT_TOOLS:
                    self.commands,self.last_edit=edit_draft(self.commands,selection['tool']);row['draft_edit']=deepcopy(self.last_edit);self.report['draft_commands']=deepcopy(self.commands);self.save();continue
                if self.presentation in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):
                    self.commands,result=append_draft(self.commands,selection['command'],MAX_COMMANDS);row['draft_append_result']=result;self.report['draft_commands']=deepcopy(self.commands);self.save()
                    if result['status']=='refused':continue
                else:self.commands.append(selection['command'])
                if selection['command']['action']=='accept_result':
                    plan=dict(schema_version='native-scientific-plan-1',commands=deepcopy(self.commands));compile_room_plan(plan)
                    self.report.update(status='authored',plan=plan);self.save();return plan
                if len(self.commands)>=MAX_COMMANDS and self.presentation not in ('evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):raise ValueError('Model exhausted procedure budget without terminal acceptance; no command inserted')
            raise ValueError('Model exhausted authorship decisions; no plan or action inserted')
        except BaseException as exc:self.report.update(status='failed',error=repr(exc));self.save();raise

    def request_rehearsal(self,plan):
        compile_room_plan(plan)
        if self.previous is not None:raise ValueError('The single rehearsal credit has already been spent')
        messages=rehearsal_choice_messages(self.task,plan);menu=[dict(tool='execute_final'),dict(tool='rehearse_plan')]
        row=dict(messages=messages,choices=menu);self.report['rehearsal_choice']=row;self.save()
        try:
            selected=choose(self.model,messages,menu,row,on_update=self.save,budget=self.inference_budget);self.report['rehearsal_requested']=selected['tool']=='rehearse_plan';return self.report['rehearsal_requested']
        finally:self.save()
