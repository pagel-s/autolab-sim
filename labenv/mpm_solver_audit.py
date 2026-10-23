"""Independent source-bound solver/isolation diagnosis, never material qualification."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re

from .mpm_compression_audit import measured_cycle,solver_configuration_matches


def compare_cycles(reference,other):
    metrics={key:abs(reference[key]-other[key])/max(abs(reference[key]),1e-6)
             for key in ('maximum_compressive_reaction_N','loading_work_J')}
    metrics['residual_height_difference']=abs(reference['residual_height_strain']-other['residual_height_strain'])
    passed={name:value<.02 for name,value in metrics.items()}
    return dict(passed=all(passed.values()),checks=passed,measurements=metrics,
                limits=dict(relative_peak_force=.02,relative_loading_work=.02,absolute_residual_height_strain=.02))


def audit(folder):
    folder=Path(folder).resolve();checks=[];inputs={};measurements={};comparisons={};load_checks={};error=None
    modes=('gs-batched','gs','jacobi');integrity=False
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(name,expected=None):
        path=(folder/name).resolve()
        if not path.is_relative_to(folder)or not path.is_file():raise ValueError('Missing or escaping solver diagnostic evidence')
        raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest();inputs[str(path.relative_to(folder))]=digest
        if expected is not None and digest!=expected:raise ValueError('Solver diagnostic evidence changed: '+str(name))
        return raw
    def read(name,expected=None):return json.loads(bind(name,expected))
    try:
        q=read('qualification.json')
        check('complete_executed_diagnostic_without_qualification_claim',q['status']=='diagnostic_executed_unqualified'
              and q['numerically_qualified']is False and q['integrated_native_instrument']is False and q['empirically_validated']is False)
        check('complete_owned_diagnostic_source_set',set(q['source_sha256'])=={
            'scripts/probe_mpm_rheology_isolation.py',
            *('labenv/'+n for n in ('mpm_compression.py','mpm_compression_kernels.py','mpm_solver_cases.py','mpm_solver_audit.py','mpm_coordinate_cases.py','mpm_compression_audit.py','gpu_lease.py','owned_command.py','owned_job_dependency.py'))})
        for name,digest in q['frozen_input_sha256'].items():bind(name,digest)
        for name,digest in q['source_sha256'].items():bind(Path(name).name,digest)
        old=read('original-baseline.json',q['original_source_sha256']);base=read('base-inputs.json')
        check('exact_actual_failed_baseline_jobs',old['status']=='executed_unqualified'and old['inputs']==base and len(base)==3
              and {k:v for k,v in base[0].items()if k!='id'}=={k:v for k,v in base[2].items()if k!='id'})
        changed=deepcopy(base);changed[1].update(young_pa=100000.,yield_stress_pa=100.)
        expected=[]
        for mode in modes:
            for suffix,jobs in (('single',[base[0]]),('duplicate',base),('neighbor',changed)):
                expected.append(dict(name=mode+'-'+suffix,jobs=jobs,coordinate_layout='coincident',dt_s=1/240,
                    diagnostics=True,rheology_solver=mode,solver_iterations=1000,integration_scheme='pic',collider_basis='pic8'))
        cases=read('case-definitions.json')
        check('all_nine_predeclared_single_duplicate_neighbor_controls',cases==expected and [c['name']for c in q['cases']]==[c['name']for c in expected])
        check('all_original_sdk_sources_preserved',set(q['sdk_expected'])=={*old['sdk_sources'],'solve_rheology.py'}
              and all(q['sdk_expected'][n]==meta for n,meta in old['sdk_sources'].items()))
        for name,meta in q['sdk_expected'].items():bind('baseline-sdk-sources/'+name,meta['sha256'])
        for spec,record in zip(expected,q['cases']):
            name=spec['name'];mode=spec['rheology_solver'];prefix=Path(record['artifact']).parent
            result=read(record['artifact'],record['sha256']);owner=read(record['worker_owner'])
            bind(Path(record['worker_owner']).parent/'stdout-stderr.log')
            check(name+'-actual_owned_worker_exit',owner['status']=='exited'and owner['returncode']==0
                  and owner['stopped']is True and owner.get('termination_signal')is None
                  and type(owner['owned_pid'])is int and type(owner['owned_start_ticks'])is int
                  and owner['command'][-4:]==['--worker-case',name,'--output',str(folder)])
            options=dict(solver_iterations=1000,integration_scheme='pic',collider_basis='pic8',rheology_solver=mode)
            check(name+'-complete_cycles_and_exact_solver_only_intervention',result['status']=='executed_unqualified'
                  and result['steps']==960 and result['dt_s']==1/240 and result['inputs']==spec['jobs']
                  and result['world_count']==len(spec['jobs'])==len(result['worlds'])
                  and result['coordinate_layout']=='coincident'and result['world_origins_m']==[[0.,0.,0.]]*len(spec['jobs'])
                  and result['resolved_rheology_solvers']==[mode]and solver_configuration_matches(result['config'],options,.0025)
                  and result['integrated_native_instrument']is False and result['empirically_validated']is False)
            check(name+'-production_source_set',set(result['source_sha256'])=={'mpm_compression.py','mpm_compression_kernels.py'})
            for source,digest in result['source_sha256'].items():
                bind(prefix/source,digest);check(name+'-producer-source-'+source,q['source_sha256']['labenv/'+source]==digest)
            sdk={**result['sdk_sources'],**result.get('sdk_diagnostic_sources',{})}
            check(name+'-same_captured_sdk_implementation',set(sdk)==set(q['sdk_expected'])
                  and all(meta==q['sdk_expected'][key]for key,meta in sdk.items()))
            for source,meta in sdk.items():bind(prefix/'mpm-sdk-sources'/source,meta['sha256'])
            diagnostic=read(prefix/'process.json')['solver_diagnostics']
            lines=[json.loads(line)for line in bind(prefix/'solver-diagnostics.jsonl').splitlines()if line]
            check(name+'-all_raw_solver_reports_bound',result['diagnostics_enabled']is True and lines==diagnostic
                  and len(lines)==960 and all(row['step']==i and abs(row['time_s']-i/240)<1e-12 and abs(row['end_time_s']-(i+1)/240)<1e-12 and row['reports']for i,row in enumerate(lines)))
            raw_reports=[]
            for row in lines:
                parsed=[]
                for line in row['raw_sdk_output'].splitlines():
                    match=re.match(r'^(.+?) terminated after (\d+) iterations with residuals ([^,]+),\s*(\S+)\s*$',line)
                    if match:
                        l2,linf=float(match[3]),float(match[4])
                        if not math.isfinite(l2)or not math.isfinite(linf):raise ValueError('Nonfinite SDK diagnostic residual')
                        parsed.append(dict(solver=match[1],iterations=int(match[2]),residual_l2=l2,residual_linf=linf))
                if parsed!=row['reports']:raise ValueError('Parsed residual reports differ from original SDK output')
                raw_reports.extend(parsed)
            own=[]
            for i,world in enumerate(result['worlds']):
                job=spec['jobs'][i];lo,hi=result['particle_ranges'][i];count=math.prod(round(v/job['particle_pitch_m'])for v in job['dimensions_m'])
                ids=[result['upper_body_ids'][i],result['lower_body_ids'][i]]
                check(name+f'-world-{i}-actual_material_particle_and_collider_identity',world['world']==i and world['job']==job
                      and hi-lo==count and result['model_particle_world'][lo:hi]==[i]*count
                      and all(result['model_body_world'][b]==i for b in ids)
                      and abs(sum(result['particle_mass_kg'][lo:hi])-job['mass_kg'])<1e-7)
                material=result['actual_material_readbacks'];targets=dict(young_modulus=job['young_pa'],poisson_ratio=job['poisson'],yield_stress=job['yield_stress_pa'],yield_pressure=1e10,tensile_yield_ratio=1.,friction=0.,damping=0.)
                check(name+f'-world-{i}-actual_material_values',all(len(material[k])==result['particle_count']and all(abs(v-target)<=max(1e-7,abs(target)*1e-6)for v in material[k][lo:hi])for k,target in targets.items()))
                m=measured_cycle(world['frames'],1/240);own.append(m)
                check(name+f'-world-{i}-unmodified_loading_displacement_cycle',all(abs(row['commanded_upper_bottom_z_m']-(.044 if row['time_s']<=.5 else .044-.014*(row['time_s']-.5)if row['time_s']<=1.5 else .030 if row['time_s']<=2 else .030+.014*(row['time_s']-2)if row['time_s']<=3 else .044))<1e-9 for row in world['frames']))
                load_checks.setdefault(mode,[]).append(dict(name=name+f'-world-{i}-observed_load_present',passed=m['maximum_compressive_reaction_N']>.01))
                check(name+f'-world-{i}-complete_state_snapshots',[s['step']for s in world['snapshots']]==[0,120,240,360,480,600,720,960])
                for snapshot in world['snapshots']:
                    state=read(prefix/snapshot['path'],snapshot['sha256'])
                    check(name+f'-world-{i}-snapshot-{snapshot["step"]}-identity',state['world']==i and state['step']==snapshot['step']and state['time_s']==snapshot['time_s']and len(state['positions_m'])==count)
            measurements[name]=dict(cycles=own,reported_solves=len(raw_reports),at_iteration_limit=sum(r['iterations']>=1000 for r in raw_reports),
                maximum_reported_l2=max((r['residual_l2']for r in raw_reports),default=None),maximum_reported_linf=max((r['residual_linf']for r in raw_reports),default=None))
        integrity=bool(checks)and all(c['passed']for c in checks)
        for mode in modes:
            single=measurements[mode+'-single']['cycles'][0];duplicate=measurements[mode+'-duplicate']['cycles'];neighbor=measurements[mode+'-neighbor']['cycles']
            comparisons[mode]={label:compare_cycles(a,b)for label,a,b in (
                ('duplicate-worlds',duplicate[0],duplicate[2]),('single-vs-world-0',single,duplicate[0]),('single-vs-world-2',single,duplicate[2]),
                ('neighbor-world-0',duplicate[0],neighbor[0]),('neighbor-world-2',duplicate[2],neighbor[2]))}
    except (OSError,ValueError,KeyError,IndexError,TypeError)as exc:error=repr(exc);check('complete_readable_solver_diagnostic',False);integrity=False
    passing=[mode for mode in modes if integrity and mode in comparisons and all(c['passed']for c in comparisons[mode].values())and all(c['passed']for c in load_checks[mode])]
    return dict(status='diagnostic_controls_passed'if len(passing)==len(modes)else'diagnostic_has_passing_solver_controls'if passing else'diagnostic_controls_failed'if integrity else'evidence_failed',
        scope=__doc__,execution_integrity_passed=integrity,numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,
        checks=checks,error=error,measurements=measurements,comparisons=comparisons,physical_load_checks=load_checks,passing_solver_controls=passing,input_sha256=inputs,
        limits=['Control correspondence and solver isolation are not complete timestep/particle-refinement qualification.','SDK residual reports retain their original scaling; no convergence is inferred from a summary or exit code.','Synthetic contact/plasticity; no calibrated material, native room coupling or plastic-dissipation claim.'])
