"""Read-only OS identity checks for independently launched native room sessions.

Recorded status, progress and lock files cannot establish a live process. These
checks bind both current command lines, their parent relationship and the native
session UUID. They do not establish a physics heartbeat or scientific success.
"""
import json
from pathlib import Path
from .native_supervisor import process_identity


def parent_pid(pid):
    try:return int(Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()[1])
    except (OSError,ValueError,IndexError):return None


def room_runtime(root,physical):
    root=Path(root).resolve();physical=Path(physical).resolve()
    empty=dict(both_processes_verified=False,scope=__doc__)
    if not physical.is_relative_to(root/'reports') or physical.parent.name!='session':return empty
    try:data=json.loads((physical.parent/'session.json').read_text())
    except (OSError,ValueError):return empty
    owner_pid=data.get('coordinator_pid');worker_pid=data.get('owned_pid');session=data.get('session_id')
    if any(type(p)is not int or p<=1 for p in (owner_pid,worker_pid)) or not isinstance(session,str) or not session:return empty
    owner=process_identity(owner_pid);worker=process_identity(worker_pid)
    if not owner or not worker:return empty
    def absolute(value):
        path=Path(value);return (path if path.is_absolute() else root/path).resolve()
    def script(command):
        # Recognize only the diagnostic interpreter flags we actually launch.
        # A script-looking argument after -c/-m or an unknown -X option is not
        # evidence that Python is executing that script.
        index=1;seen=set()
        while index<len(command) and command[index].startswith('-'):
            flag=command[index]
            if flag=='-u' and flag not in seen:seen.add(flag);index+=1
            elif flag=='-X' and flag not in seen and command[index+1:index+2]==['faulthandler']:
                seen.add(flag);index+=2
            else:return None
        return absolute(command[index]) if len(command)>index else None
    def argument(command,flag):
        if command.count(flag)!=1:return None
        index=command.index(flag)+1;return command[index] if index<len(command) else None
    a=owner['command'];b=worker['command'];output=argument(a,'--output');native_output=argument(b,'--output')
    scripts={root/'scripts'/name for name in ('qualify_range_room.py','qualify_spatial_room.py','qualify_room_worlds.py','qualify_room_episodes.py','run_room_session_agents.py','qualify_room_arena_runner.py')}
    nested_scripts={root/'scripts'/name for name in ('run_room_plan_campaign.py','run_room_tool_campaign.py')}
    owns_phase=script(a) in scripts and output is not None and absolute(output)==physical.parent.parent
    if script(a) in nested_scripts:
        owns_phase=(output is not None and absolute(output)==physical.parent.parent.parent
            and physical.parent.parent.name in ('development-rehearsal','final-execution'))
    if script(a)==root/'scripts/execute_room_probe.py':
        owns_phase=(output is not None and absolute(output)==physical.parent.parent.parent
            and physical.parent.parent.name=='execution')
    verified=(owns_phase
              and script(b)==root/'scripts/qualify_native_labs.py' and native_output is not None and absolute(native_output)==physical
              and argument(b,'--control-session-id')==session and argument(b,'--control-protocol')=='2'
              and parent_pid(worker_pid)==owner_pid)
    return dict(both_processes_verified=bool(verified),coordinator_pid=owner_pid if verified else None,
                worker_pid=worker_pid if verified else None,
                coordinator_start_ticks=owner['start_ticks'] if verified else None,
                worker_start_ticks=worker['start_ticks'] if verified else None,scope=__doc__)
