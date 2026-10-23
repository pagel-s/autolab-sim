"""Fit, calibrate, freeze and assess the reserved geometry-disjoint source prior.

Published energy/mass replay only. No current-lab labels, LLM, GPU, manipulation,
new material, independent-batch or adaptive coverage qualification is implied.
"""
import argparse
from datetime import datetime,timezone
import csv
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import median
import sys
import traceback

import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.materials_transfer import FixedMaterialPrior
from labenv.materials_uncertainty import interval,residual_quantile
from labenv.owned_command import watch_parent

PARAMETERS_SHA256='d122dac85ae5b84d25bc3830931530a2759b3c1b4f32c101a25397ff0ddc7f2e'


def source_role(raw,reservation,requested):
    table=[{k.strip():v for k,v in r.items()}for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))]
    identify=lambda r:f"campaign-{r['campaignid']}/n{r['n']}_theta{r['theta']}_r{r['r']}_t{r['t']}"
    lookup={identify(r):r for r in table};result=None;geometries=[]
    if len(lookup)!=len(table):raise ValueError('Duplicate source identity')
    for name,campaign,count in [('training',1,360),('calibration',2,120),('evaluation',3,120)]:
        selected=reservation['roles'][name]
        if len(selected)!=count:raise ValueError('Reservation role size changed')
        seen=set();rows=[]
        for spec in selected:
            row=lookup[spec['source_id']];geometry={k:float(row[k])for k in ('n','theta','r','t')};key=tuple(geometry.values())
            if (int(row['campaignid'])!=campaign or geometry!=spec['geometry']or key in seen
                or set(spec)!={'source_id','geometry'}):raise ValueError('Reserved identity/geometry/campaign changed')
            seen.add(key)
            if name!=requested:continue
            mass=float(row['mass'])/1000.;energy=float(row['toughness'])
            if not math.isfinite(mass)or not .001<=mass<=.05 or not math.isfinite(energy)or energy<0:raise ValueError('Source outside native eligible domain')
            rows.append(dict(id=spec['source_id'],geometry=geometry,mass_kg=mass,author_reported_energy_J=energy,score_J_per_kg=energy/mass,printer_id=row['printerid']))
        if name==requested:result=rows
        geometries.append(seen)
    if any(geometries[i]&geometries[j]for i in range(3)for j in range(i)):raise ValueError('Training/calibration/evaluation geometries overlap')
    if result is None:raise ValueError('Explicit source role required')
    return result


def scored_predictions(prior,rows,design):
    public=[dict(id=r['id'],geometry=r['geometry'])for r in rows];predicted=prior.predict(public);result=[]
    center=prior.metadata['target_log_mean'];scale=prior.metadata['target_log_scale']
    for source,pred in zip(rows,predicted):
        truth=source['score_J_per_kg'];logtruth=math.log1p(truth)
        result.append(dict(source_id=source['id'],geometry=source['geometry'],printer_id=source['printer_id'],actual_J_per_kg=truth,
            mean_log1p_score=pred['mean_log1p_score'],std_log1p_score=pred['std_log1p_score'],
            normalized_residual=abs(logtruth-pred['mean_log1p_score'])/max(pred['std_log1p_score'],design['minimum_std_log1p']),
            baseline_mean_log1p_score=center,baseline_std_log1p_score=scale,
            baseline_normalized_residual=abs(logtruth-center)/max(scale,design['minimum_std_log1p'])))
    return result


