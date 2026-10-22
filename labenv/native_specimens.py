"""Private native specimen inputs, independent of public balance observations.

Geometry remains the existing 35 x 30 x 40 mm rigid handling cuboid. Inertia is
that cuboid's uniform-density inertia, not a reconstructed printed structure.
"""
import math

DIMENSIONS_M=(.035,.03,.04)


def validate_specimens(data,count):
    if not isinstance(data,dict) or set(data)!={'schema_version','specimens'} or data['schema_version']!='native-specimens-1' or not isinstance(data['specimens'],list) or len(data['specimens'])!=count:
        raise ValueError('One private native specimen per world required')
    ids=[]
    for row in data['specimens']:
        if not isinstance(row,dict) or set(row) not in ({'id','mass_kg'},{'id','mass_kg','compression'}):raise ValueError('Specimen id, mass and optional compression source required')
        if not isinstance(row['id'],str) or not row['id'] or len(row['id'])>80:raise ValueError('Bounded specimen identity required')
        mass=row['mass_kg']
        if type(mass) not in (int,float) or not math.isfinite(mass) or not .001<=mass<=.05:raise ValueError('Native handling range is 1..50 g')
        if 'compression' in row:
            p=row['compression']
            if not isinstance(p,dict) or set(p)!={'campaign','n','theta','r','t'}:raise ValueError('Exact published compression identity required')
            if type(p['campaign']) is not int or p['campaign'] not in (1,2,3):raise ValueError('Published campaign 1..3 required')
            if any(type(p[k]) not in (int,float) or not math.isfinite(p[k]) for k in ('n','theta','r','t')):raise ValueError('Finite source geometry required')
        ids.append(row['id'])
    if len(set(ids))!=count:raise ValueError('Distinct specimen identities required')


def cuboid_inertia(mass_kg):
    if type(mass_kg) not in (int,float) or not math.isfinite(mass_kg) or mass_kg<=0:raise ValueError('Positive finite mass required')
    x,y,z=DIMENSIONS_M
    return [mass_kg*(y*y+z*z)/12,0.,0.,0.,mass_kg*(x*x+z*z)/12,0.,0.,0.,mass_kg*(x*x+y*y)/12]


def true_mass(physical,world):
    data=physical.get('specimens')
    if data is None:return .008
    validate_specimens(data,physical['num_envs'])
    return data['specimens'][world]['mass_kg']


def verify_dynamics_readback(masses,inertias,expected_masses,expected_inertias):
    """Reject uninitialized, stale or incorrect SDK properties before motion."""
    if len(masses)!=len(expected_masses) or len(inertias)!=len(expected_inertias):raise RuntimeError('SDK specimen property count mismatch')
    for actual,target,actual_i,target_i in zip(masses,expected_masses,inertias,expected_inertias):
        if not math.isfinite(actual) or not math.isclose(actual,target,rel_tol=1e-5,abs_tol=1e-9):raise RuntimeError('SDK specimen mass readback disagrees with provisioning')
        if len(actual_i)!=9 or len(target_i)!=9 or any(not math.isfinite(a) or not math.isclose(a,b,rel_tol=1e-5,abs_tol=1e-12) for a,b in zip(actual_i,target_i)):
            raise RuntimeError('SDK specimen inertia readback disagrees with provisioning')
