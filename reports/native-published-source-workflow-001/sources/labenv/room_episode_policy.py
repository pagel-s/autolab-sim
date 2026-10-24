"""Public-sensor reference controller for independent furnished-room episodes.

This is an explicit engineering reference, not a model or a learned robot policy.
Only released observations and device/route capabilities enter its decisions.
"""


def reference_command(observation, network):
    rows=observation['observations']
    state=next(o for o in rows if o['type']=='instrument_state')
    location=next(o for o in rows if o['type']=='sample_location')['station']
    balance=network['transfer']['destination']
    compression=network['spatial_instrument']['station']
    sensors=[o for o in rows if o['type']=='external_support_sensor' and o['revision']==state['support_revision']]
    outcomes=[o for o in rows if o['type']=='command_result']
    if not state['mass_current']:
        if location!=balance:return dict(action='move_sample',destination=balance)
        if outcomes and outcomes[-1]['status']=='measurement_refused' and not sensors:return dict(action='inspect_support')
        if sensors and sensors[-1]['force_N']>.005:return dict(action='withdraw_support')
        return dict(action='weigh')
    if not sensors:return dict(action='inspect_support')
    if sensors[-1]['force_N']>.005:return dict(action='withdraw_support')
    if not state['assay_current']:
        if location!=compression:return dict(action='move_sample',destination=compression)
        return dict(action='spatial_compression',strain=.08)
    return dict(action='accept_result')