def assess(rows,profile,design):
    summary={}
    for method,mean_key,std_key,q_key in [('source_prior','mean_log1p_score','std_log1p_score','source_prior'),
                                          ('constant_baseline','baseline_mean_log1p_score','baseline_std_log1p_score','constant_baseline')]:
        covered=[];widths=[];errors=[]
        for row in rows:
            bounds=interval(row[mean_key],row[std_key],profile[q_key]['multiplier'],design['minimum_std_log1p'])
            truth=row['actual_J_per_kg'];hit=bounds['lower_J_per_kg']<=truth and(bounds['upper_J_per_kg']is None or truth<=bounds['upper_J_per_kg'])
            row[method+'_interval']=bounds;row[method+'_covers']=hit;covered.append(hit)
            if bounds['upper_J_per_kg']is not None:widths.append((bounds['upper_J_per_kg']-bounds['lower_J_per_kg'])/max(truth,1e-12))
            errors.append(abs(math.log1p(truth)-row[mean_key]))
        coverage=sum(covered)/len(rows);sharpness=median(widths)if len(widths)==len(rows)else None
        summary[method]=dict(assessed=len(rows),covered=sum(covered),empirical_coverage=coverage,
            finite_interval_count=len(widths),median_width_over_observed_score=sharpness,mean_absolute_log1p_error=sum(errors)/len(errors),
            predeclared_coverage_screen_passed=coverage>=design['minimum_empirical_coverage'],
            predeclared_sharpness_screen_passed=sharpness is not None and sharpness<=design['maximum_median_width_over_observed_score'])
        summary[method]['source_screen_passed']=summary[method]['predeclared_coverage_screen_passed']and summary[method]['predeclared_sharpness_screen_passed']
    return summary


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--design',type=Path,default=ROOT/'configs/materials.transfer-fit.json');a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False);design_raw=a.design.read_bytes();design=json.loads(design_raw)
    reservation_path=ROOT/design['reservation'];reservation_raw=reservation_path.read_bytes();reservation=json.loads(reservation_raw)
    if (reservation['schema_version']!='materials-transfer-reservation-1'or any(reservation[k]is not False for k in ('model_fitted','calibration_fitted','new_evaluation_executed','physical_execution'))
        or any(design[k]!=v for k,v in reservation['proposed_model'].items())or design['minimum_empirical_coverage']!=.9
        or design['maximum_median_width_over_observed_score']!=2.):raise ValueError('Frozen reservation and predeclared fit/screen required')
    frozen=output/'frozen';(frozen/'empirical').mkdir(parents=True)
    (frozen/'design.json').write_bytes(design_raw);(frozen/'reservation.json').write_bytes(reservation_raw)
    source=ROOT/reservation['source_assessment'];raw=(source/'parameterspace.csv').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARAMETERS_SHA256:raise ValueError('Published source table changed')
    (frozen/'empirical/parameterspace.csv').write_bytes(raw)
    sources=[Path(__file__),ROOT/'labenv/materials_transfer.py',ROOT/'labenv/materials_uncertainty.py',ROOT/'labenv/owned_command.py'];hashes={}
    for file in sources:
        name=str(file.relative_to(ROOT));dest=output/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);data=file.read_bytes();dest.write_bytes(data);hashes[name]=hashlib.sha256(data).hexdigest()
    run=dict(status='frozen',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),source_sha256=hashes,
        frozen_input_sha256={str(file.relative_to(output)):hashlib.sha256(file.read_bytes()).hexdigest()for file in frozen.rglob('*')if file.is_file()},
        model_fitted=False,calibration_fitted=False,evaluation_executed=False,actual_model_inference=False,gpu_used=False,
        physical_execution=False,adaptive_coverage_qualified=False,empirical_new_material_validation=False)
    def save(name,data):(output/name).write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    def digest(name):return hashlib.sha256((output/name).read_bytes()).hexdigest()
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=value for name,value in hashes.items()):raise RuntimeError('Source bytes changed during execution')
        if any(digest(name)!=value for name,value in run['frozen_input_sha256'].items()):raise RuntimeError('Frozen input changed')
    save('run.json',run)
    try:
        training=source_role(raw,reservation,'training');public=[dict(id=r['id'],geometry=r['geometry'])for r in training]
        prior=FixedMaterialPrior.fit(public,{r['id']:r['score_J_per_kg']for r in training},length_scale=design['length_scale'],diagonal_regularizer=design['diagonal_regularizer'])
        save('training-records.json',training);save('model.json',prior.metadata);np.savez_compressed(output/'model-arrays.npz',**prior.arrays)
        run.update(status='model_frozen',model_fitted=True,model_finished_utc=datetime.now(timezone.utc).isoformat(),
            model_sha256=digest('model.json'),model_arrays_sha256=digest('model-arrays.npz'),training_records_sha256=digest('training-records.json'))
        guard();save('run.json',run)
        calibration=scored_predictions(prior,source_role(raw,reservation,'calibration'),design)
        profile=dict(schema_version='materials-transfer-profile-1',model_sha256=run['model_sha256'],model_arrays_sha256=run['model_arrays_sha256'],
            reservation_sha256=hashlib.sha256(reservation_raw).hexdigest(),alpha=design['calibration_alpha'],minimum_std_log1p=design['minimum_std_log1p'],
            source_prior=residual_quantile([r['normalized_residual']for r in calibration],design['calibration_alpha']),
            constant_baseline=residual_quantile([r['baseline_normalized_residual']for r in calibration],design['calibration_alpha']),
            scope='Geometry-disjoint source assessment only, with zero local observations; no adaptive or physical confidence guarantee.',
            adaptive_coverage_qualified=False,physical_validation=False)
        save('calibration-records.json',calibration);save('profile.json',profile)
        run.update(status='calibration_frozen',calibration_fitted=True,calibration_finished_utc=datetime.now(timezone.utc).isoformat(),
            calibration_records_sha256=digest('calibration-records.json'),profile_sha256=digest('profile.json'))
        guard();save('run.json',run)
        evaluation=scored_predictions(prior,source_role(raw,reservation,'evaluation'),design);summary=assess(evaluation,profile,design)
        save('evaluation-records.json',evaluation);save('evaluation-summary.json',summary)
        if any(digest(name)!=run[key]for name,key in [('model.json','model_sha256'),('model-arrays.npz','model_arrays_sha256'),('profile.json','profile_sha256')]):raise RuntimeError('Model/profile changed during assessment')
        guard();run.update(status='completed',evaluation_executed=True,evaluation_finished_utc=datetime.now(timezone.utc).isoformat(),
            evaluation_records_sha256=digest('evaluation-records.json'),summary_sha256=digest('evaluation-summary.json'),
            source_predictive_screen_passed=summary['source_prior']['source_screen_passed'])
        print(json.dumps(summary,indent=2),flush=True)
    except BaseException as exc:run.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:run['finished_utc']=datetime.now(timezone.utc).isoformat();save('run.json',run)


if __name__=='__main__':main()
