"""Independent, fail-closed assessment of the cyclic MPM numerical matrix.

No simulator, production work integrator or runner scoring is imported. A pass
establishes only the declared synthetic numerical controls; never empirical
fidelity, plastic dissipation accounting or native laboratory integration.
"""
import hashlib
import json
import math
from pathlib import Path

import numpy as np


def _number(value):
    return type(value) in (int, float) and math.isfinite(value)


def _close(a, b, tolerance=1e-9):
    return _number(a) and _number(b) and abs(a-b) <= tolerance


def solver_configuration_matches(config,options,particle_pitch):
    mode=options.get('rheology_solver','gs-batched')
    if type(mode)is not str or mode not in ('gs-batched','gs','jacobi'):return False
    expected=dict(voxel_size_m=2*particle_pitch,separate_worlds=True,grid_type='fixed',grid_padding=3,max_iterations=options['solver_iterations'],tolerance=1e-7,
        solver=mode,gravity_m_s2=[0.,0.,-9.81],velocity_basis='B2',strain_basis='P1d',air_drag=1.,warmstart_mode='particles',
        integration_scheme=options['integration_scheme'],collider_basis=options['collider_basis'])
    return config==expected


def measured_cycle(frames, dt):
    """Recompute work and residual height from every actual observation."""
    if not _number(dt) or dt not in (1/240, 1/480):
        raise ValueError('Declared matrix timestep required')
    if len(frames) != round(4/dt)+1:
        raise ValueError('Complete loading, unloading and settling samples required')
    fields=('time_s', 'upper_bottom_z_m', 'commanded_upper_bottom_z_m',
            'platen_readback_error_m', 'upper_reaction_N', 'lower_reaction_N',
            'material_height_m', 'minimum_particle_surface_z_m',
            'kinetic_energy_J', 'maximum_speed_m_s')
    loading=0.; returned=0.
    for i, row in enumerate(frames):
        if any(not _number(row.get(k)) for k in fields):
            raise ValueError('Finite actual force, height, pose-readback and time samples required')
        if not _close(row['time_s'], i*dt, 1e-12):
            raise ValueError('Complete uniform observed time grid required')
        if row['material_height_m'] <= 0 or row['kinetic_energy_J'] < 0 or row['maximum_speed_m_s'] < 0:
            raise ValueError('Positive height and nonnegative kinetic measurements required')
        difference=row['upper_bottom_z_m']-row['commanded_upper_bottom_z_m']
        if abs(difference)>1e-7 or not _close(difference, row['platen_readback_error_m'], 1e-12):
            raise ValueError('Actual and commanded platen poses disagree')
        if i:
            delta=frames[i-1]['upper_bottom_z_m']-row['upper_bottom_z_m']
            interval_work=row['upper_reaction_N']*delta
            if delta>0: loading+=interval_work
            elif delta<0: returned-=interval_work
    before=frames[round(.5/dt)]['material_height_m']
    return dict(loading_work_J=loading, returned_work_J=returned,
                net_platen_work_J=loading-returned,
                residual_height_strain=(before-frames[-1]['material_height_m'])/before,
                maximum_compressive_reaction_N=max(r['upper_reaction_N'] for r in frames),
                minimum_surface_z_m=min(r['minimum_particle_surface_z_m'] for r in frames))


