"""Independent bounded duplicate-elastic contact-capacity cycle assessment.

No production solver or work integration is imported. This is a comparison of
contact discretizations, not full numerical, plasticity or empirical validation.
"""
import hashlib
import json
import math
from pathlib import Path


def measure(frames,dt):
    if dt!=1/240 or len(frames)!=961:raise ValueError('Complete predeclared four-second cycle required')
    work=0.;peak=-math.inf
    for i,row in enumerate(frames):
        fields=('time_s','upper_bottom_z_m','upper_reaction_N','material_height_m','platen_readback_error_m','minimum_particle_surface_z_m')
        if any(type(row.get(k))not in(int,float)or not math.isfinite(row[k])for k in fields):raise ValueError('Finite native observations required')
        if abs(row['time_s']-i*dt)>1e-12 or abs(row['platen_readback_error_m'])>1e-7:raise ValueError('Actual native time/pose readback mismatch')
        t=i*dt
        z=.044 if t<=.5 or t>=3 else .044-.014*(t-.5)if t<=1.5 else .030 if t<=2 else .030+.014*(t-2)
        if abs(row['upper_bottom_z_m']-z)>1e-7:raise ValueError('Native cycle differs from unchanged platen trajectory')
        peak=max(peak,row['upper_reaction_N'])
        if i:
            delta=frames[i-1]['upper_bottom_z_m']-row['upper_bottom_z_m']
            if delta>0:work+=row['upper_reaction_N']*delta
    h0=frames[120]['material_height_m']
    if h0<=0:raise ValueError('Positive material extent required')
    return dict(peak_force_N=peak,loading_work_J=work,residual_height_strain=(h0-frames[-1]['material_height_m'])/h0,
                minimum_surface_z_m=min(x['minimum_particle_surface_z_m']for x in frames))


def assess(folder):
    folder=Path(folder).resolve();checks=[];cases={};error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    try:
        report=json.loads((folder/'run.json').read_text());design=json.loads((folder/'design.json').read_text())
        check('exact_predeclared_bounded_scope',design['bases']==['pic8','pic']and design['worlds']==2 and design['solver_iterations']==5000
              and design['particle_pitch_m']==.005/3 and design['duplicate_peak_relative_limit']==.02 and design['dt_s']==1/240
              and design['young_pa']==50000. and design['yield_stress_pa']==1e6 and design['poisson']==.3
              and design['mass_kg']==.008 and design['dimensions_m']==[.035,.03,.04])
        check('no_broader_qualification_claim',report['numerically_qualified']is False and report['empirically_validated']is False and report['integrated_native_instrument']is False)
        check('both_actual_cycles',len(report['cases'])==2 and[r['basis']for r in report['cases']]==['pic8','pic'])
        for row in report['cases']:
            basis=row['basis'];path=folder/row['artifact'];raw=path.read_bytes();check(basis+'_native_result_bytes',hashlib.sha256(raw).hexdigest()==row['sha256']);r=json.loads(raw)
            owner=json.loads((folder/(basis+'-worker')/'owner.json').read_text())
            check(basis+'_owned_native_worker_exited_cleanly',owner['status']=='exited'and owner['returncode']==0 and owner['stopped']is True
                  and not owner.get('interruption_signal')and owner.get('termination_signal')is None
                  and owner['command'][-4:]==['--worker-basis',basis,'--output',str(folder)])
            check(basis+'_two_complete_separate_native_worlds',r['status']=='executed_unqualified'and r['world_count']==2 and len(r['worlds'])==2 and r['steps']==960 and r['config']['separate_worlds']is True)
            check(basis+'_exact_solver_and_discretization',r['config']['solver']=='gs'and r['resolved_rheology_solvers']==['gs']and r['config']['collider_basis']==basis
                  and r['config']['max_iterations']==5000 and r['config']['tolerance']==1e-7 and r['config']['voxel_size_m']==2*design['particle_pitch_m']
                  and r['config']['integration_scheme']=='pic'and r['config']['strain_basis']=='P1d'and r['config']['velocity_basis']=='B2')
            metrics=[]
            for world in range(2):
                w=r['worlds'][world];job=w['job'];lo,hi=r['particle_ranges'][world]
                expected=dict(id='capacity-elastic-'+str(world),dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,yield_stress_pa=1e6,max_strain=.25,particle_pitch_m=.005/3)
                check(basis+f'_world{world}_exact_material_and_identity',job==expected==r['inputs'][world]and r['model_particle_world'][lo:hi]==[world]*(hi-lo)
                      and abs(sum(r['particle_mass_kg'][lo:hi])-.008)<1e-7 and r['model_body_world'][r['upper_body_ids'][world]]==world)
                check(basis+f'_world{world}_actual_material_readbacks',all(len(r['actual_material_readbacks'][key])==r['particle_count']and
                    all(abs(v-target)<=max(1e-6,abs(target)*1e-6)for v in r['actual_material_readbacks'][key][lo:hi])for key,target in
                    [('young_modulus',50000.),('poisson_ratio',.3),('yield_stress',1e6),('yield_pressure',1e10),('friction',0.),('damping',0.)]))
                m=measure(w['frames'],r['dt_s']);metrics.append(m)
                check(basis+f'_world{world}_own_actual_finite_load',m['peak_force_N']>.1 and abs(m['loading_work_J'])<10 and m['minimum_surface_z_m']>=-r['config']['voxel_size_m'])
                check(basis+f'_world{world}_raw_summary_reconstructs',abs(m['peak_force_N']-w['maximum_compressive_reaction_N'])<1e-9
                      and abs(m['loading_work_J']-w['work']['loading_work_J'])<1e-10 and abs(m['residual_height_strain']-w['residual_height_strain'])<1e-9)
            difference=abs(metrics[0]['peak_force_N']-metrics[1]['peak_force_N'])/max(abs(metrics[0]['peak_force_N']),1e-6)
            residuals=[q for step in r.get('solver_diagnostics',[])for q in step['reports']]
            cases[basis]=dict(worlds=metrics,duplicate_peak_relative_difference=difference,original_duplicate_control_passed=difference<.02,
                residual_reports=len(residuals),outside_configured_tolerance=sum(q['residual_l2']>=1e-7 or q['residual_linf']>=1e-7 for q in residuals),
                max_residual_linf=max((q['residual_linf']for q in residuals),default=None))
            check(basis+'_complete_actual_residual_reports',len(residuals)==960)
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError)as exc:error=repr(exc);check('complete_readable_comparison',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    return dict(status='comparison_execution_verified'if passed else'not_qualified',execution_integrity_passed=passed,checks=checks,comparisons=cases,error=error,
                numerically_qualified=False,plasticity_qualified=False,empirically_validated=False,integrated_native_instrument=False,
                mechanistic_fix_established=False,scope=__doc__)
