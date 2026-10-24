"""Freeze, fit and assess source-separated residual intervals on published data.

No GPU or model inference. This assesses random-panel predictions, not physical
laboratory execution or coverage under adaptive experimental selection.
"""
import argparse
from datetime import datetime, timezone
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import random
from statistics import median
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from labenv.materials_acquisition import propose
from labenv.materials_uncertainty import PROFILE_SCOPE, ResidualUncertainty, interval, residual_quantile
from labenv.owned_command import watch_parent


def panels(raw, design, campaign):
    rows = [{k.strip(): v for k, v in row.items()} for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))]
    rows = [r for r in rows if int(r['campaignid']) == campaign and .001 <= float(r['mass']) / 1000 <= .05 and float(r['toughness']) >= 0]
    rows.sort(key=lambda r: tuple(float(r[k]) for k in ('n', 'theta', 'r', 't')))
    random.Random(design['seed'] + campaign).shuffle(rows)
    count = design['panel_size']; needed = count * design['panels_per_campaign']
    if len(rows) < needed: raise ValueError('Insufficient eligible source rows for disjoint panels')
    result = []
    for start in range(0, needed, count):
        data = rows[start:start+count]
        public = [dict(id=f'candidate-{i:02d}', geometry={k: float(r[k]) for k in ('n', 'theta', 'r', 't')}, tested=False) for i, r in enumerate(data)]
        identities = [f"campaign-{campaign}/n{r['n']}_theta{r['theta']}_r{r['r']}_t{r['t']}" for r in data]
        if len(set(identities)) != count: raise ValueError('Duplicate published specimen identity')
        scores = [float(r['toughness']) / (float(r['mass']) / 1000) for r in data]
        result.append(dict(index=start//count, public=public, identities=identities, scores=scores, printers=[r['printerid'] for r in data]))
    if len({key for p in result for key in p['identities']}) != needed:
        raise ValueError('Panels share a source specimen')
    return result


def predict_panels(source_panels, design):
    result = []
    for panel in source_panels:
        for observed in design['observed_counts']:
            public = [dict(c, tested=i < observed) for i, c in enumerate(panel['public'])]
            scores = {c['id']: panel['scores'][i] for i, c in enumerate(public[:observed])}
            proposal = propose(public, scores)
            query = next(p for p in proposal['predictions'] if p['candidate'] == public[observed]['id'])
            truth = panel['scores'][observed]
            residual = abs(math.log1p(truth) - query['mean_log1p_score']) / max(query['std_log1p_score'], design['minimum_std_log1p'])
            result.append(dict(panel=panel['index'], observed_count=observed,
                training_source_ids=panel['identities'][:observed], query_source_id=panel['identities'][observed],
                query_printer=panel['printers'][observed], candidate=query['candidate'],
                public_candidates=public, released_scores_J_per_kg=scores,
                mean_log1p_score=query['mean_log1p_score'], std_log1p_score=query['std_log1p_score'],
                actual_J_per_kg=truth, standardized_absolute_residual=residual))
    return result


def evaluate(rows, profile, design):
    groups = {}
    for observed in design['observed_counts']:
        selected = [r for r in rows if r['observed_count'] == observed]
        q = profile['quantiles'][str(observed)]['multiplier']; calibrated = []; normal = []; ratios = []
        for row in selected:
            arguments = (row['mean_log1p_score'], row['std_log1p_score'])
            predicted = interval(*arguments, q, design['minimum_std_log1p'])
            baseline = interval(*arguments, design['normal_multiplier'], design['minimum_std_log1p'])
            truth = row['actual_J_per_kg']
            def covered(bounds): return bounds['lower_J_per_kg'] <= truth and (bounds['upper_J_per_kg'] is None or truth <= bounds['upper_J_per_kg'])
            row['residual_interval'] = predicted; row['normal_heuristic_interval'] = baseline
            row['residual_interval_covers'] = covered(predicted); row['normal_heuristic_covers'] = covered(baseline)
            calibrated.append(covered(predicted)); normal.append(covered(baseline))
            if predicted['upper_J_per_kg'] is not None: ratios.append((predicted['upper_J_per_kg']-predicted['lower_J_per_kg']) / max(truth, 1e-12))
        groups[str(observed)] = dict(n=len(selected), residual_covered=sum(calibrated), normal_covered=sum(normal),
            residual_coverage=sum(calibrated)/len(selected), normal_coverage=sum(normal)/len(selected),
            residual_multiplier=q, finite_interval_count=len(ratios),
            median_width_over_observed_score=median(ratios) if ratios else None,
            observed_coverage_meets_nominal=sum(calibrated)/len(selected) >= 1-design['alpha'])
    return groups


def main():
    watch_parent(); parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--design', type=Path, default=ROOT/'configs/materials.uncertainty-study.json')
    args = parser.parse_args(); output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    design_bytes = args.design.read_bytes(); design = json.loads(design_bytes)
    if (design['schema_version'] != 'materials-uncertainty-design-1' or design['calibration_campaign'] == design['evaluation_campaign']
            or design['selection_policy'] != 'random_order_without_replacement' or design['panel_size'] != 12
            or design['observed_counts'] != [2, 4, 6] or design['panels_per_campaign'] != 40):
        raise ValueError('Explicit frozen random-panel design required')
    (output/'design.json').write_bytes(design_bytes)
    sources = [Path(__file__), ROOT/'labenv/materials_acquisition.py', ROOT/'labenv/materials_uncertainty.py', ROOT/'labenv/owned_command.py']
    hashes = {}
    for source in sources:
        name = str(source.relative_to(ROOT)); dest = output/'sources'/name; dest.parent.mkdir(parents=True, exist_ok=True)
        raw = source.read_bytes(); dest.write_bytes(raw); hashes[name] = hashlib.sha256(raw).hexdigest()
    study = dict(status='frozen', started_utc=datetime.now(timezone.utc).isoformat(), source_sha256=hashes,
        design_sha256=hashlib.sha256(design_bytes).hexdigest(), gpu_used=False, actual_model_inference=False,
        physical_execution=False, adaptive_coverage_qualified=False, empirical_new_material_validation=False)
    def save(name, value): (output/name).write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    save('study.json', study)
    try:
        with zipfile.ZipFile(ROOT/'.cache/datasets/CrossedBarrel.zip') as archive: raw = archive.read('parameterspace.csv')
        if hashlib.sha256(raw).hexdigest() != design['parameters_sha256']: raise ValueError('Published source table changed')
        (output/'parameterspace.csv').write_bytes(raw)
        calibration = predict_panels(panels(raw, design, design['calibration_campaign']), design)
        profile = dict(schema_version='materials-residual-profile-1', scope=PROFILE_SCOPE,
            parameters_sha256=design['parameters_sha256'], design_sha256=study['design_sha256'],
            calibration_campaign=design['calibration_campaign'], excluded_evaluation_campaign=design['evaluation_campaign'],
            panel_size=design['panel_size'], alpha=design['alpha'], minimum_std_log1p=design['minimum_std_log1p'],
            selection_policy=design['selection_policy'], adaptive_coverage_qualified=False, physical_validation=False,
            quantiles={str(n): residual_quantile([r['standardized_absolute_residual'] for r in calibration if r['observed_count']==n], design['alpha']) for n in design['observed_counts']})
        ResidualUncertainty(profile)
        save('calibration-records.json', calibration); save('profile.json', profile)
        study.update(status='calibration_frozen', calibration_finished_utc=datetime.now(timezone.utc).isoformat(),
            calibration_records_sha256=hashlib.sha256((output/'calibration-records.json').read_bytes()).hexdigest(),
            profile_sha256=hashlib.sha256((output/'profile.json').read_bytes()).hexdigest())
        save('study.json', study)
        evaluation = predict_panels(panels(raw, design, design['evaluation_campaign']), design)
        summary = evaluate(evaluation, profile, design); save('evaluation-records.json', evaluation)
        save('evaluation-summary.json', summary)
        if hashlib.sha256((output/'profile.json').read_bytes()).hexdigest() != study['profile_sha256']:
            raise ValueError('Profile changed after evaluation began')
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest for name,digest in hashes.items()):
            raise ValueError('Executed study sources changed')
        study.update(status='completed', evaluation_finished_utc=datetime.now(timezone.utc).isoformat(),
            evaluation_records_sha256=hashlib.sha256((output/'evaluation-records.json').read_bytes()).hexdigest(),
            summary_sha256=hashlib.sha256((output/'evaluation-summary.json').read_bytes()).hexdigest(),
            random_panel_nominal_coverage_met=all(row['observed_coverage_meets_nominal'] for row in summary.values()))
        print(json.dumps(summary, indent=2), flush=True)
    except BaseException as exc: study.update(status='failed', error=repr(exc)); raise
    finally: study['finished_utc']=datetime.now(timezone.utc).isoformat(); save('study.json',study)


if __name__ == '__main__': main()
