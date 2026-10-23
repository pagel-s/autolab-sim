"""Public-sensor instrument reference policy; no private target mass is read."""


def command(observation,recorded=True):
    rows=observation['observations'];state=next(r for r in rows if r['type']=='instrument_state')
    sensors=[r for r in rows if r['type']=='external_support_sensor' and r['revision']==state['support_revision']]
    if not state['mass_current']:
        outcomes=[r for r in rows if r['type']=='command_result']
        if outcomes and outcomes[-1]['status']=='measurement_refused' and not sensors:return dict(action='inspect_support')
        if sensors and sensors[-1]['force_N']>.001:return dict(action='withdraw_support')
        return dict(action='weigh')
    if not sensors:return dict(action='inspect_support')
    comparison=sensors[-1].get('measured_load_comparison',{})
    fraction=comparison.get('fraction_of_observed_vertical_load_outside_balance')
    if fraction is not None and fraction>.02:return dict(action='withdraw_support')
    if not state['assay_current']:return dict(action='compression_test') if recorded else dict(action='elastic_test',force_N=-30.)
    return dict(action='accept_result')
