"""Reconstruct residual calibration and assessment from exact published rows.

The auditor uses its own GP linear solve, source selection, quantile and interval
arithmetic. Coverage is descriptive for the frozen random-panel design; this does
not award adaptive, physical, independent-batch or new-material qualification.
"""
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import random
from statistics import median

import numpy as np

PARAMETERS_SHA256 = 'd122dac85ae5b84d25bc3830931530a2759b3c1b4f32c101a25397ff0ddc7f2e'
SOURCES = {'scripts/characterize_materials_uncertainty.py', 'labenv/materials_acquisition.py',
           'labenv/materials_uncertainty.py', 'labenv/owned_command.py'}
PROFILE_FIELDS = {'schema_version', 'scope', 'parameters_sha256', 'design_sha256',
    'calibration_campaign', 'excluded_evaluation_campaign', 'panel_size', 'alpha',
    'minimum_std_log1p', 'quantiles', 'selection_policy', 'adaptive_coverage_qualified', 'physical_validation'}
PROFILE_SCOPE = ('Residual scaling fitted on separate published campaign panels. '
    'Random-panel assessment does not qualify coverage for adaptive selection, '
    'new materials, new apparatus or independent laboratory batches.')


def independent_predictions(raw, design, campaign):
    rows = [{k.strip(): v for k, v in row.items()} for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))]
    rows = [r for r in rows if int(r['campaignid']) == campaign and .001 <= float(r['mass'])/1000 <= .05 and float(r['toughness']) >= 0]
    rows.sort(key=lambda r: tuple(float(r[k]) for k in ('n', 'theta', 'r', 't')))
    random.Random(design['seed'] + campaign).shuffle(rows)
    result = []; all_ids = []; size = design['panel_size']
    if len(rows) < size*design['panels_per_campaign']: raise ValueError('Missing source panel rows')
    for panel in range(design['panels_per_campaign']):
        data = rows[panel*size:(panel+1)*size]
        ids = [f"campaign-{campaign}/n{r['n']}_theta{r['theta']}_r{r['r']}_t{r['t']}" for r in data]
        all_ids += ids
        x = np.array([[float(r[k]) for k in ('n', 'theta', 'r', 't')] for r in data])
        x = (x-x.min(axis=0))/np.maximum(np.ptp(x, axis=0), 1e-12)
        y = np.array([float(r['toughness'])/(float(r['mass'])/1000) for r in data])
        for n in design['observed_counts']:
            logs = np.log1p(y[:n]); center = float(logs.mean()); scale = max(float(logs.std()), .1)
            k = np.exp(-.5*np.sum((x[:n,None,:]-x[None,:n,:])**2,axis=-1)/.5**2) + np.eye(n)*1e-6
            cross = np.exp(-.5*np.sum((x[n]-x[:n])**2, axis=-1)/.5**2)
            mean = center+scale*float(cross@np.linalg.solve(k, (logs-center)/scale))
            std = scale*math.sqrt(max(0., 1-float(cross@np.linalg.solve(k,cross))))
            residual = abs(math.log1p(float(y[n]))-mean)/max(std, design['minimum_std_log1p'])
            public = [dict(id=f'candidate-{i:02d}',geometry={key:float(r[key]) for key in ('n','theta','r','t')},tested=i<n) for i,r in enumerate(data)]
            result.append(dict(panel=panel, observed_count=n, training_source_ids=ids[:n], query_source_id=ids[n],
                query_printer=data[n]['printerid'], candidate=f'candidate-{n:02d}', public_candidates=public,
                released_scores_J_per_kg={f'candidate-{i:02d}':float(y[i]) for i in range(n)},
                mean_log1p_score=mean, std_log1p_score=std, actual_J_per_kg=float(y[n]),
                standardized_absolute_residual=residual))
    if len(set(all_ids)) != len(all_ids): raise ValueError('Source panels overlap')
    return result, all_ids


def numerical_equal(a, b):
    return type(a) in (int,float) and type(b) in (int,float) and math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-10)


def bounds(mean, std, multiplier, floor):
    if multiplier is None: return dict(lower_J_per_kg=0.,upper_J_per_kg=None,unbounded_above=True)
    delta = multiplier*max(std,floor)
    lower = max(0.,math.expm1(max(-745.,mean-delta)))
    try: upper = max(0.,math.expm1(mean+delta))
    except OverflowError: upper = None
    return dict(lower_J_per_kg=lower,upper_J_per_kg=upper,unbounded_above=upper is None)


