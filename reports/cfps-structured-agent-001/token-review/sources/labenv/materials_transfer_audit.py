"""Independent source/linear-system audit of the reserved material-prior fit.

Numerical reconstruction is separate from the predeclared coverage/sharpness
screen. Neither grants adaptive, physical or new-material qualification.
"""
import ast
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median

import numpy as np

PARAMETERS_SHA256='d122dac85ae5b84d25bc3830931530a2759b3c1b4f32c101a25397ff0ddc7f2e'
SOURCES={'scripts/fit_materials_transfer.py','labenv/materials_transfer.py','labenv/materials_uncertainty.py','labenv/owned_command.py'}
# The independently solved 360-point RBF system can be ill-conditioned. These
# arithmetic tolerances do not change coverage, width or any physical criterion.
LOG_ATOL=1e-6
RESIDUAL_ATOL=1e-4


def close(a,b,*,atol=LOG_ATOL):
    return type(a)in(int,float)and type(b)in(int,float)and math.isfinite(a)and math.isfinite(b)and math.isclose(a,b,rel_tol=1e-6,abs_tol=atol)


def audit(folder,*,root=None):
    folder=Path(folder).resolve();root=Path(root).resolve()if root else Path(__file__).resolve().parents[1]
    checks=[];inputs={};external={};summary={};error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(name,digest=None,binary=False):
        path=(folder/name).resolve()
        if not path.is_relative_to(folder):raise ValueError('Escaping fit evidence')
        raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest();inputs[name]=sha
        if digest is not None and sha!=digest:raise ValueError('Changed fit evidence: '+name)
        return raw if binary else json.loads(raw)
    try:
        run=read('run.json');frozen={'frozen/design.json','frozen/reservation.json','frozen/empirical/parameterspace.csv'}
        if set(run['frozen_input_sha256'])!=frozen or set(run['source_sha256'])!=SOURCES:raise ValueError('Exact frozen input and executed source sets required')
        for name,digest in run['source_sha256'].items():read('sources/'+name,digest,binary=True)
        design=read('frozen/design.json',run['frozen_input_sha256']['frozen/design.json'])
        reservation=read('frozen/reservation.json',run['frozen_input_sha256']['frozen/reservation.json'])
        raw=read('frozen/empirical/parameterspace.csv',PARAMETERS_SHA256,binary=True)
        check('complete_execution_without_qualification_upgrade',run['status']=='completed'
            and run.get('error')is None and run['frozen_input_sha256']['frozen/empirical/parameterspace.csv']==PARAMETERS_SHA256
            and all(run[k]is True for k in ('model_fitted','calibration_fitted','evaluation_executed'))
            and all(run[k]is False for k in ('actual_model_inference','gpu_used','physical_execution','adaptive_coverage_qualified','empirical_new_material_validation')))
        original=(root/design['reservation']).resolve()
        if not original.is_relative_to(root/'reports'):raise ValueError('Escaping original reservation')
        external[str(original.relative_to(root))]=hashlib.sha256(original.read_bytes()).hexdigest()
        check('original_reservation_matches_frozen_before_fit',original.read_bytes()==(folder/'frozen/reservation.json').read_bytes()
            and reservation['created_utc']<run['started_utc'] and all(reservation[k]is False for k in ('model_fitted','calibration_fitted','new_evaluation_executed','physical_execution')))
        expected=dict(kernel='fixed RBF',length_scale=.5,diagonal_regularizer=1e-6,target='log1p(J/kg)',target_standardization='training labels only',
            feature_standardization='training geometry minima/ranges only',calibration_alpha=.1,minimum_std_log1p=.05)
        check('declared_model_and_screen_never_retuned',reservation['proposed_model']==expected and all(design[k]==v for k,v in expected.items())
            and design['minimum_empirical_coverage']==.9 and design['maximum_median_width_over_observed_score']==2.
            and design['schema_version']=='materials-transfer-fit-design-1')
        rows=[{k.strip():v for k,v in row.items()}for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))];lookup={}
        for row in rows:
            key=f"campaign-{row['campaignid']}/n{row['n']}_theta{row['theta']}_r{row['r']}_t{row['t']}";lookup[key]=row
        if len(lookup)!=1800:raise ValueError('Complete unique published inventory required')
        roles={};geometry_sets=[]
        for name,campaign,count in [('training',1,360),('calibration',2,120),('evaluation',3,120)]:
            role=[];geometries=set()
            for spec in reservation['roles'][name]:
                row=lookup[spec['source_id']];geometry={k:float(row[k])for k in ('n','theta','r','t')};geometries.add(tuple(geometry.values()))
                if geometry!=spec['geometry']or int(row['campaignid'])!=campaign:raise ValueError('Source identity/geometry/campaign mismatch')
                mass=float(row['mass'])/1000.;energy=float(row['toughness'])
                role.append(dict(id=spec['source_id'],geometry=geometry,mass_kg=mass,author_reported_energy_J=energy,score_J_per_kg=energy/mass,printer_id=row['printerid']))
            check(name+'_exact_unique_source_role',len(role)==len(geometries)==count)
            roles[name]=role;geometry_sets.append(geometries)
        check('geometry_disjoint_fit_calibration_evaluation',not any(geometry_sets[i]&geometry_sets[j]for i in range(3)for j in range(i)))
        training=read('training-records.json',run['training_records_sha256']);model=read('model.json',run['model_sha256'])
        read('model-arrays.npz',run['model_arrays_sha256'],binary=True)
        check('only_reserved_training_outcomes_fit_the_model',training==roles['training'])
        x=np.asarray([[row['geometry'][k]for k in ('n','theta','r','t')]for row in roles['training']])
        minimum=x.min(axis=0);span=np.maximum(np.ptp(x,axis=0),1e-12);x=(x-minimum)/span
        logs=np.log1p([row['score_J_per_kg']for row in roles['training']]);center=float(logs.mean());scale=max(float(logs.std()),.1)
        def kernel(a,b):return np.exp(-.5*np.sum((a[:,None,:]-b[None,:,:])**2,axis=-1)/.5**2)
        matrix=kernel(x,x)+np.eye(len(x))*1e-6;weights=np.linalg.solve(matrix,(logs-center)/scale)
        with np.load(folder/'model-arrays.npz',allow_pickle=False)as archive:arrays={key:archive[key]for key in archive.files}
        check('training_normalization_and_native_model_metadata',model['schema_version']=='fixed-material-prior-1'and model['training_count']==360
            and set(model)=={'schema_version','training_count','features','length_scale','diagonal_regularizer','target_log_mean','target_log_scale','scope','adaptive_coverage_qualified','physical_validation'}
            and model['scope']==ast.parse((folder/'sources/labenv/materials_transfer.py').read_text()).body[0].value.value
            and model['features']==['n','theta','r','t']and model['length_scale']==.5 and model['diagonal_regularizer']==1e-6
            and close(model['target_log_mean'],center)and close(model['target_log_scale'],scale)
            and model['adaptive_coverage_qualified']is False and model['physical_validation']is False)
        check('stored_training_geometry_and_factor_reconstruct_kernel',set(arrays)=={'normalized_training_geometry','cholesky','weights','feature_min','feature_span'}
            and np.allclose(arrays['normalized_training_geometry'],x,rtol=0,atol=1e-12)
            and np.allclose(arrays['feature_min'],minimum,rtol=0,atol=1e-12)and np.allclose(arrays['feature_span'],span,rtol=0,atol=1e-12)
            and arrays['cholesky'].shape==(360,360)and np.allclose(arrays['cholesky']@arrays['cholesky'].T,matrix,rtol=1e-10,atol=1e-10))
        check('stored_weights_solve_only_training_label_system',arrays['weights'].shape==(360,)
            and np.max(np.abs(matrix@arrays['weights']-(logs-center)/scale))<=1e-7)
        expected_rows={};actual_rows={}
        for name in ('calibration','evaluation'):
            actual_rows[name]=read(name+'-records.json',run[name+'_records_sha256']);queries=roles[name]
            query=np.asarray([[row['geometry'][k]for k in ('n','theta','r','t')]for row in queries]);query=(query-minimum)/span
            cross=kernel(query,x);mean=center+scale*(cross@weights)
            variance=scale**2*np.maximum(0.,1.-np.sum(cross*np.linalg.solve(matrix,cross.T).T,axis=1));std=np.sqrt(variance)
            expected_rows[name]=[dict(source_id=row['id'],geometry=row['geometry'],printer_id=row['printer_id'],actual_J_per_kg=row['score_J_per_kg'],
                mean_log1p_score=float(mu),std_log1p_score=float(sigma),normalized_residual=abs(math.log1p(row['score_J_per_kg'])-mu)/max(sigma,.05),
                baseline_mean_log1p_score=center,baseline_std_log1p_score=scale,baseline_normalized_residual=abs(math.log1p(row['score_J_per_kg'])-center)/max(scale,.05))for row,mu,sigma in zip(queries,mean,std)]
            names={'source_id','geometry','printer_id'}
            check(name+'_independent_source_predictions',len(actual_rows[name])==120 and all(
                all(actual[k]==value if k in names else close(actual[k],float(value),atol=RESIDUAL_ATOL if 'residual'in k else LOG_ATOL)
                    for k,value in wanted.items())for actual,wanted in zip(actual_rows[name],expected_rows[name])))
        profile=read('profile.json',run['profile_sha256']);q_expected={}
        for method,field in [('source_prior','normalized_residual'),('constant_baseline','baseline_normalized_residual')]:
            values=sorted(float(row[field])for row in expected_rows['calibration']);rank=math.ceil((len(values)+1)*.9)
            q_expected[method]=dict(n=len(values),rank=rank,multiplier=values[rank-1])
        check('calibration_quantiles_fit_only_reserved_calibration_labels',all(profile[m]['n']==120 and profile[m]['rank']==109 and close(profile[m]['multiplier'],v['multiplier'],atol=RESIDUAL_ATOL)for m,v in q_expected.items()))
        check('profile_bound_to_frozen_model_and_reservation',profile['schema_version']=='materials-transfer-profile-1'
            and set(profile)=={'schema_version','model_sha256','model_arrays_sha256','reservation_sha256','alpha','minimum_std_log1p','source_prior','constant_baseline','scope','adaptive_coverage_qualified','physical_validation'}
            and profile['scope']=='Geometry-disjoint source assessment only, with zero local observations; no adaptive or physical confidence guarantee.'
            and profile['model_sha256']==run['model_sha256']and profile['model_arrays_sha256']==run['model_arrays_sha256']
            and profile['reservation_sha256']==run['frozen_input_sha256']['frozen/reservation.json']and profile['alpha']==.1 and profile['minimum_std_log1p']==.05
            and profile['adaptive_coverage_qualified']is False and profile['physical_validation']is False)
        saved_summary=read('evaluation-summary.json',run['summary_sha256']);interval_checks=[]
        for method,mean_key,std_key in [('source_prior','mean_log1p_score','std_log1p_score'),('constant_baseline','baseline_mean_log1p_score','baseline_std_log1p_score')]:
            hits=[];widths=[];errors=[];factor=q_expected[method]['multiplier']
            for actual,wanted in zip(actual_rows['evaluation'],expected_rows['evaluation']):
                radius=factor*max(wanted[std_key],.05);lower=max(0.,math.expm1(max(-745.,wanted[mean_key]-radius)));upper=max(0.,math.expm1(wanted[mean_key]+radius));truth=wanted['actual_J_per_kg']
                hit=lower<=truth<=upper;hits.append(hit);widths.append((upper-lower)/max(truth,1e-12));errors.append(abs(math.log1p(truth)-wanted[mean_key]))
                saved=actual[method+'_interval'];interval_checks.append(set(saved)=={'lower_J_per_kg','upper_J_per_kg','unbounded_above'}
                    and close(saved['lower_J_per_kg'],lower,atol=RESIDUAL_ATOL)and close(saved['upper_J_per_kg'],upper,atol=RESIDUAL_ATOL)
                    and saved['unbounded_above']is False and actual[method+'_covers']is hit)
            cov=sum(hits)/120;sharp=median(widths)
            summary[method]=dict(assessed=120,covered=sum(hits),empirical_coverage=cov,finite_interval_count=120,
                median_width_over_observed_score=sharp,mean_absolute_log1p_error=sum(errors)/120,
                predeclared_coverage_screen_passed=cov>=.9,predeclared_sharpness_screen_passed=sharp<=2.,source_screen_passed=cov>=.9 and sharp<=2.)
        check('every_interval_and_coverage_reconstructed',bool(interval_checks)and all(interval_checks))
        check('all_summaries_and_engineering_screens_reconstructed',set(saved_summary)==set(summary)and all(set(saved_summary[m])==set(wanted)and all(
            saved_summary[m][k]is value if type(value)is bool else close(saved_summary[m][k],value,atol=RESIDUAL_ATOL)
            for k,value in wanted.items())for m,wanted in summary.items()))
        check('failed_screen_preserved_as_distinct_from_execution',run['source_predictive_screen_passed']is summary['source_prior']['source_screen_passed'])
        chronology=[run[k]for k in ('started_utc','model_finished_utc','calibration_finished_utc','evaluation_finished_utc','finished_utc')]
        check('model_and_calibration_frozen_before_assessment',all(a<=b for a,b in zip(chronology,chronology[1:])))
    except (OSError,ValueError,KeyError,TypeError,IndexError,ZeroDivisionError,OverflowError,np.linalg.LinAlgError)as exc:
        error=repr(exc);check('complete_readable_reconstructable_evidence',False)
    integrity=bool(checks)and all(c['passed']for c in checks)
    return dict(status='source_fit_reconstructed'if integrity else'failed',execution_integrity_passed=integrity,
        source_predictive_screen_passed=integrity and bool(summary)and summary['source_prior']['source_screen_passed'],
        adaptive_coverage_qualified=False,physical_validation=False,empirical_new_material_validation=False,
        checks=checks,error=error,summary=summary,input_sha256=inputs,external_input_sha256=external,
        arithmetic_tolerances=dict(log_prediction_absolute=LOG_ATOL,residual_absolute=RESIDUAL_ATOL),
        audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__)
