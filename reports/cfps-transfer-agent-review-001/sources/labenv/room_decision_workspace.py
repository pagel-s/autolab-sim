"""Versioned public decision views with exact links to released observations.

These are presentation tools, not a planner or an instrument simulator. The latest
entry of every public event type is exposed uniformly. No validity, recommended
operation, predicted execution, or hidden evaluator state is generated.
"""
from copy import deepcopy
import json

from .native_control_audit import contains_private_fields

PRESENTATIONS=('structured-json-1','evidence-ledger-2','evidence-ledger-3','evidence-ledger-4','evidence-ledger-5','evidence-ledger-6')


def private_fields(value):
    if contains_private_fields(value):return True
    if isinstance(value,dict):return any(str(k).startswith('private_') or k in {'true_mass','evaluator_outcomes'} or private_fields(v) for k,v in value.items())
    if isinstance(value,list):return any(private_fields(v) for v in value)
    return False


def public_workspace(observation):
    if private_fields(observation):raise ValueError('Private fields cannot enter the public workspace')
    if set(observation)!={'id','revision','status','observations','commands'}:raise ValueError('Exact released observation required')
    latest={}
    for i,event in enumerate(observation['observations']):
        if not isinstance(event,dict) or not isinstance(event.get('type'),str):raise ValueError('Typed public events required')
        latest[event['type']]=dict(source_observation_index=i,event=deepcopy(event))
    return dict(world=observation['id'],revision=observation['revision'],status=observation['status'],
        command_ledger=[dict(attempt=i+1,command=deepcopy(c)) for i,c in enumerate(observation['commands'])],
        latest_by_event_type=latest,
        interpretation='Latest means last in the released observation list, separately for every event type. Entries are not synchronized sensor samples. A completed command or current reading does not imply a scientifically valid result. A refused command did not complete its requested operation.',
        released_observation=deepcopy(observation))


def actor_messages(observation,task,menu):
    workspace=public_workspace(observation)
    if private_fields(task):raise ValueError('Private task fields')
    episode=workspace['latest_by_event_type'].get('episode',{}).get('event')
    if episode is None:raise ValueError('Released episode budget required')
    return [dict(role='system',content='Operate your own scientific laboratory through released observations and device capabilities. Assess the latest device replies before selecting the next operation. Distinguish completed operations, refusals and untested assumptions. Choose your own diagnostics. No operation is selected or repaired for you.'),
        dict(role='user',content=json.dumps(dict(public_device_contract=task))),
        dict(role='user',content='Current released workspace:\n'+json.dumps(workspace)),
        dict(role='user',content=json.dumps(dict(command_budget_remaining=episode['command_budget']-len(observation['commands']),
            budget_contract='Each attempted operation, including a refusal, consumes one unit. All operations remain selectable. Budget exhaustion ends unscored.',
            choices={i:c for i,c in enumerate(menu)})))]


