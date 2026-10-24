"""Independent coordinate/isolation diagnosis; never full material qualification."""
import hashlib
import json
import math
from pathlib import Path

from .mpm_compression_audit import measured_cycle,solver_configuration_matches


def audit(folder):
    folder=Path(folder).resolve();checks=[];inputs={};measurements={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(name,expected=None):
        path=(folder/name).resolve()
        if not path.is_relative_to(folder):raise ValueError('Diagnostic evidence escaped owner')
        raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest();inputs[name]=digest
        if expected is not None and digest!=expected:raise ValueError('Changed coordinate diagnostic input')
        return raw
    def read(name,expected=None):return json.loads(bind(name,expected))
    q=read('qualification.json');cases=read('case-definitions.json',q['case_definitions_sha256'])
    names=['single-elastic','translated-control','coincident-worlds','coincident-neighbor-perturbed']
    check('complete_predeclared_controls',[c['name']for c in cases]==names and [c['name']for c in q['cases']]==names)
    check('no_full_numerical_native_or_empirical_qualification',q['numerically_qualified']is False and q['integrated_native_instrument']is False and q['empirically_validated']is False)
    base=read('base-inputs.json',q['base_inputs_sha256']);changed=[dict(j)for j in base];changed[1].update(young_pa=100000.,yield_stress_pa=100.)
    original=read('original-baseline.json',q['original_inputs_source_sha256'])
    check('captured_actual_baseline_inputs',base==original['inputs'])
    for source,digest in q['source_sha256'].items():bind(source,digest)
    check('only_declared_neighbor_material_changes',cases==[
        dict(name=names[0],jobs=[base[0]],coordinate_layout='translated'),
        dict(name=names[1],jobs=base,coordinate_layout='translated'),
        dict(name=names[2],jobs=base,coordinate_layout='coincident'),
        dict(name=names[3],jobs=changed,coordinate_layout='coincident')] and changed[1]!=base[1])
    sdk_reference=None
    for expected,record in zip(cases,q['cases']):
        name=expected['name'];process=read(record['artifact'],record['sha256']);prefix=str(Path(record['artifact']).parent)
        check(name+'-complete_actual_cycles',process['status']=='executed_unqualified'and process['steps']==960 and len(process['worlds'])==len(expected['jobs']))
        check(name+'-exact_inputs_coordinates_and_solver',process['inputs']==expected['jobs']and process['coordinate_layout']==expected['coordinate_layout']
            and process['world_origins_m']==[[i*.2 if expected['coordinate_layout']=='translated'else 0.,0.,0.]for i in range(len(expected['jobs']))]
            and process['dt_s']==1/240 and solver_configuration_matches(process['config'],dict(solver_iterations=1000,integration_scheme='pic',collider_basis='pic8'),.0025))
        check(name+'-production_source_set',set(process['source_sha256'])=={'mpm_compression.py','mpm_compression_kernels.py'})
        for source,digest in process['source_sha256'].items():
            bind(prefix+'/'+source,digest)
            check(name+'-source-'+source,digest==q['source_sha256'][source])
        sdk={k:v['sha256']for k,v in process['sdk_sources'].items()}
        check(name+'-complete_sdk_source_set',set(sdk)=={'solver_implicit_mpm.py','implicit_mpm_model.py','implicit_mpm_solver_kernels.py','rheology_solver_kernels.py'})
        if sdk_reference is None:sdk_reference=sdk
        check(name+'-same_sdk',sdk==sdk_reference)
        for source,digest in sdk.items():
            bind(prefix+'/mpm-sdk-sources/'+source,digest)
        own=[]
        for i,world in enumerate(process['worlds']):
            lo,hi=process['particle_ranges'][i]
            expected_count=math.prod(round(v/expected['jobs'][i]['particle_pitch_m'])for v in expected['jobs'][i]['dimensions_m'])
            check(name+f'-world-{i}-particle_and_collider_identity',hi-lo==expected_count==len(process['model_particle_world'][lo:hi])and all(v==i for v in process['model_particle_world'][lo:hi])
                and process['model_body_world'][process['upper_body_ids'][i]]==i and process['model_body_world'][process['lower_body_ids'][i]]==i)
            check(name+f'-world-{i}-actual_mass',abs(sum(process['particle_mass_kg'][lo:hi])-expected['jobs'][i]['mass_kg'])<1e-7)
            own.append(measured_cycle(world['frames'],process['dt_s']))
        measurements[name]=own
    def compare(name,a,b):
        values={key:abs(a[key]-b[key])/max(abs(a[key]),1e-6)for key in('maximum_compressive_reaction_N','loading_work_J')}
        values['residual_height_difference']=abs(a['residual_height_strain']-b['residual_height_strain'])
        check(name+'-peak_within_original_2_percent',values['maximum_compressive_reaction_N']<.02)
        check(name+'-work_within_2_percent',values['loading_work_J']<.02)
        check(name+'-residual_difference_below_0_02',values['residual_height_difference']<.02)
        return values
    comparisons={}
    for name in names[1:]:comparisons[name+'-duplicate']=compare(name+'-duplicate',measurements[name][0],measurements[name][2])
    comparisons['single-vs-coincident']=compare('single-vs-coincident',measurements[names[0]][0],measurements[names[2]][0])
    for i in (0,2):comparisons[f'neighbor-perturbation-world-{i}']=compare(f'neighbor-perturbation-world-{i}',measurements[names[2]][i],measurements[names[3]][i])
    return dict(status='diagnostic_controls_passed'if all(c['passed']for c in checks)else'diagnostic_controls_failed',scope=__doc__,
        numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,
        checks=checks,measurements=measurements,comparisons=comparisons,input_sha256=inputs)
