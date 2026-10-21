"""Independent fail-closed acceptance of the bounded native laboratory evidence.

Source snapshots are checked by the CLI. No smoke test is promoted to a complete
workflow. This audit does not establish learned control or arbitrary isolation.
"""
import math


def audit(report):
    checks=[]
    def check(name, passed):
        checks.append(dict(name=name,passed=bool(passed)))
    n=report.get('num_envs',0)
    check('native_complete_workflow',report.get('status')=='passed' and report.get('workflow_qualified') is True and report.get('requested_stage')=='workflow')
    check('multiple_native_gpu_worlds',type(n)is int and n>=2 and report.get('gpu_dynamics_enabled') is True)
    check('floating_mobile_articulation',report.get('is_fixed_base') is False)
    worlds=report.get('worlds',[])
    check('distinct_world_records',len(worlds)==n and {w.get('id') for w in worlds}==set(range(n)))
    check('contact_tensor_partition',report.get('contact_matrix_shape')==[n,1,5,3])
    peaks=report.get('peak_workstation_contact_N',[])
    check('monitored_workstation_contacts',len(peaks)==n and all(type(v)in(int,float) and math.isfinite(v) and 0<=v<=1 for v in peaks))
    jobs=[]
    for world in worlds:
        wid=world.get('id');events=world.get('events',[])
        grasps=[e for e in events if e.get('outcome')=='bilateral_grasp']
        lifts=[e for e in events if e.get('outcome')=='lift_verified']
        deposits=[e for e in events if e.get('outcome')=='verified_deposit']
        masses=[e for e in events if e.get('outcome')=='mass']
        assays=[e for e in events if e.get('outcome')=='assay']
        check(f'world_{wid}_physical_custody',len(grasps)==2 and all(len(e.get('finger_forces_N',[]))==2 and min(e['finger_forces_N'])>.01 for e in grasps) and len(lifts)==2 and all(e.get('measured_lift_m',0)>.07 for e in lifts))
        check(f'world_{wid}_instrument_handoffs', {e.get('station') for e in deposits}=={'measurement','archive'} and all(e.get('error_m',1)<=.01 and e.get('support_force_N',0)>=.04 for e in deposits))
        check(f'world_{wid}_physical_recovery',len(masses)==2 and masses[0].get('label')=='initial' and masses[1].get('label')=='fresh'
              and masses[0].get('revision')==0 and masses[1].get('revision')==1
              and any(e.get('action')=='withdraw' and masses[0]['step']<e['step']<masses[1]['step'] for e in events)
              and masses[0].get('mass_kg',0)<masses[1].get('mass_kg',0))
        valid_mass=len(masses)==2 and abs(masses[-1].get('mass_kg',0)/.008-1)<=.05
        valid_assay=False
        if len(assays)==1:
            result=assays[0].get('result',{});expected=.5*world.get('assay_force_N',-10.)**2*.04/(2e9*.035*.03)
            valid_assay=abs(result.get('elastic_strain_energy_J',0)/expected-1)<=5e-5 and result.get('within_declared_small_strain_domain') is True
            jobs.append(assays[0].get('job_id'))
        check(f'world_{wid}_scientific_outcome',world.get('status')=='passed' and valid_mass and valid_assay and world.get('scientific_evaluation',{}).get('scientifically_valid') is True)
        check(f'world_{wid}_navigation_and_completion',sum(e.get('outcome')=='docked' for e in events)>=2 and any(e.get('outcome')=='workflow_complete' for e in events))
    check('independent_instrument_job_ids',len(jobs)==n and None not in jobs and len(set(jobs))==n)
    reset=report.get('reset_isolation',{})
    check('bounded_reset_isolation',reset.get('passed') is True and reset.get('reset_world')==0 and reset.get('untouched_worlds')==list(range(1,n))
          and reset.get('commands_unchanged') is True and reset.get('results_unchanged') is True)
    return dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,
        scope=__doc__,limitations=['Reference skills and exact odometry; no learned policy',
        'One authored three-station materials workflow and one reset perturbation',
        'Axial small-strain process model; not empirical material validation',
        'Declared workstation contact monitoring; not comprehensive laboratory safety'])
