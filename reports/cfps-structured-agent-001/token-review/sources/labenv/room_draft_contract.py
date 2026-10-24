"""Public, conditional operational checks for an unexecuted room-procedure draft.

This tool is not a physics rehearsal. It reports declared precondition conflicts
without adding commands or claiming trustworthy measurements. State transitions
are conditional on successful execution; contact, stability and interlocks are
not predicted. Support withdrawal may move or have no effect, so freshness after
it remains conditional until a new observation is planned.
"""
from copy import deepcopy
import math

from .room_decision_workspace import private_fields


def inspect_draft(task,commands):
    if private_fields(task) or private_fields(commands):raise ValueError('Only public device contracts and authored commands accepted')
    ports=task['ports'];balance=task['balance_port'];compression=task['compression_port'];archive=task['archive_port']
    if not all(isinstance(p,str) and p in ports for p in (balance,compression,archive)):raise ValueError('Explicit public instrument ports required')
    routes={(r['source'],r['destination']) for r in task['routes']}
    bounds=task['supported_strain']
    if not isinstance(bounds,list) or len(bounds)!=2 or not all(type(v)in(int,float) and math.isfinite(v) for v in bounds) or not 0<bounds[0]<=bounds[1]:raise ValueError('Explicit public strain bounds required')
    state=dict(station=balance,mass='absent',assay='absent',assay_strain=None)
    reports=[];terminal=False
    for index,command in enumerate(commands):
        before=deepcopy(state);conflicts=[];uncertain=[];action=command.get('action') if isinstance(command,dict) else None
        fields={'weigh':{'action'},'inspect_support':{'action'},'withdraw_support':{'action'},'accept_result':{'action'},
            'move_sample':{'action','destination'},'spatial_compression':{'action','strain'}}
        if not isinstance(action,str) or action not in fields or set(command)!=fields[action]:
            reports.append(dict(command_index=index,command=deepcopy(command),conditional_state_before=before,conflicts=['unknown_operation_or_invalid_public_syntax'],unresolved=[],conditional_state_after=deepcopy(state)));continue
        if terminal:conflicts.append('command_follows_terminal_acceptance')
        if action=='weigh':
            if state['station']!=balance:conflicts.append('specimen_not_at_balance_port')
            state['mass']='absent' if conflicts else 'present'
        elif action=='inspect_support':pass
        elif action=='withdraw_support':
            for key in ('mass','assay'):
                if state[key]=='present':state[key]='conditional'
            uncertain.append('actual_support_movement_or_already_parked_no_effect_requires_execution')
        elif action=='move_sample':
            destination=command.get('destination')
            if destination not in ports:conflicts.append('unknown_destination')
            elif (state['station'],destination) not in routes:conflicts.append('no_declared_route_from_current_station')
            if not conflicts:state['station']=destination
        elif action=='spatial_compression':
            strain=command.get('strain')
            if state['station']!=compression:conflicts.append('specimen_not_at_compression_port')
            if type(strain)not in(int,float) or not math.isfinite(strain) or not bounds[0]<=strain<=bounds[1]:conflicts.append('strain_outside_public_instrument_domain')
            if not conflicts:state.update(assay='present',assay_strain=strain)
        elif action=='accept_result':
            for key in ('mass','assay'):
                if state[key]=='absent':conflicts.append('no_current_'+key+'_planned')
                elif state[key]=='conditional':uncertain.append('freshness_of_'+key+'_depends_on_unobserved_support_movement')
            if state['assay']!='absent' and state['assay_strain']!=task['target_strain']:conflicts.append('assay_does_not_match_requested_strain')
            if state['station']!=archive and (state['station'],archive) not in routes:conflicts.append('no_declared_archive_route')
            terminal=True
        else:conflicts.append('unknown_public_operation')
        reports.append(dict(command_index=index,command=deepcopy(command),conditional_state_before=before,conflicts=conflicts,
            unresolved=uncertain,conditional_state_after=deepcopy(state)))
    return dict(schema_version='public-room-draft-inspection-1',execution='not_executed',
        conclusion='declared_contract_conflicts' if any(r['conflicts'] for r in reports) else 'no_definite_contract_conflict',
        commands_checked=len(commands),terminal_acceptance_planned=terminal,operations=reports,
        scientific_validity='not_assessed',physical_feasibility='not_assessed',
        assumptions=['Initial automatic delivery completes at the declared balance port.','Legal planned operations are conditionally treated as completed; actual refusals, motion, loading and safety are not predicted.',
            'A present/current observation may still be biased.','No hidden case, true mass, support placement or evaluator outcome is used.',
            'This public contract check is separate from physical rehearsal and supplies no replacement commands.'])
