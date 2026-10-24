"""Verify nonlinear GPU jobs in contact-loaded fixtures, separately from delivery."""
import argparse
import hashlib
import json
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('run',type=Path);a=p.parse_args()
raw=(a.run/'qualification.json').read_bytes();r=json.loads(raw);checks=[]
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
check('physical_gpu_fixture_completion',r.get('status')=='balance_passed' and r.get('num_envs')==4 and r.get('gpu_dynamics_enabled') is True)
check('nonlinear_provider_selected',r.get('process_provider')=='hyperelastic')
check('partitioned_physical_contacts',r.get('contact_matrix_shape')==[4,1,5,3])
check('four_world_records',len(r.get('worlds',[]))==4 and {w['id'] for w in r.get('worlds',[])}==set(range(4)))
for w in r.get('worlds',[]):
    masses=[e for e in w['events'] if e.get('outcome')=='mass']
    assays=[e for e in w['events'] if e.get('outcome')=='assay']
    submitted=[e for e in w['events'] if e.get('outcome')=='assay_submitted']
    check(f'world_{w["id"]}_fresh_contact_mass',len(masses)==2 and masses[-1]['revision']==1 and abs(masses[-1]['mass_kg']/.008-1)<.05)
    check(f'world_{w["id"]}_loaded_nonlinear_job',len(assays)==len(submitted)==1 and assays[0]['result']['provider']=='warp_incompressible_neohookean_uniaxial_v1' and w['scientific_evaluation']['scientifically_valid'])
    if len(assays)==len(submitted)==1:
        s=submitted[0]['parameters'];v=assays[0]['result'];x=v['stretch']
        force=s['shear_Pa']*s['area_m2']*(x-x**-2)
        check(f'world_{w["id"]}_independent_constitutive_balance',abs(force-s['force_N'])<1e-9 and abs(x*v['lateral_stretch']**2-1)<1e-12 and .5<=x<=1.5)
check('source_snapshots',bool(r.get('source_sha256')) and all((a.run/name).exists() and hashlib.sha256((a.run/name).read_bytes()).hexdigest()==sha for name,sha in r.get('source_sha256',{}).items()))
source=Path(__file__).read_bytes();(a.run/Path(__file__).name).write_bytes(source)
result=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,
    qualification_sha256=hashlib.sha256(raw).hexdigest(),audit_source_sha256=hashlib.sha256(source).hexdigest(),
    scope='Four contact-loaded instrument fixtures and nonlinear GPU microbatches. No robot delivery, deformable-contact or empirical validation claim.')
(a.run/'coupling-audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(result['status'],len(checks),'nonlinear coupling checks')
raise SystemExit(0 if result['status']=='passed' else 1)
