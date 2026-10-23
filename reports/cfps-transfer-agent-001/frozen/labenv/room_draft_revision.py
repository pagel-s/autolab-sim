"""Model-requested edits and read receipts for an unexecuted public draft.

These tools never operate a laboratory, choose a recovery or evaluate science.
The caller's draft changes only through its explicit selected edit/append.
"""
from copy import deepcopy
import hashlib
import json

from .room_decision_workspace import private_fields

EDIT_TOOLS=('undo_last_draft_command','clear_draft')


def edit_draft(commands,tool):
    if tool not in EDIT_TOOLS or not isinstance(commands,list) or private_fields(commands):
        raise ValueError('An explicit public draft-edit request is required')
    before=deepcopy(commands)
    after=before[:-1] if tool=='undo_last_draft_command' else []
    result=dict(tool=tool,status='applied' if before!=after else 'no_effect',
                commands_before=before,commands_after=deepcopy(after),execution='not_executed')
    return deepcopy(after),result


def append_draft(commands,command,capacity):
    if not isinstance(commands,list) or not isinstance(command,dict) or private_fields([commands,command]) or type(capacity)is not int or not 1<=capacity<=20 or len(commands)>capacity:
        raise ValueError('Explicit bounded public draft append required')
    before=deepcopy(commands);full=len(before)>=capacity
    after=before if full else [*before,deepcopy(command)]
    return deepcopy(after),dict(tool='append_command',requested_command=deepcopy(command),
        status='refused' if full else 'appended',reason='draft_command_capacity' if full else None,
        commands_before=before,commands_after=deepcopy(after),execution='not_executed')


def rehearsal_receipt(world,previous_receipts):
    if not isinstance(world,dict) or set(world)!={'id','observations','completed'} or type(world['id'])is not int or world['id']<0 or not isinstance(world['observations'],list) or type(world['completed'])is not bool or private_fields(world):
        raise ValueError('One exact public rehearsal-world record is required')
    raw=json.dumps(world,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
    digest=hashlib.sha256(raw).hexdigest()
    own=[r for r in previous_receipts if r['world']==world['id']]
    return dict(world=world['id'],request_number_for_world=len(own)+1,record_sha256=digest,
        identical_to_previous_read=any(r['record_sha256']==digest for r in own),
        source_kind='frozen_post_execution_record',advances_execution=False,
        completion_flag_meaning='completed reports whether the recorded workflow operations completed; false does not mean this read is waiting for a running experiment.')
