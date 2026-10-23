"""Pre-inference physical case banks with separate public uncertainty contracts.

Declared stratified uniform mounting tolerances are engineering assumptions, not
estimated real-laboratory frequencies. Seeds, realized cases and evaluation inputs
never enter the model's public contract.
"""
from copy import deepcopy
import math
import random
import re
from .native_scientific_plan import validate_physical_cases


def generate_cases(public,seed,*,split,prefix):
    if type(seed)is not int or not 0<=seed<2**63:raise ValueError('Explicit bounded integer sampler seed required')
    if not isinstance(public,dict)or set(public)!={'id','description','uncertainty','sampler','unit','strata'}or public['uncertainty']!='fixture_mount_height' or public['sampler']!='stratified_uniform' or public['unit']!='m':
        raise ValueError('Explicit physical uncertainty contract required')
    if(not isinstance(public['id'],str)or not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,63}',public['id'])
        or not isinstance(prefix,str)or not re.fullmatch('[A-Za-z][A-Za-z0-9_-]{0,63}',prefix)
        or not isinstance(public['description'],str)or len(public['description'])>1000):raise ValueError('Bounded named uncertainty profile required')
    rng=random.Random(seed);heights=[]
    if not isinstance(public['strata'],list)or not 1<=len(public['strata'])<=4:raise ValueError('One to four declared strata required')
    for row in public['strata']:
        if(set(row)!={'lower','upper','count'}or type(row['count'])is not int or not 1<=row['count']<=4
            or any(type(row[k])not in(int,float)or not math.isfinite(row[k])for k in('lower','upper'))
            or not -.002<=row['lower']<row['upper']<=.0005):raise ValueError('Declared native mounting domain required')
        heights.extend(rng.uniform(row['lower'],row['upper'])for _ in range(row['count']))
    if len(heights)!=4:raise ValueError('Four independent furnished rooms required by this reservation profile')
    rng.shuffle(heights)
    cases=dict(schema_version='native-physical-cases-1',split=split,cases=[dict(id=prefix+f'-{i:02d}',support_height_delta_m=value)for i,value in enumerate(heights)])
    validate_physical_cases(cases,4);return cases


def validate_reservation(data,previous_cases=None):
    if not isinstance(data,dict)or set(data)!={'schema_version','world_count','profiles','evaluation'}or data['schema_version']!='program-rehearsal-reservation-1'or type(data['world_count'])is not int or data['world_count']!=4:
        raise ValueError('Explicit four-room rehearsal reservation required')
    profiles=data['profiles']
    if not isinstance(profiles,list)or not 1<=len(profiles)<=4:raise ValueError('One to four frozen rehearsal profiles required')
    ids=set();case_ids=set();values=set()
    for row in profiles+[data['evaluation']]:
        if not isinstance(row,dict)or set(row)!={'public','seed','prefix','cases'}:raise ValueError('Frozen sampling declaration and realized cases required')
        public=row['public'];evaluation=row is data['evaluation'];split='evaluation'if evaluation else'development'
        if public['id']in ids:raise ValueError('Duplicate physical uncertainty profile')
        ids.add(public['id'])
        expected=generate_cases(public,row['seed'],split=split,prefix=row['prefix'])
        if row['cases']!=expected:raise ValueError('Cases differ from the frozen sampler declaration')
        for case in expected['cases']:
            if case['id']in case_ids or case['support_height_delta_m']in values:raise ValueError('Case identities and physical realizations must be disjoint')
            case_ids.add(case['id']);values.add(case['support_height_delta_m'])
    if previous_cases is not None:
        validate_physical_cases(previous_cases,len(previous_cases['cases']))
        if case_ids&{c['id']for c in previous_cases['cases']}or values&{c['support_height_delta_m']for c in previous_cases['cases']}:
            raise ValueError('An older reserved/observed case may not be renamed into a fresh campaign')
    return deepcopy(data)


def public_profiles(data):
    validate_reservation(data)
    return [deepcopy(row['public'])for row in data['profiles']]
