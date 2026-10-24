"""Paired S2/particle-contact diagnostics with identical captured implementations.

Only the collider interpolation basis changes. Both cycles keep the original
elastic/plastic materials, packing, timestep, loading, solver budget and measured
height definitions. This is neither the numerical sensitivity matrix nor a
qualified material provider or native laboratory instrument.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent
from labenv.mpm_compression import solve
from labenv.mpm_compression_audit import measured_cycle
from labenv.owned_job_dependency import wait_for_owner


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--after-owner-record',type=Path)
    args=parser.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in ('mpm_compression.py','mpm_compression_kernels.py','mpm_compression_audit.py','gpu_lease.py','owned_job_dependency.py'))]
    for source in sources:(out/source.name).write_bytes(source.read_bytes())
    elastic=dict(id='synthetic-elastic',dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,yield_stress_pa=1e6,max_strain=.25,particle_pitch_m=.0025)
    jobs=[elastic,{**elastic,'id':'synthetic-plastic','yield_stress_pa':1200.}]
    report=dict(status='waiting_for_dependency' if args.after_owner_record else 'waiting_for_gpu_lease',scope=__doc__,
        started_utc=datetime.now(timezone.utc).isoformat(),coordinator_pid=os.getpid(),
        numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,
        ordered_cases=[dict(name='s2-control',collider_basis='S2'),dict(name='particle-contact',collider_basis='pic8')],
        fixed_options=dict(dt_s=1/240,solver_iterations=1000,integration_scheme='pic'),inputs=jobs,cases=[],checks=[],
        source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources})
    def save():
        target=out/'qualification.tmp';target.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');target.replace(out/'qualification.json')
    def guard():
        if any(hashlib.sha256(s.read_bytes()).hexdigest()!=report['source_sha256'][s.name] for s in sources):raise RuntimeError('Paired MPM sources changed while queued or executing')
    def interrupted(signum,_frame):report['interruption_signal']=signum;raise KeyboardInterrupt('Owned contact-basis diagnostic interrupted')
    signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted);watch_owning_parent();save()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True);processes=[]
    try:
        if args.after_owner_record:
            def observed(value):report['dependency']=value;save()
            wait_for_owner(args.after_owner_record,on_observation=observed)
        guard();report['status']='waiting_for_gpu_lease';save();lease.acquire();guard();report.update(status='running',gpu_lease=lease.metadata());save()
        for case in report['ordered_cases']:
            guard();name=case['name'];report['active_case']=name;save()
            result=solve(jobs,out/name,dt=1/240,diagnostics=True,integration_scheme='pic',collider_basis=case['collider_basis'],solver_iterations=1000)
            guard();rows=[r for step in result['solver_diagnostics'] for r in step['reports']];measurements=[]
            if len(result['solver_diagnostics'])!=960 or len(rows)!=960:raise RuntimeError('Every original solver report is required')
            for world in result['worlds']:
                i=world['world'];cycle=measured_cycle(world['frames'],result['dt_s']);snapshot=next(s for s in world['snapshots'] if s['time_s']==2.)
                path=out/name/snapshot['path'];raw=path.read_bytes()
                if hashlib.sha256(raw).hexdigest()!=snapshot['sha256']:raise RuntimeError('Changed actual loaded material snapshot')
                state=json.loads(raw);z=np.asarray(state['positions_m'])[:,2];deformation=np.asarray(state['deformation_gradient']);lo,hi=result['particle_ranges'][i]
                radii=np.asarray(result['particle_radius_m'][lo:hi]);support=radii*np.abs(deformation[:,2,:]).sum(axis=1)
                measurements.append(dict(world=i,material=world['job']['id'],**cycle,
                    loaded_particle_centre_intrusion_above_platen_mm=1000*max(0.,float(z.max())-state['upper_bottom_z_m']),
                    loaded_parcel_extent_intrusion_above_platen_mm=1000*max(0.,float((z+support).max())-state['upper_bottom_z_m']),
                    loaded_snapshot_sha256=snapshot['sha256']))
            report['cases'].append(dict(name=name,collider_basis=case['collider_basis'],process_artifact=name+'/process.json',
                process_sha256=hashlib.sha256((out/name/'process.json').read_bytes()).hexdigest(),reported_solves=len(rows),
                at_iteration_budget=sum(r['iterations']>=1000 for r in rows),largest_reported_l2=max(r['residual_l2']for r in rows),
                largest_reported_linf=max(r['residual_linf']for r in rows),measurements=measurements))
            processes.append(result);save()
        a,b=processes
        fields=('inputs','dt_s','particle_mass_kg','particle_radius_m','model_particle_world','model_body_world','actual_material_readbacks','source_sha256')
        checks=[dict(name='same_'+field,passed=a[field]==b[field]) for field in fields]
        checks.append(dict(name='same_installed_sdk_implementation',passed={k:v['sha256']for k,v in a['sdk_sources'].items()}=={k:v['sha256']for k,v in b['sdk_sources'].items()}))
        checks.append(dict(name='only_recorded_solver_setting_changed_is_collider_basis',passed=[k for k in a['config']if a['config'][k]!=b['config'][k]]==['collider_basis'] and a['config']['collider_basis']=='S2'and b['config']['collider_basis']=='pic8'))
        report.update(checks=checks,status='diagnostics_executed_unqualified' if all(c['passed']for c in checks) else 'failed_comparison_integrity',
            limits=['Same-source paired contact diagnostic only; it does not replace timestep, resolution, duplicate-world and recovery qualification.',
                    'Particle/parcel intrusion and solver residuals are diagnostic observations, not new acceptance definitions.',
                    'Signed platen work includes numerical dissipation, gravity and kinetic effects; not automatically plastic dissipation.'])
        if not all(c['passed']for c in checks):raise RuntimeError('Paired contact diagnostic comparison integrity failed')
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:lease.close();report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    print('MPM CONTACT BASIS',report['status'],[(c['name'],c['at_iteration_budget'])for c in report['cases']],flush=True)


if __name__=='__main__':main()
