"""Numerical verification, not empirical validation or physical job integration."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--device',default='cpu');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
import warp as wp
wp.config.kernel_cache_dir='/tmp/autolab-hyperelastic-kernels'
from labenv.hyperelastic_process import solve_coupons
base=dict(shear_Pa=4e5,area_m2=1e-4,length_m=.02)
specimens=[dict(**base,force_N=f) for f in (-100.,-40.,-10.,-.001,0.,.001,10.,30.,40.)]
report=dict(status='running',scope=__doc__,device=a.device,checks=[],cases=[],source_sha256={})
def check(name,passed,value=None):report['checks'].append(dict(name=name,passed=bool(passed),value=value))
try:
    results=solve_coupons(specimens,device=a.device)
    # Independent reference: NumPy cubic roots of lambda^3 - p*lambda^2 - 1,
    # versus Warp bisection of the stress balance.
    import numpy as np
    for i,(s,r) in enumerate(zip(specimens,results)):
        roots=np.roots([1.,-s['force_N']/(s['shear_Pa']*s['area_m2']),0.,-1.])
        reference=[float(z.real) for z in roots if abs(z.imag)<1e-10 and z.real>0]
        x=r['stretch'];error=abs(x-reference[0])
        check(f'case_{i}_independent_polynomial_root',len(reference)==1 and error<1e-11,error)
        check(f'case_{i}_force_balance',abs(r['reaction_force_N']-s['force_N'])<1e-10)
        check(f'case_{i}_volume_preservation',abs(x*r['lateral_stretch']**2-1)<1e-12)
        # Work integral from independent composite Simpson quadrature of force
        # over extension, avoiding the solver's algebraic energy expression.
        nodes=np.linspace(1.,x,4097);forces=s['shear_Pa']*s['area_m2']*(nodes-nodes**-2)
        work=s['length_m']*(x-1)/(3*4096)*(forces[0]+forces[-1]+4*sum(forces[1:-1:2])+2*sum(forces[2:-1:2]))
        check(f'case_{i}_work_energy',abs(r['elastic_strain_energy_J']-work)<1e-11)
        report['cases'].append(dict(parameters=s,result=r,independent_stretch=reference[0],quadrature_work_J=float(work)))
    zero=results[4];check('undeformed_energy_and_force',zero['elastic_strain_energy_J']<1e-25 and abs(zero['displacement_m'])<1e-15)
    small=results[5];linear=.001*base['length_m']/(3*base['shear_Pa']*base['area_m2'])
    check('small_strain_limit_E_equals_3mu',abs(small['displacement_m']/linear-1)<1e-4)
    linear_compression=-100*base['length_m']/(3*base['shear_Pa']*base['area_m2'])
    check('finite_strain_departs_from_linear',abs(results[0]['displacement_m']/linear_compression-1)>.1)
    reversed_results=solve_coupons(list(reversed(specimens)),device=a.device)
    check('batch_permutation_independence',all(abs(x['stretch']-y['stretch'])<1e-14 for x,y in zip(results,reversed(reversed_results))))
    for force in (-1000.,1000.,float('nan')):
        rejected=False
        try:solve_coupons([dict(**base,force_N=force)],device=a.device)
        except ValueError:rejected=True
        check('reject_out_of_domain_'+str(force),rejected)
    report['status']='passed' if all(c['passed'] for c in report['checks']) else 'failed'
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    for source in (Path(__file__),ROOT/'labenv/hyperelastic_process.py'):
        (a.output/source.name).write_bytes(source.read_bytes());report['source_sha256'][source.name]=hashlib.sha256(source.read_bytes()).hexdigest()
    (a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['status'],len(report['checks']),'checks',a.output)
if report['status']!='passed':raise SystemExit(1)
