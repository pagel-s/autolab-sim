"""Retain targeted mutations of the sampling study; no empirical biology claim."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.biology_repeat_audit import audit_run


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--study',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    source=a.study.resolve();out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),ROOT/'labenv/biology_repeat_audit.py',ROOT/'labenv/biology_repeat_validation.py']
    for s in sources:(out/s.name).write_bytes(s.read_bytes())
    before={str(p.relative_to(source)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
    base=audit_run(source);(out/'baseline-audit.json').write_text(json.dumps(base,indent=2)+'\n')
    rows=[dict(name='original_sampling_study_verified',passed=base['numerical_verification_passed']is True and base['empirical_validation_passed']is False)]
    cases=[
        ('altered_matrix_reading','matrix.json',lambda d:d['means_au'][0].__setitem__(0,d['means_au'][0][0]+100),'actual_generated_readouts_match_every_matrix_row'),
        ('duplicate_preparation_identity','matrix.json',lambda d:d['preparation_ids'].__setitem__(1,d['preparation_ids'][0]),'complete_unique_simulated_preparation_set'),
        ('invented_reread','rereads.json',lambda d:d[0]['second']['formulations'][0]['readings'][0].__setitem__('fluorescence_au',0),'rereads_are_same_observation_not_new_preparations'),
        ('changed_conditioning_statistics','parameters.json',lambda d:d[0].__setitem__('mean_au',d[0]['mean_au']+100),'conditioning_statistics_recomputed_from_original_csv')]
    for name,file,change,target in cases:
        case=out/name;case.mkdir()
        with tempfile.TemporaryDirectory(prefix='autolab-biology-audit-') as tmp:
            folder=Path(tmp)/'study';shutil.copytree(source,folder);data=json.loads((folder/file).read_text());change(data)
            raw=(json.dumps(data)+'\n').encode();(folder/file).write_bytes(raw);(case/file).write_bytes(raw)
            result=audit_run(folder);(case/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
            rejected=next((r['passed']is False for r in result['checks'] if r['name']==target),False)
            rows.append(dict(name=name,passed=result['status']=='failed' and result['error']is None and rejected,
                expected_rejected_check=target,modified_file=file,modified_sha256=hashlib.sha256(raw).hexdigest()))
    after={str(p.relative_to(source)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source.rglob('*') if p.is_file()}
    rows.append(dict(name='original_evidence_unchanged',passed=before==after))
    result=dict(status='passed' if all(r['passed'] for r in rows) else 'failed',checks=rows,scope=__doc__,original_input_sha256=before,
        source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},
        reconstruction='Copy the unchanged original study, then replace exactly modified_file with the retained case bytes before reassessment.')
    (out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print('BIOLOGY AUDITOR',result['status'],len(rows),'checks')
    if result['status']!='passed':raise RuntimeError('Biology auditor mutation qualification failed')


if __name__=='__main__':main()
