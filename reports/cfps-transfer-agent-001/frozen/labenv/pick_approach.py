"""Authored direct pickup only when already at the station's verified retreat.

Does not plan a route from elsewhere, move a body, or relax physical checks.
Scenario authors must opt in for a station whose retreat-to-approach path has
been physically qualified. Otherwise the configured transit remains unchanged.
"""
from math import dist

def pick_transit(profile, default_transit, tcp, retreat):
    if (profile.get('direct_pick_from_retreat',False) and retreat is not None
            and dist(tcp,retreat)<=.008):
        return []
    return profile.get('pick_transit',default_transit)
