"""Reserve geometry-disjoint source roles before a new material-prior fit.

The preceding random-panel assessment is revealed developmental evidence. Every
geometry in those assessment panels is excluded from the new evaluation role.
No outcome or mass value influences this reservation. The public dataset itself
is not claimed globally unseen by this project or by pretrained language models.
"""
import argparse
from datetime import datetime,timezone
import csv
import hashlib
import io
import json
from pathlib import Path
import random
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.materials_uncertainty_audit import audit,independent_predictions,PARAMETERS_SHA256


def reserve(source):
    source=Path(source).resolve();assessment=audit(source)
    if not assessment['execution_integrity_passed']or assessment['random_panel_nominal_coverage_met']is not False:
        raise ValueError('This revision requires the exact complete revealed negative assessment')
    raw=(source/'parameterspace.csv').read_bytes();design=json.loads((source/'design.json').read_text())
    _,used=independent_predictions(raw,design,3)
    rows=[{k.strip():v for k,v in r.items()}for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))]
    geometry=lambda r:tuple(float(r[k])for k in ('n','theta','r','t'))
    identifier=lambda r:f"campaign-{r['campaignid']}/n{r['n']}_theta{r['theta']}_r{r['r']}_t{r['t']}"
    by_campaign={c:{geometry(r):identifier(r)for r in rows if int(r['campaignid'])==c}for c in (1,2,3)}
    if any(len(v)!=600 for v in by_campaign.values())or any(set(by_campaign[c])!=set(by_campaign[3])for c in (1,2)):
        raise ValueError('Exact matched geometry inventory across three source campaigns required')
    already_used={key for key,value in by_campaign[3].items()if value in set(used)}
    evaluation=set(by_campaign[3])-already_used
    remaining=sorted(already_used);random.Random(2026102302).shuffle(remaining)
    calibration=set(remaining[:120]);training=set(remaining[120:])
    if (len(training),len(calibration),len(evaluation))!=(360,120,120)or training&calibration or training&evaluation or calibration&evaluation:
        raise ValueError('Nonoverlapping 360/120/120 geometry roles required')
    roles={}
    for name,campaign,geometries in [('training',1,training),('calibration',2,calibration),('evaluation',3,evaluation)]:
        roles[name]=[dict(source_id=by_campaign[campaign][key],geometry=dict(zip(('n','theta','r','t'),key)))for key in sorted(geometries)]
    return dict(schema_version='materials-transfer-reservation-1',scope=__doc__,created_utc=datetime.now(timezone.utc).isoformat(),
        parameters_sha256=PARAMETERS_SHA256,source_assessment=str(source.relative_to(ROOT)),
        parent_design_sha256=hashlib.sha256((source/'design.json').read_bytes()).hexdigest(),
        parent_revealed_assessment_sha256=hashlib.sha256(json.dumps(assessment,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
        revealed_evaluation_role='developmental_evidence',selection_seed=2026102302,roles=roles,
        proposed_model=dict(kernel='fixed RBF',length_scale=.5,diagonal_regularizer=1e-6,target='log1p(J/kg)',
            target_standardization='training labels only',feature_standardization='training geometry minima/ranges only',
            calibration_alpha=.1,minimum_std_log1p=.05),
        model_fitted=False,calibration_fitted=False,new_evaluation_executed=False,physical_execution=False)


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--source',type=Path,default=ROOT/'reports/materials-uncertainty-001');parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    record=reserve(a.source);raw=Path(__file__).read_bytes();(out/'source.py').write_bytes(raw);record['reservation_source_sha256']=hashlib.sha256(raw).hexdigest()
    (out/'reservation.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    print({name:len(rows)for name,rows in record['roles'].items()})


if __name__=='__main__':main()
