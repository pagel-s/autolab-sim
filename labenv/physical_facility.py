"""Configuration boundary for same-world physical mobile workstation transfers.

This validates geometry and route declarations, not their dynamic feasibility.
Physics qualification remains mandatory for every new layout.
"""
import math
from copy import deepcopy

def validate_station_network(config):
    c=deepcopy(config)
    if c.get('schema_version')!='physical-station-network-1':raise ValueError('Unsupported station network')
    def vector(value,n):
        if not isinstance(value,list) or len(value)!=n or any(type(x) not in (int,float) or not math.isfinite(x) for x in value):raise ValueError('Finite coordinate vector required')
    stations=c['stations']
    if len(stations)<2 or len({s['id'] for s in stations})!=len(stations):raise ValueError('At least two uniquely named physical stations required')
    for s in stations:
        for k in ('bench_center_m','bench_size_m','sample_position_m'):vector(s[k],3)
        vector(s['dock_xy_m'],2)
        if min(s['bench_size_m'])<=0:raise ValueError('Positive bench dimensions required')
    by_id={s['id']:s for s in stations}
    for obstacle in c.get('obstacles',[]):
        vector(obstacle['center_m'],3);vector(obstacle['size_m'],3)
        if min(obstacle['size_m'])<=0:raise ValueError('Positive obstacle dimensions required')
    routes=[c['transfer']]+c.get('subsequent_transfers',[])
    previous=None
    for route in routes:
        if route['source'] not in by_id or route['destination'] not in by_id or route['source']==route['destination']:raise ValueError('Transfer must connect different stations')
        if previous is not None and route['source']!=previous:raise ValueError('Sequential transfers must preserve sample custody')
        if not route['waypoints_m']:raise ValueError('Transfer route required')
        for g in route['waypoints_m']:vector(g,2)
        if route['waypoints_m'][-1]!=by_id[route['destination']]['dock_xy_m']:raise ValueError('Route must terminate at destination dock')
        source=by_id[route['source']]
        if route['waypoints_m'][0][0]>=source['dock_xy_m'][0] or route['waypoints_m'][0][1]!=source['dock_xy_m'][1]:raise ValueError('First transfer segment must reverse straight from the source dock')
        previous=route['destination']
    vector(c['transport_tcp_offset_m'],3)
    return c
