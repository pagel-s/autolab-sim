"""Independent analytical and mesh-refinement checks for tapered axial bars."""
import sys,json,math,hashlib,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.elastic_process import solve_specimens
import warp as wp
specimens=[dict(young_Pa=2e9,area_m2=1e-4,length_m=.1,area_taper=a,force_N=f)
           for a in (0.,.5,2.) for f in (-10.,10.,20.)]
report=dict(status='running',model='1D linear axial elasticity',warp_version=wp.__version__,
            specimens=specimens,checks=[],limitations=['Analytical verification, not experimental validation.',
            'Not nonlinear BEAR mechanics or a robot-coupled contact simulation.'])
try:
    previous=None
    for n in (8,16,32,64):
        start=time.perf_counter();results=solve_specimens(specimens,elements=n)
        errors=[]
        for s,r in zip(specimens,results):
            a=s['area_taper'];c=s['length_m']/(s['young_Pa']*s['area_m2'])*(math.log1p(a)/a if a else 1.)
            exact=s['force_N']*c
            error=abs(r['displacement_m']/exact-1);errors.append(error)
            assert abs(r['elastic_strain_energy_J']-.5*s['force_N']*r['displacement_m'])<1e-12
            assert r['within_declared_small_strain_domain']
        if previous is not None:
            assert max(errors)<max(previous)/3.8,'Expected second-order mesh convergence'
        report['checks'].append(dict(elements=n,seconds=time.perf_counter()-start,max_relative_displacement_error=max(errors),results=results))
        previous=errors
    assert max(errors)<5e-5
    high=solve_specimens([{**specimens[0],'force_N':1e5}])[0]
    assert not high['within_declared_small_strain_domain']
    report.update(status='passed',domain_violation_detected=True)
finally:
    report['source_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),ROOT/'labenv/elastic_process.py')}
    out=ROOT/'reports/elastic-process';out.mkdir(exist_ok=True)
    (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['status'],out,flush=True)
