"""Configuration boundary for same-world physical mobile workstation transfers.

This validates geometry and route declarations, not their dynamic feasibility.
Physics qualification remains mandatory for every new layout.
"""
import math
import re
from copy import deepcopy

def validate_station_network(config):
    c=deepcopy(config)
    if c.get('schema_version')!='physical-station-network-1':raise ValueError('Unsupported station network')
    def vector(value,n):
        if not isinstance(value,list) or len(value)!=n or any(type(x) not in (int,float) or not math.isfinite(x) for x in value):raise ValueError('Finite coordinate vector required')
    stations=c['stations']
    if 'dock_staging_clearance_m' in c:
        value=c['dock_staging_clearance_m']
        if type(value)not in(int,float) or not math.isfinite(value) or not .15<=value<=.6:raise ValueError('Bounded qualified dock staging clearance required')
    if 'environment_spacing_m' in c:
        value=c['environment_spacing_m']
        if type(value)not in(int,float) or not math.isfinite(value) or not .5<=value<=50:raise ValueError('Finite native world spacing within .5..50 m required')
        if c.get('room'):
            vector(c['room'].get('size_m'),2)
            if min(c['room']['size_m'])<=0 or value<max(c['room']['size_m']):raise ValueError('Native room worlds must not overlap')
    if 'contact_partners' in c:
        names=c['contact_partners']
        if (not isinstance(names,list) or not 1<=len(names)<=32
                or any(not isinstance(name,str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:/[A-Za-z][A-Za-z0-9_]*){0,3}',name) for name in names)
                or len(set(names))!=len(names)):
            raise ValueError('Bounded distinct root collider names required')
    if 'observer_camera' in c:
        for field in ('eye_m','target_m'):vector(c['observer_camera'][field],3)
        if math.dist(c['observer_camera']['eye_m'],c['observer_camera']['target_m'])<.1:raise ValueError('Distinct observer eye and target required')
        resolution=c['observer_camera'].get('resolution_px',[640,480])
        if not isinstance(resolution,list) or len(resolution)!=2 or any(type(x) is not int or not 320<=x<=1920 for x in resolution):raise ValueError('Bounded integer observer resolution required')
    if len(stations)<2 or len({s['id'] for s in stations})!=len(stations):raise ValueError('At least two uniquely named physical stations required')
    for s in stations:
        for k in ('bench_center_m','bench_size_m','sample_position_m'):vector(s[k],3)
        vector(s['dock_xy_m'],2)
        if min(s['bench_size_m'])<=0:raise ValueError('Positive bench dimensions required')
        for field in ('placement_retract_offset_m','pickup_approach_offset_m'):
            if field in s:
                value=s[field]
                if type(value)not in(int,float) or not math.isfinite(value) or not .10<=value<=.25:raise ValueError('Station retraction/approach clearance must be finite and within 0.10..0.25 m')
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