def author_messages(task,commands,history,menu,*,previous=None,world_count=0,view=None,max_commands=20,max_decisions=32,draft_view=None,editing=False,last_edit=None,inspection_receipts=None,explicit_stage=False,full_proposal=False):
    packet=dict(task=deepcopy(task),draft_commands=deepcopy(commands),previous_plan=deepcopy(previous),
        most_recent_requested_public_rehearsal_world=deepcopy(view))
    if private_fields(packet):raise ValueError('Private fields cannot enter draft workspace')
    ledger='\n'.join(f'{i+1}. {json.dumps(c)}' for i,c in enumerate(commands)) or '(empty)'
    messages=[dict(role='system',content='Author a complete executable scientific procedure. Each choice appends ONE NEXT step to the existing ordered draft; it does not restart the procedure. The draft has not executed. Do not wait for an execution observation while drafting. Choose your own scientific checks; no recovery sequence is required or supplied.'),
        dict(role='user',content=json.dumps(dict(public_device_contract=task))),
        dict(role='user',content=f'Existing ordered draft ({len(commands)} commands):\n{ledger}\n\nAppend its next step. Selecting accept_result appends that terminal command and finishes drafting; it does not execute or validate the draft.\n'+json.dumps(dict(previous_plan=previous,most_recent_requested_public_rehearsal_world=view))),
        dict(role='user',content=json.dumps(dict(native_commands_remaining=max_commands-len(commands),authoring_decisions_remaining=max_decisions-len(history),
            rehearsal_worlds_available=world_count,
            inspection_contract='A selected inspect_rehearsal_world reads that development room only. Only its public record is included next. Final cases and evaluator outcomes are unavailable.',
            choices={i:c for i,c in enumerate(menu)})))]
    if any(c.get('tool')=='inspect_draft' for c in menu):
        if private_fields(draft_view):raise ValueError('Private fields in draft inspection')
        messages.insert(-1,dict(role='user',content=json.dumps(dict(optional_draft_tool='inspect_draft checks the current prefix against declared operational contracts. It does not run physics, guarantee safety or assess measurement validity. It never edits commands. Its report is available only if you request it.',last_requested_draft_inspection=deepcopy(draft_view)))))
    if editing:
        if private_fields([last_edit,inspection_receipts]):raise ValueError('Only public draft edits and read receipts accepted')
        messages[0]['content']='Author an executable procedure in an unexecuted draft. Append a command, explicitly undo its last command, or clear the draft yourself. No edit executes a device or changes a past experiment. Choose your own diagnostics and final procedure. No recovery sequence or scientific verdict is supplied.'
        messages[2]['content']=f'Current unexecuted draft ({len(commands)} commands):\n{ledger}\n\nAppend or explicitly edit this draft. Selecting accept_result appends that terminal command and finishes drafting; it does not execute or validate the draft.\n'+json.dumps(dict(previous_plan=previous,most_recent_requested_public_rehearsal_world=view))
        messages.insert(-1,dict(role='user',content=json.dumps(dict(
            draft_tools='undo_last_draft_command removes exactly the last drafted command; clear_draft removes all drafted commands. Empty edits return no_effect. Each choice consumes one authoring decision. Device choices stay available; an append at capacity is refused without a replacement.',
            rehearsal_records=('Rehearsal has already produced these frozen input records. Reading a world again returns that same record; it does not run, resume or wait for an experiment. completed=false denotes incomplete workflow operations in the recorded run, not an unfinished read. No new observation arrives by rereading.' if world_count else 'No rehearsal records are supplied to this initial draft. Its commands have not executed.'),
            inspection_receipts=deepcopy(inspection_receipts or []),last_requested_draft_edit=deepcopy(last_edit),
            requested_inspection_matches_current_draft=None if draft_view is None else [r['command'] for r in draft_view['operations']]==commands,
            selection_ledger=[dict(decision=i,selected=deepcopy(r['selected'])) for i,r in enumerate(history)]))))
    if explicit_stage:
        revision=previous is not None
        messages[0]['content']=('Revise your previous procedure after its physical development rehearsal. The previous procedure executed; the current draft has not. Public rehearsal records exist and can be requested through the listed tools. Decide what evidence to inspect and what final procedure to author.'if revision else'Author an initial executable scientific procedure through public device capabilities. The current draft has not executed. Choose its operations and any optional draft inspection yourself.')+' Every operation remains selectable. No recovery, command replacement or scientific verdict is supplied.'
        messages.insert(2,dict(role='user',content=json.dumps(dict(
            procedure_context=dict(stage='post_rehearsal_revision'if revision else'initial_authorship',
                previous_plan_kind='physically_executed_development_procedure'if revision else None,
                current_draft_execution='not_executed',
                public_rehearsal_worlds_available=list(range(world_count)),
                requested_worlds_so_far=sorted({r['world']for r in(inspection_receipts or [])}),
                loaded_world=None if view is None else view['id'],
                record_access='Only a requested world supplies observations. Appending or editing the draft does not execute it; reading a frozen record does not execute or resume an experiment.'),
            capability_interpretation='Device preconditions and effects are public operation contracts. They do not constitute a complete procedure, recovery instruction or observed state.'))))
    if full_proposal:
        messages[0]['content']+=' Your final draft is a complete procedure from initial delivery in a fresh room; commands from the previous experiment do not automatically run there. You may select propose_complete_plan to replace this draft with your complete JSON procedure, or use individual append/edit tools.'
    return messages
