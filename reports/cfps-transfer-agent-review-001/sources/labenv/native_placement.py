"""Bounded physical loading perturbations and a reference Cartesian regrasp.

These internal skills use measured simulator poses and IK, as does the existing
robot controller. They never write specimen poses or choose a scientific repair.
An agent must request the recovery; all grasp/lift/deposit checks remain active.
"""
from copy import deepcopy
import math


def validate_placement_cases(data,count):
    if (not isinstance(data,dict) or set(data)!={'schema_version','split','cases'}
            or data['schema_version']!='native-placement-cases-1'
            or data['split'] not in ('development','evaluation')
            or not isinstance(data['cases'],list) or len(data['cases'])!=count):
        raise ValueError('One frozen native placement case per world required')
    ids=[]
    for row in data['cases']:
        if not isinstance(row,dict) or set(row)!={'id','placement_offset_x_m'}:
            raise ValueError('Placement id and bounded X offset required')
        value=row['placement_offset_x_m']
        if (not isinstance(row['id'],str) or not row['id'] or len(row['id'])>80
                or type(value)not in(int,float) or not math.isfinite(value) or not 0<=value<=.024):
            raise ValueError('Placement offsets must be finite within 0..24 mm')
        ids.append(row['id'])
    if len(set(ids))!=count:raise ValueError('Distinct placement case identities required')


def displaced_position(position,offset_x_m):
    if (len(position)!=3 or any(type(v)not in(int,float) or not math.isfinite(v) for v in position)
            or type(offset_x_m)not in(int,float) or not math.isfinite(offset_x_m) or not 0<=offset_x_m<=.024):
        raise ValueError('Finite station position and bounded placement offset required')
    result=list(position);result[0]+=offset_x_m
    return result


def recenter_steps(observed_position,nominal_position,station='measurement'):
    """Return internal robot commands; completion requires actual sensor checks."""
    for position in (observed_position,nominal_position):
        if len(position)!=3 or any(type(v)not in(int,float) or not math.isfinite(v) for v in position):
            raise ValueError('Finite observed and destination specimen positions required')
    if (math.dist(observed_position[:2],nominal_position[:2])>.04
            or abs(observed_position[2]-nominal_position[2])>.008):
        raise ValueError('Specimen outside bounded regrasp capture volume')
    def target(position,z):
        point=deepcopy(list(position));point[2]+=z
        return dict(kind='tcp',target_m=point)
    return [dict(kind='feet',value=-.03),dict(kind='fingers',value=.04),
        target(observed_position,.18),target(observed_position,.021),
        dict(kind='fingers',value=0.),dict(kind='check_grasp'),
        target(observed_position,.121),dict(kind='check_lift'),
        target(nominal_position,.14),target(nominal_position,.021),
        dict(kind='fingers',value=.04),target(nominal_position,.18),
        dict(kind='deposit',station=station)]
