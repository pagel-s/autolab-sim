"""Read-only paired diagnostic review; no simulator or production integrator."""
from datetime import datetime,timezone
import hashlib
import json
import math
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parents[2]
FOLDER=ROOT/'reports/mpm-contact-basis-paired-002'
checks=[];inputs={};measurements={};processes=[]
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
def read(path,expected=None):
    path=Path(path).resolve()
    if not path.is_relative_to(FOLDER):raise ValueError('Escaping diagnostic evidence')
    raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
    if expected is not None and digest!=expected:raise ValueError('Changed evidence '+str(path))
    inputs[str(path.relative_to(ROOT))]=digest
    return raw
def close(a,b):return math.isfinite(a)and math.isfinite(b)and abs(a-b)<1e-9

q=json.loads(read(FOLDER/'qualification.json'))
check('completed_paired_diagnostic_without_qualification_claim',q['status']=='diagnostics_executed_unqualified'and q['numerically_qualified']is False and q['integrated_native_instrument']is False and q['empirically_validated']is False)
check('original_case_order_and_solver_budget',q['ordered_cases']==[dict(name='s2-control',collider_basis='S2'),dict(name='particle-contact',collider_basis='pic8')]and q['fixed_options']==dict(dt_s=1/240,solver_iterations=1000,integration_scheme='pic')and[name['name']for name in q['cases']]==['s2-control','particle-contact'])
for name,digest in q['source_sha256'].items():read(FOLDER/name,digest)
for case in q['cases']:
    name=case['name'];base=FOLDER/name;r=json.loads(read(FOLDER/case['process_artifact'],case['process_sha256']));processes.append(r)
    for source,digest in r['source_sha256'].items():read(base/source,digest)
    for source,meta in r['sdk_sources'].items():read(base/'mpm-sdk-sources'/source,meta['sha256'])
    check(name+'-complete_executed_cycles',r['status']=='executed_unqualified'and r['steps']==960 and r['world_count']==2 and r['dt_s']==1/240 and r['inputs']==q['inputs'])
    rows=[v for frame in r['solver_diagnostics']for v in frame['reports']]
    check(name+'-all_original_solver_reports',len(r['solver_diagnostics'])==len(rows)==case['reported_solves']==960 and sum(row['iterations']>=1000 for row in rows)==case['at_iteration_budget']and all(math.isfinite(row[k])for row in rows for k in('residual_l2','residual_linf'))and max(row['residual_l2']for row in rows)==case['largest_reported_l2']and max(row['residual_linf']for row in rows)==case['largest_reported_linf'])
    results=[]
    for i,world in enumerate(r['worlds']):
        prefix=name+f'-world-{i}';frames=world['frames'];dt=r['dt_s']
        check(prefix+'-complete_finite_time_force_height_pose_records',len(frames)==961 and all(close(f['time_s'],j*dt)and all(math.isfinite(f[k])for k in('upper_reaction_N','upper_bottom_z_m','material_height_m','minimum_particle_surface_z_m'))and abs(f['upper_bottom_z_m']-f['commanded_upper_bottom_z_m'])<=1e-7 for j,f in enumerate(frames)))
        loading=0.;returned=0.
        for before,after in zip(frames,frames[1:]):
            displacement=before['upper_bottom_z_m']-after['upper_bottom_z_m']
            if displacement>0:loading+=after['upper_reaction_N']*displacement
            elif displacement<0:returned-=after['upper_reaction_N']*displacement
        height=frames[120]['material_height_m']
        values=dict(loading_work_J=loading,returned_work_J=returned,net_platen_work_J=loading-returned,
                    residual_height_strain=(height-frames[-1]['material_height_m'])/height,
                    maximum_compressive_reaction_N=max(f['upper_reaction_N']for f in frames),
                    minimum_surface_z_m=min(f['minimum_particle_surface_z_m']for f in frames))
        check(prefix+'-cycle_summary_recomputed_without_production_integrator',all(close(values[k],world['work'][k])for k in('loading_work_J','returned_work_J','net_platen_work_J'))and all(close(values[k],world[k])for k in('residual_height_strain','maximum_compressive_reaction_N','minimum_surface_z_m')))
        check(prefix+'-complete_snapshot_schedule',[s['step']for s in world['snapshots']]==[0,120,240,360,480,600,720,960])
        for snapshot in world['snapshots']:
            state=json.loads(read(base/snapshot['path'],snapshot['sha256']));positions=np.asarray(state['positions_m']);deformation=np.asarray(state['deformation_gradient']);lo,hi=r['particle_ranges'][i];radii=np.asarray(r['particle_radius_m'][lo:hi]);extent=radii*np.abs(deformation[:,2,:]).sum(axis=1);z=positions[:,2]
            good=positions.shape==(hi-lo,3)and deformation.shape==(hi-lo,3,3)and np.isfinite(positions).all()and np.isfinite(deformation).all()and(np.linalg.det(deformation)>0).all()
            check(prefix+f'-snapshot-{snapshot["step"]}-actual_material_parcels',good and state['world']==i and state['step']==snapshot['step']and close(float((z+extent).max()-(z-extent).min()),frames[snapshot['step']]['material_height_m']))
            if snapshot['step']==480:
                values.update(loaded_particle_centre_intrusion_above_platen_mm=1000*max(0.,float(z.max())-state['upper_bottom_z_m']),loaded_parcel_extent_intrusion_above_platen_mm=1000*max(0.,float((z+extent).max())-state['upper_bottom_z_m']))
        reported=case['measurements'][i]
        check(prefix+'-diagnostic_measurements_match_original_records',reported['world']==i and reported['material']==world['job']['id']and all(close(v,reported[k])for k,v in values.items()))
        results.append(values)
    measurements[name]=results
a,b=processes
for field in('inputs','dt_s','particle_mass_kg','particle_radius_m','model_particle_world','model_body_world','actual_material_readbacks','source_sha256'):
    check('identical_'+field,a[field]==b[field])
check('identical_installed_solver_implementation',{k:v['sha256']for k,v in a['sdk_sources'].items()}=={k:v['sha256']for k,v in b['sdk_sources'].items()})
check('only_recorded_solver_setting_changed_is_contact_basis',[k for k in a['config']if a['config'][k]!=b['config'][k]]==['collider_basis']and a['config']['collider_basis']=='S2'and b['config']['collider_basis']=='pic8')
result=dict(status='diagnostic_evidence_verified'if all(c['passed']for c in checks)else'failed_evidence_review',recorded_utc=datetime.now(timezone.utc).isoformat(),scope=__doc__,numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,checks=checks,recomputed_measurements=measurements,input_sha256=inputs,review_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),limits=['Paired diagnostic only. Original recovery, timestep, resolution and duplicate-world acceptance still require the full independent matrix.','Parcel extent and particle-centre intrusion are distinct observations, not new acceptance criteria.','Net platen work is not automatically plastic dissipation or empirical energy absorption.'])
(Path(__file__).parent/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(result['status'],len(checks),'checks')
if not all(c['passed']for c in checks):raise RuntimeError('Diagnostic evidence review failed')