def audit(folder):
    folder=Path(folder).resolve(); checks=[]; inputs={}; measurements={}
    def check(name, value, detail=None):
        row=dict(name=name, passed=bool(value))
        if detail is not None: row['detail']=detail
        checks.append(row)
    def read(relative, expected=None):
        path=(folder/relative).resolve()
        if not path.is_relative_to(folder) or not path.is_file():
            raise ValueError('Missing or escaping evidence path: '+str(relative))
        raw=path.read_bytes(); digest=hashlib.sha256(raw).hexdigest()
        if expected is not None and digest != expected:
            raise ValueError('Evidence digest mismatch: '+str(relative))
        inputs[str(path.relative_to(folder))]=digest
        return raw
    def data(relative, expected=None):
        return json.loads(read(relative, expected))
    try:
        q=data('qualification.json')
        check('complete_predeclared_matrix', q.get('stage')=='matrix' and
              q.get('status') in ('numerically_qualified', 'failed_numerical_checks') and
              [c.get('name') for c in q.get('cases', [])]==['baseline', 'half-timestep', 'refined-particles'])
        check('no_empirical_or_native_integration_claim', q.get('empirically_validated') is False and q.get('integrated_native_instrument') is False)
        for source,digest in q['source_sha256'].items():read(source,digest)
        reference_sources=None;reference_sdk=None
        options=q.get('solver_options',dict(solver_iterations=1000,integration_scheme='pic',collider_basis='S2'))
        check('explicit_supported_solver_options',set(options)in({'solver_iterations','integration_scheme','collider_basis'},{'solver_iterations','integration_scheme','collider_basis','rheology_solver'}) and type(options['solver_iterations'])is int and options['solver_iterations']in(1000,5000,10000)
              and options['integration_scheme']in('pic','gimp') and options['collider_basis']in('S2','pic8') and options.get('rheology_solver','gs-batched')in('gs-batched','gs','jacobi'))
        for case in q.get('cases', []):
            name=case['name']; r=data(case['artifact'], case['sha256']); prefix=str(Path(case['artifact']).parent)
            for source, digest in r['source_sha256'].items(): read(prefix+'/'+source, digest)
            check(name+'-production_sources_captured', set(r['source_sha256'])=={'mpm_compression.py','mpm_compression_kernels.py'})
            if reference_sources is None:reference_sources=r['source_sha256']
            check(name+'-same_production_implementation_across_cases',r['source_sha256']==reference_sources and all(source not in q['source_sha256'] or q['source_sha256'][source]==sha for source,sha in r['source_sha256'].items()))
            for source, meta in r['sdk_sources'].items(): read(prefix+'/mpm-sdk-sources/'+source, meta['sha256'])
            check(name+'-solver_sources_captured', set(r['sdk_sources'])=={'solver_implicit_mpm.py','implicit_mpm_model.py','implicit_mpm_solver_kernels.py','rheology_solver_kernels.py'})
            sdk_digests={source:meta['sha256'] for source,meta in r['sdk_sources'].items()}
            if reference_sdk is None:reference_sdk=sdk_digests
            check(name+'-same_sdk_implementation_across_cases',sdk_digests==reference_sdk)
            expected_dt=1/480 if name=='half-timestep' else 1/240
            expected_pitch=.005/3 if name=='refined-particles' else .0025
            check(name+'-exact_declared_solver_without_changed_acceptance_limits',solver_configuration_matches(r.get('config'),options,expected_pitch))
            if 'rheology_solver'in options:
                check(name+'-resolved_sdk_solver_matches_explicit_selection',r.get('resolved_rheology_solvers')==[options['rheology_solver']])
            check(name+'-executed_complete_separate_worlds', r.get('status')=='executed_unqualified' and r.get('world_count')==3 and
                  len(r.get('worlds', []))==3 and r.get('steps')==round(4/expected_dt) and r.get('dt_s')==expected_dt and
                  r['config'].get('separate_worlds') is True and r['config'].get('gravity_m_s2')==[0.,0.,-9.81])
            check(name+'-recorded_measurement_scope', r.get('empirically_validated') is False and r.get('integrated_native_instrument') is False)
            results=[]; cursor=0; all_body_ids=[]
            for i, world in enumerate(r['worlds']):
                label=name+f'-world-{i}'; job=world['job']; lo,hi=r['particle_ranges'][i]
                expected_id=['synthetic-elastic','synthetic-plastic','elastic-independent-world'][i]
                expected_yield=1200. if i==1 else 1e6
                check(label+'-predeclared_material_and_packing', world['world']==i and job==r['inputs'][i] and job['id']==expected_id and
                      job['dimensions_m']==[.035,.03,.04] and job['mass_kg']==.008 and job['young_pa']==50000. and job['poisson']==.3 and
                      job['yield_stress_pa']==expected_yield and job['max_strain']==.25 and job['particle_pitch_m']==expected_pitch)
                count=math.prod(round(v/expected_pitch) for v in [.035,.03,.04])
                masses=r['particle_mass_kg'][lo:hi]; radii=r['particle_radius_m'][lo:hi]
                check(label+'-particle_identity_mass_and_volume', lo==cursor and hi-lo==count and len(masses)==count and
                      all(_number(v) and v>0 for v in masses) and _close(sum(masses), .008, 1e-7) and
                      len(radii)==count and all(_close(v,expected_pitch/2,1e-9) for v in radii) and
                      r['model_particle_world'][lo:hi]==[i]*count)
                cursor=hi
                body_ids=[r['lower_body_ids'][i],r['upper_body_ids'][i]]; all_body_ids+=body_ids
                check(label+'-native_platen_world_identity', len(set(body_ids))==2 and all(type(b)is int and 0<=b<len(r['model_body_world']) and r['model_body_world'][b]==i for b in body_ids))
                material=r.get('actual_material_readbacks', {})
                expected=dict(young_modulus=50000., poisson_ratio=.3, yield_stress=expected_yield,
                              yield_pressure=1e10, tensile_yield_ratio=1., friction=0., damping=0.)
                check(label+'-actual_material_readbacks', all(len(material.get(k,[]))==r['particle_count'] and
                      all(_close(v,target,max(1e-7,abs(target)*1e-6)) for v in material[k][lo:hi]) for k,target in expected.items()))
                m=measured_cycle(world['frames'], expected_dt); results.append(m)
                commanded=[]
                for row in world['frames']:
                    t=row['time_s']
                    if t<=.5: z=.044
                    elif t<=1.5: z=.044-.014*(t-.5)
                    elif t<=2.: z=.030
                    elif t<=3.: z=.030+.014*(t-2.)
                    else: z=.044
                    commanded.append(_close(row['commanded_upper_bottom_z_m'], z, 1e-9))
                check(label+'-full_predeclared_platen_cycle', all(commanded))
                check(label+'-recorded_summary_matches_actual_samples', all(_close(m[k],world['work'][k],1e-10) for k in ('loading_work_J','returned_work_J','net_platen_work_J')) and
                      all(_close(m[k],world[k],1e-9) for k in ('residual_height_strain','maximum_compressive_reaction_N','minimum_surface_z_m')))
                check(label+'-actual_load_contact', m['maximum_compressive_reaction_N']>.1)
                check(label+'-bounded_parcel_floor_penetration', m['minimum_surface_z_m']>=-r['config']['voxel_size_m'])
                check(label+'-finite_cycle_work', all(abs(m[k])<10 for k in ('loading_work_J','returned_work_J','net_platen_work_J')))
                expected_steps=[round(t/expected_dt) for t in (0.,.5,1.,1.5,2.,2.5,3.,4.)]
                check(label+'-complete_material_snapshots', [s['step'] for s in world['snapshots']]==expected_steps)
                for snap in world['snapshots']:
                    s=data(prefix+'/'+snap['path'],snap['sha256']); row=world['frames'][snap['step']]
                    p=np.asarray(s['positions_m'],dtype=float); f=np.asarray(s['deformation_gradient'],dtype=float)
                    stress=np.asarray(s['cauchy_stress_Pa'],dtype=float); elastic=np.asarray(s['elastic_strain'],dtype=float)
                    good=p.shape==(count,3) and f.shape==(count,3,3) and stress.shape==(count,3,3) and elastic.shape==(count,3,3) and all(np.isfinite(a).all() for a in (p,f,stress,elastic))
                    if good:
                        support=(expected_pitch/2)*np.abs(f[:,2,:]).sum(axis=1)
                        height=float(np.max(p[:,2]+support)-np.min(p[:,2]-support))
                        good=bool((np.linalg.det(f)>0).all() and _close(height,row['material_height_m'],1e-9))
                    pose=s.get('upper_body_pose_m_xyzw',[])
                    good=good and s['world']==i and s['step']==snap['step'] and _close(s['time_s'],row['time_s'],1e-12) and len(pose)==7 and all(_number(v) for v in pose) and _close(pose[2]-.005,row['upper_bottom_z_m'],1e-7)
                    check(label+f'-snapshot-{snap["step"]}-actual_parcels_and_platen', good)
            check(name+'-disjoint_complete_particle_and_platen_ranges', cursor==r['particle_count'] and len(set(all_body_ids))==6 and len(r['model_particle_world'])==cursor)
            measurements[name]=results
            if len(results)==3:
                check(name+'-elastic_recovery', abs(results[0]['residual_height_strain'])<.03)
                check(name+'-plastic_residual_exceeds_elastic', results[1]['residual_height_strain']-results[0]['residual_height_strain']>.05)
                check(name+'-independent_identical_world_response', abs(results[0]['maximum_compressive_reaction_N']-results[2]['maximum_compressive_reaction_N'])/max(abs(results[0]['maximum_compressive_reaction_N']),1e-6)<.02)
        if set(measurements)=={'baseline','half-timestep','refined-particles'}:
            for case in ('half-timestep','refined-particles'):
                for i in range(2):
                    a=measurements['baseline'][i]; b=measurements[case][i]
                    check(case+f'-world-{i}-residual_sensitivity', abs(a['residual_height_strain']-b['residual_height_strain'])<.02)
                    check(case+f'-world-{i}-loading_work_sensitivity', abs(a['loading_work_J']-b['loading_work_J'])/max(abs(b['loading_work_J']),1e-5)<.15)
    except (OSError, ValueError, KeyError, TypeError, IndexError, OverflowError) as exc:
        check('complete_readable_finite_evidence', False, str(exc))
    passed=bool(checks) and all(c['passed'] for c in checks)
    return dict(schema_version='mpm-numerical-audit-1', status='passed' if passed else 'not_qualified',
                numerically_qualified=passed, integrated_native_instrument=False, empirically_validated=False,
                scope=__doc__, checks=checks, recomputed_measurements=measurements, input_sha256=inputs,
                audit_sources_sha256={Path(__file__).name:hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
