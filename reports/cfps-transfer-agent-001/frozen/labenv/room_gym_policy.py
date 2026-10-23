"""Transparent reference decisions from encoded public room observations only."""


def reference_action(observation,contract):
    actions=contract['actions'];ports=contract['ports']
    station=None if int(observation['location'])==0 else ports[int(observation['location'])-1]
    mass,sensor,assay=observation['observed'].tolist();external=float(observation['measurements'][1])
    if not mass:
        if station!='measurement':command=dict(action='move_sample',destination='measurement')
        elif int(observation['last_result'])==3 and not sensor:command=dict(action='inspect_support')
        elif sensor and external>.005:command=dict(action='withdraw_support')
        else:command=dict(action='weigh')
    elif not sensor:command=dict(action='inspect_support')
    elif external>.005:command=dict(action='withdraw_support')
    elif not assay:
        command=dict(action='move_sample',destination='compression') if station!='compression' else dict(action='spatial_compression',strain=.08)
    else:command=dict(action='accept_result')
    return actions.index(command)
