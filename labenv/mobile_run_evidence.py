"""Preserve observed motion facts even when scientific qualification fails.

Missing evidence stays absent. This does not infer safety or change a run score.
"""
from copy import deepcopy
import math


def preserve_motion_evidence(report, namespace):
    backend = namespace.get('backend')
    steps = getattr(backend, 'physics_steps', None)
    if type(steps) is int and steps >= 0:
        report['physics_steps'] = steps
    peak = namespace.get('peak')
    if type(peak) in (int, float) and math.isfinite(peak) and peak >= 0:
        report['peak_obstacle_contact_N'] = peak
    pickup = namespace.get('pickup_result')
    if isinstance(pickup, dict):
        report['pickup_transfer'] = deepcopy(pickup)
    physical = namespace.get('physical_backend')
    if physical is not None and hasattr(physical, 'sample_station'):
        # None means no verified station custody, e.g. a specimen held in transit.
        report['final_sample_station'] = physical.sample_station
    return report
