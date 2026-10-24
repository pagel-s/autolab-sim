"""Independent sensitivity/energy checks of real GPU spatial compression traces.

Not experimental calibration. Refinement and constitutive sensitivity checks
apply only to this bounded synthetic elastic coupon and prescribed loading.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent
from labenv.spatial_fem import elastic_evidence


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    files=[Path(__file__),ROOT/'scripts/qualify_spatial_compression.py',ROOT/'labenv/spatial_fem.py',ROOT/'labenv/spatial_platen.py']
    for p in files:(out/p.name).write_bytes(p.read_bytes())
    report=dict(status='waiting_for_gpu_lease',scope=__doc__,checks=[],cases=[],source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    def save():
        tmp=out/'qualification.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'qualification.json')
    def interrupted(*_):raise KeyboardInterrupt('Spatial suite interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock');child=None
    try:
        save();lease.acquire();report.update(status='running',gpu_lease=lease.metadata());save()
        for name,extra in [('baseline',[]),('time-refined',['--substeps','16']),('stiffer',['--young-pa','100000']),('mesh-refined',['--cells','8'])]:
            command=[str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'),'-u',str(ROOT/'scripts/qualify_spatial_compression.py'),'--output',str(out/name),*extra]
            with (out/(name+'.log')).open('wb') as log:
                child=subprocess.Popen(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,**lease.child_options())
                report['cases'].append(dict(name=name,pid=child.pid,command=command));save();code=child.wait()
            report['cases'][-1]['returncode']=code;save()
            if code:raise RuntimeError('Spatial case failed: '+name)
        import numpy as np
        traces={};qualifications={}
        checks=[]
        for row in report['cases']:
            name=row['name'];q=json.loads((out/name/'qualification.json').read_text());raw=(out/name/'spatial-trace.json').read_bytes();trace=json.loads(raw)
            qualifications[name]=q;traces[name]=trace
            checks.append((name+'_source_and_trace_binding',q['trace_sha256']==hashlib.sha256(raw).hexdigest() and all(q['source_sha256'][str(p.relative_to(ROOT))]==report['source_sha256'][str(p.relative_to(ROOT))] for p in files[1:])))
            checks.append((name+'_development_physics_checks',q['status']=='passed' and all(c['passed'] for c in q['checks'])))
            fs=trace['frames'];hold=[f for f in fs if .85<=f['time_s']<=1.05]
            equilibrium=max(abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/max(abs(f['upper_reaction_N'][2]),1e-6) for f in hold)
            checks.append((name+'_independent_platen_force_equilibrium',equilibrium<.02))
            errors=[]
            for f in fs:
                a=elastic_evidence(trace['rest_positions_m'],f['positions_m'],trace['tetrahedra'],q['material']['young_pa'],q['material']['poisson'])
                errors.append(abs(a['energy_J']-f['energy_J']))
            checks.append((name+'_energy_recomputed_from_actual_3d_nodes',max(errors)<1e-9))
            load=[f for f in fs if f['time_s']<=1.05]
            sparse_work=sum(.5*(a['upper_reaction_N'][2]+b['upper_reaction_N'][2])*(a['upper_platen_center_m'][2]-b['upper_platen_center_m'][2]) for a,b in zip(load,load[1:]))
            work=load[-1]['external_platen_work_J']
            energy=np.mean([f['energy_J'] for f in hold]);ratio=work/energy
            checks.append((name+'_loading_work_matches_spatial_elastic_energy',.8<ratio<1.2))
            row.update(mean_hold_force_N=float(np.mean([f['upper_reaction_N'][2] for f in hold])),force_balance_relative_error=equilibrium,
                loading_work_J=float(work),sparse_observer_work_estimate_J=float(sparse_work),
                work_acquisition='GPU contact-force work integrated at every actual solver substep; observer frames are not a work sensor',
                mean_hold_energy_J=float(energy),work_energy_ratio=float(ratio),trace_sha256=q['trace_sha256'])
        rows={r['name']:r for r in report['cases']};baseline=rows['baseline']['mean_hold_force_N']
        sensitivity={key:rows[key]['mean_hold_force_N']/baseline for key in ('time-refined','stiffer','mesh-refined')}
        checks.extend([('time_step_refinement_within_five_percent',abs(sensitivity['time-refined']-1)<.05),
            ('double_elastic_modulus_produces_double_force_within_ten_percent',abs(sensitivity['stiffer']/2-1)<.1),
            ('mesh_refinement_within_fifteen_percent',abs(sensitivity['mesh-refined']-1)<.15)])
        report.update(status='passed' if all(p for _,p in checks) else 'failed',checks=[dict(name=n,passed=bool(p)) for n,p in checks],force_ratios=sensitivity,
            limitations='Numerical/contact consistency only. No experimental calibration, fracture, plasticity, architected lattice or room instrument integration.')
        save();print(json.dumps(report,indent=2),flush=True)
    except BaseException as exc:report.update(status='failed',error=repr(exc));save();raise
    finally:
        if child is not None and child.poll() is None:
            child.send_signal(signal.SIGINT)
            try:child.wait(timeout=30)
            except subprocess.TimeoutExpired:child.kill();child.wait()
        lease.close();save()


if __name__=='__main__':main()
