"""Declared machine-motion alternatives for a rejected synthetic compression job.

These are development protocols, not validated material tests. They never change
the material, contact law, numerical acceptance limits or accumulated work zero.
The smooth seated protocol is position controlled, not a measured-force preload.
"""
from copy import deepcopy
import math


_PROTOCOLS = {
    'original-linear': dict(warmup_s=.2, approach_s=0., dwell_s=0., load_s=.5,
                            hold_s=.4, return_s=.5, settle_s=.4, smooth=False),
    'slower-linear': dict(warmup_s=.2, approach_s=0., dwell_s=0., load_s=1.,
                          hold_s=.4, return_s=1., settle_s=.4, smooth=False),
    'slowest-linear': dict(warmup_s=.2, approach_s=0., dwell_s=0., load_s=2.,
                           hold_s=.4, return_s=2., settle_s=.4, smooth=False),
    'seated-smooth': dict(warmup_s=.2, approach_s=.2, dwell_s=.1, load_s=.5,
                          hold_s=.4, return_s=.4, settle_s=.2, smooth=True),
}
PROTOCOL_IDS = tuple(_PROTOCOLS)


def protocol_spec(protocol_id):
    if protocol_id not in _PROTOCOLS:
        raise ValueError('Only the predeclared contact protocol matrix is allowed')
    spec = dict(schema_version='native-contact-protocol-1', protocol_id=protocol_id,
                **deepcopy(_PROTOCOLS[protocol_id]))
    start = sum(spec[k] for k in ('warmup_s', 'approach_s', 'dwell_s', 'load_s'))
    spec.update(total_s=sum(spec[k] for k in ('warmup_s', 'approach_s', 'dwell_s',
                                             'load_s', 'hold_s', 'return_s', 'settle_s')),
                hold_start_s=start, hold_end_s=start + spec['hold_s'],
                hold_sample_window_s=[start + .15, start + .35],
                work_reference='initial state; all approach, seating and contact work retained',
                control_mode='position trajectory; no force-controlled preload',
                material_or_acceptance_changed=False)
    # Decimal construction is only metadata: it avoids an accidental 121st frame
    # when summing the declared 2 s protocol with binary floating point.
    for key in ('total_s', 'hold_start_s', 'hold_end_s'):
        spec[key] = round(spec[key], 12)
    spec['hold_sample_window_s'] = [round(x, 12) for x in spec['hold_sample_window_s']]
    return spec


def validate_protocol(spec):
    if not isinstance(spec, dict) or spec != protocol_spec(spec.get('protocol_id')):
        raise ValueError('Protocol must exactly equal a declared immutable motion specification')
    return deepcopy(spec)


def _blend(x, smooth):
    x = min(1., max(0., x))
    return x*x*x*(10. + x*(-15. + 6.*x)) if smooth else x


def position_at(t, initial, seat, final, spec):
    """Absolute platen centre. No specimen node is prescribed by this function."""
    spec = validate_protocol(spec)
    if not all(type(v) in (int, float) and math.isfinite(v) for v in (t, initial, seat, final)):
        raise ValueError('Finite physical clock and platen centres required')
    if not initial > seat > final:
        raise ValueError('Approach, nominal contact and final compression must be ordered')
    t -= spec['warmup_s']
    if t <= 0.:
        return float(initial)
    if spec['approach_s']:
        if t < spec['approach_s']:
            return initial + (seat-initial)*_blend(t/spec['approach_s'], spec['smooth'])
        t -= spec['approach_s']
        if t < spec['dwell_s']:
            return float(seat)
        t -= spec['dwell_s']
        load_initial = seat
    else:
        load_initial = initial
    if t < spec['load_s']:
        return load_initial + (final-load_initial)*_blend(t/spec['load_s'], spec['smooth'])
    t -= spec['load_s']
    if t < spec['hold_s']:
        return float(final)
    t -= spec['hold_s']
    if t < spec['return_s']:
        return final + (initial-final)*_blend(t/spec['return_s'], spec['smooth'])
    return float(initial)
