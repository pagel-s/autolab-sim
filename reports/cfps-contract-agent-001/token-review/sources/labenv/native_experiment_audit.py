"""Independent evidence audit for evaluated, potentially invalid scientific plans.

Operation integrity and scientific validity remain separate. Unlike the native
reference qualification, this audit never requires a prescribed recovery recipe.
The authored specimen mass is 8 g; this is not empirical model validation.
"""
import math
from .native_numeric_audit import result_matches
from .native_scientific_plan import compile_plan
from .native_support_audit import invalidates_measurements,audit_support


def audit(report):
    checks=[]
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    n=report.get('num_envs',0);worlds=report.get('worlds',[])
    check('custom_physical_evaluation',report.get('status')=='evaluated' and report.get('operations_completed') is True
          and report.get('execution_mode') in ('custom_plan_evaluation','public_scientific_control') and report.get('gpu_dynamics_enabled') is True)
    check('independent_world_records',type(n)is int and n>0 and len(worlds)==n and {w.get('id') for w in worlds}==set(range(n)))
    plan=report.get('scientific_plan',{}).get('commands',[])
    independent=report.get('execution_mode')=='public_scientific_control'
    plans=report.get('requested_scientific_plans',{})
    check('recorded_executable_plan',set(plans)=={str(i) for i in range(n)} if independent else bool(plan))
    peaks=report.get('peak_workstation_contact_N',[])
    check('monitored_workstation_contact',len(peaks)==n and all(type(v)in(int,float) and math.isfinite(v) and 0<=v<=1 for v in peaks))
    scientifically_valid=[];all_jobs=[]
    for w in worlds:
        if independent:plan=plans.get(str(w['id']),[])
        try:compile_plan(dict(schema_version='native-scientific-plan-1',commands=plan));syntax=True
        except (ValueError,TypeError):syntax=False
        i=w['id'];events=w.get('events',[])
        check(f'world_{i}_support_actuator_physical_effect_contract',audit_support(events)['passed'])
        check(f'world_{i}_plan_syntax_and_budget',syntax)
        executed=[e['command']['requested_action'] for e in events if e.get('command',{}).get('requested_action')]
        check(f'world_{i}_exact_requested_plan',executed==plan)
        masses=[e for e in events if e.get('outcome')=='mass'];assays=[e for e in events if e.get('outcome')=='assay']
        submitted={e.get('job_id'):e for e in events if e.get('outcome')=='assay_submitted'}
        requested=[c['force_N'] for c in plan if c.get('action')=='elastic_test']
        numerical=len(assays)==len(requested)
        for assay,force in zip(assays,requested):
            job=submitted.get(assay.get('job_id'),{})
            numerical=numerical and job.get('parameters',{}).get('force_N')==force and result_matches(
                report.get('process_provider','linear'),force,assay.get('result',{}),require_valid_domain=False)
        check(f'world_{i}_requested_load_and_numerical_result',numerical)
        accepted=[e for e in events if e.get('outcome')=='result_accepted']
        check(f'world_{i}_completed',w.get('operations_completed') is True and len(accepted)==1
              and any(e.get('outcome')==report.get('requested_stage')+'_complete' for e in events))
        lineage=False;valid=False if accepted else None
        if masses and assays and len(accepted)==1:
            mass=masses[-1];assay=assays[-1];accept=accepted[0]
            withdrawals=[e['step'] for e in events if invalidates_measurements(events,e)]
            weighing_requests=[e['step'] for e in events if e.get('action')=='weigh']
            lineage=(bool(weighing_requests) and max(weighing_requests)<mass['step']<accept['step']
                     and assay['step']<accept['step'] and mass['revision']==len(withdrawals))
            if withdrawals:lineage=lineage and mass['step']>max(withdrawals) and assay['step']>max(withdrawals)
            result=assay.get('result',{});energy=result.get('elastic_strain_energy_J')
            domain=result.get('within_declared_domain',result.get('within_declared_small_strain_domain')) is True
            valid=(lineage and numerical and type(energy)in(int,float) and math.isfinite(energy) and energy>0
                   and domain and abs(mass['mass_kg']/.008-1)<=.05)
            check(f'world_{i}_accepted_record_consistency',accept.get('mass_kg')==mass['mass_kg']
                  and accept.get('revision')==mass['revision'] and accept.get('energy_J')==energy)
        check(f'world_{i}_fresh_measurement_lineage',lineage)
        jobs=[e.get('job_id') for e in assays];all_jobs+=jobs
        check(f'world_{i}_job_ownership',bool(jobs) and all(isinstance(j,str) and j.startswith(f'world-{i}-epoch-0-') for j in jobs))
        if report.get('requested_stage')=='workflow':
            grasps=[e for e in events if e.get('outcome')=='bilateral_grasp']
            lifts=[e for e in events if e.get('outcome')=='lift_verified']
            deposits=[e for e in events if e.get('outcome')=='verified_deposit']
            check(f'world_{i}_physical_custody_and_handoffs',len(grasps)==2 and len(lifts)==2
                and all(len(e.get('finger_forces_N',[]))==2 and min(e['finger_forces_N'])>.01 for e in grasps)
                and all(e.get('measured_lift_m',0)>.07 for e in lifts)
                and {e.get('station') for e in deposits}=={'measurement','archive'}
                and all(e.get('error_m',1)<=.01 and e.get('support_force_N',0)>=.04 for e in deposits)
                and sum(e.get('outcome')=='docked' for e in events)>=2)
        scientifically_valid.append(dict(world=i,scientifically_valid=valid))
        check(f'world_{i}_independent_score_consistency',w.get('scientific_evaluation',{}).get('scientifically_valid') is valid)
    check('unique_jobs',bool(all_jobs) and len(set(all_jobs))==len(all_jobs))
    if report.get('requested_stage')=='workflow' and n>1:
        reset=report.get('reset_isolation',{})
        check('reset_isolation',reset.get('passed') is True and reset.get('commands_unchanged') is True and reset.get('results_unchanged') is True)
    integrity=all(c['passed'] for c in checks)
    return dict(status='passed' if integrity and all(w['scientifically_valid'] for w in scientifically_valid) else 'invalid_science' if integrity else 'failed',
        operation_integrity_passed=integrity,scientific_valid_worlds=sum(w['scientifically_valid'] is True for w in scientifically_valid),
        scientific_invalid_worlds=sum(w['scientifically_valid'] is False for w in scientifically_valid),
        scientific_unscored_worlds=sum(w['scientifically_valid'] is None for w in scientifically_valid),checks=checks,worlds=scientifically_valid,scope=__doc__)