def audit(folder):
    folder = Path(folder).resolve(); checks = []; inputs = {}; error = None; coverage = {}
    def check(name, value): checks.append(dict(name=name,passed=bool(value)))
    def bind(name, expected=None):
        p = (folder/name).resolve()
        if not p.is_relative_to(folder): raise ValueError('Escaping assessment evidence')
        raw = p.read_bytes(); digest = hashlib.sha256(raw).hexdigest(); inputs[name] = digest
        if expected is not None and digest != expected: raise ValueError('Changed source assessment evidence: '+name)
        return raw
    try:
        study = json.loads(bind('study.json')); design_raw = bind('design.json',study['design_sha256']); design = json.loads(design_raw)
        raw = bind('parameterspace.csv',PARAMETERS_SHA256)
        if set(study['source_sha256']) != SOURCES: raise ValueError('Complete executed source set required')
        for name,digest in study['source_sha256'].items(): bind('sources/'+name,digest)
        calibration = json.loads(bind('calibration-records.json',study['calibration_records_sha256']))
        profile = json.loads(bind('profile.json',study['profile_sha256']))
        evaluated = json.loads(bind('evaluation-records.json',study['evaluation_records_sha256']))
        summary = json.loads(bind('evaluation-summary.json',study['summary_sha256']))
        check('complete_study_without_scope_upgrade',study['status']=='completed' and all(study[k] is False for k in ('gpu_used','actual_model_inference','physical_execution','adaptive_coverage_qualified','empirical_new_material_validation')))
        check('exact_frozen_design_and_source', design['schema_version']=='materials-uncertainty-design-1'
            and design['calibration_campaign']==2 and design['evaluation_campaign']==3 and design['panel_size']==12
            and design['panels_per_campaign']==40 and design['observed_counts']==[2,4,6] and design['seed']==20261023
            and design['alpha']==.1 and design['minimum_std_log1p']==.05 and design['normal_multiplier']==1.6448536269514722
            and design['selection_policy']=='random_order_without_replacement' and design['parameters_sha256']==PARAMETERS_SHA256)
        expected_calibration, cal_ids = independent_predictions(raw,design,design['calibration_campaign'])
        expected_evaluation, eval_ids = independent_predictions(raw,design,design['evaluation_campaign'])
        check('source_specimens_disjoint_between_fit_and_assessment',not set(cal_ids)&set(eval_ids) and len(cal_ids)==len(eval_ids)==480)
        float_keys = {'mean_log1p_score','std_log1p_score','actual_J_per_kg','standardized_absolute_residual'}
        for label,actual,expected in [('calibration',calibration,expected_calibration),('evaluation',evaluated,expected_evaluation)]:
            check(label+'_complete_row_order_and_source_ancestry',len(actual)==len(expected) and all(
                all(row[key]==wanted[key] for key in wanted if key not in float_keys) for row,wanted in zip(actual,expected)))
            check(label+'_independent_gp_and_source_score_reconstruction',len(actual)==len(expected) and all(
                all(numerical_equal(row[key],wanted[key]) for key in float_keys) for row,wanted in zip(actual,expected)))
        expected_quantiles = {}
        for n in design['observed_counts']:
            scores = sorted(r['standardized_absolute_residual'] for r in expected_calibration if r['observed_count']==n)
            rank = math.ceil((len(scores)+1)*(1-design['alpha']))
            expected_quantiles[str(n)] = dict(n=len(scores),rank=rank,multiplier=scores[rank-1] if rank<=len(scores) else None)
        check('profile_fitted_only_to_calibration_source',set(profile['quantiles'])==set(expected_quantiles) and all(
            profile['quantiles'][key]['n']==wanted['n'] and profile['quantiles'][key]['rank']==wanted['rank']
            and numerical_equal(profile['quantiles'][key]['multiplier'],wanted['multiplier']) for key,wanted in expected_quantiles.items()))
        check('profile_domain_and_nonqualification_preserved',set(profile)==PROFILE_FIELDS
            and profile['scope']==PROFILE_SCOPE and profile['schema_version']=='materials-residual-profile-1'
            and profile['design_sha256']==study['design_sha256'] and profile['parameters_sha256']==PARAMETERS_SHA256
            and profile['calibration_campaign']==2 and profile['excluded_evaluation_campaign']==3
            and profile['panel_size']==12 and profile['alpha']==.1 and profile['minimum_std_log1p']==.05
            and profile['adaptive_coverage_qualified'] is False and profile['physical_validation'] is False
            and profile['selection_policy']==design['selection_policy'])
        chronology = [study[k] for k in ['started_utc','calibration_finished_utc','evaluation_finished_utc','finished_utc']]
        check('calibration_frozen_before_evaluation_finished',all(a<=b for a,b in zip(chronology,chronology[1:])))
        rows_ok = []; summary_ok = []
        for n in design['observed_counts']:
            actual = [r for r in evaluated if r['observed_count']==n]
            expected = [r for r in expected_evaluation if r['observed_count']==n]
            multiplier=expected_quantiles[str(n)]['multiplier']; covered=[]; normal=[]; widths=[]
            for row,wanted in zip(actual,expected):
                predicted=bounds(wanted['mean_log1p_score'],wanted['std_log1p_score'],multiplier,.05)
                baseline=bounds(wanted['mean_log1p_score'],wanted['std_log1p_score'],design['normal_multiplier'],.05)
                truth=wanted['actual_J_per_kg']
                def inside(interval): return interval['lower_J_per_kg']<=truth and (interval['upper_J_per_kg'] is None or truth<=interval['upper_J_per_kg'])
                c=inside(predicted);b=inside(baseline);covered.append(c);normal.append(b)
                for key,w in [('residual_interval',predicted),('normal_heuristic_interval',baseline)]:
                    got=row[key];rows_ok.append(set(got)==set(w) and got['unbounded_above']==w['unbounded_above'] and
                        numerical_equal(got['lower_J_per_kg'],w['lower_J_per_kg']) and
                        (got['upper_J_per_kg'] is None if w['upper_J_per_kg'] is None else numerical_equal(got['upper_J_per_kg'],w['upper_J_per_kg'])))
                rows_ok.append(row['residual_interval_covers'] is c and row['normal_heuristic_covers'] is b)
                if predicted['upper_J_per_kg'] is not None: widths.append((predicted['upper_J_per_kg']-predicted['lower_J_per_kg'])/max(truth,1e-12))
            wanted=dict(n=len(expected),residual_covered=sum(covered),normal_covered=sum(normal),
                residual_coverage=sum(covered)/len(expected),normal_coverage=sum(normal)/len(expected),residual_multiplier=multiplier,
                finite_interval_count=len(widths),median_width_over_observed_score=median(widths) if widths else None,
                observed_coverage_meets_nominal=sum(covered)/len(expected)>=.9)
            coverage[str(n)]=wanted
            got=summary[str(n)];summary_ok.append(set(got)==set(wanted) and all(
                (got[key] is value if type(value) is bool or value is None else numerical_equal(got[key],value)) for key,value in wanted.items()))
        check('all_assessment_intervals_and_coverage_recomputed',bool(rows_ok) and all(rows_ok))
        check('all_coverage_and_width_summaries_recomputed',len(summary)==3 and all(summary_ok))
        check('reported_coverage_success_not_substituted_for_integrity',study['random_panel_nominal_coverage_met'] is all(r['observed_coverage_meets_nominal'] for r in coverage.values()))
    except (OSError,ValueError,KeyError,TypeError,IndexError,ZeroDivisionError,OverflowError) as exc:
        error=repr(exc);check('complete_readable_reconstructable_evidence',False)
    integrity=bool(checks) and all(c['passed'] for c in checks)
    return dict(status='source_assessment_verified' if integrity else 'failed',execution_integrity_passed=integrity,
        random_panel_nominal_coverage_met=integrity and bool(coverage) and all(r['observed_coverage_meets_nominal'] for r in coverage.values()),
        adaptive_coverage_qualified=False,physical_validation=False,empirical_new_material_validation=False,
        source_campaigns_are_independent_batches=False,checks=checks,error=error,coverage=coverage,input_sha256=inputs,
        audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),scope=__doc__)
