"""Retain independent mutations of matched biology sources and acquisition units.

This qualifies rejection of altered evidence, not predictive biological fidelity.
The original study is immutable; every modified JSON and assessment is retained.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.biology_matched_audit import audit_run
from labenv.biology_matched_assessment import SOURCES
from labenv.owned_command import watch_parent


def cases(lysate):
    return [
        ('altered_optical_value','recorded-reader-acquisitions.json',
         lambda d:d[0]['groups'][0]['observations'][0].__setitem__('fluorescence_au',123456.),
         'recorded_optical_reads_exact_original_bytes_and_shared_reactions'),
        ('invented_preparation','recorded-reader-acquisitions.json',
         lambda d:d[0].__setitem__('new_preparations_generated',1),
         'recorded_optical_reads_exact_original_bytes_and_shared_reactions'),
        ('renamed_source_plate','recorded-reader-acquisitions.json',
         lambda d:d[0].__setitem__('source_plate_id','invented-independent-plate'),
         'recorded_optical_reads_exact_original_bytes_and_shared_reactions'),
        ('changed_acquisition_revision','recorded-reader-acquisitions.json',
         lambda d:d[0].__setitem__('source_revision','0'*40),
         'recorded_optical_reads_exact_original_bytes_and_shared_reactions'),
        ('technical_scans_counted_as_reactions','recorded-reader-units.json',
         lambda d:d.__setitem__('distinct_reaction_wells',d['technical_observations']),
         'technical_rereads_and_panel_views_not_new_preparations'),
        ('duplicate_preparation_identity',lysate+'/matrix.json',
         lambda d:d['preparation_ids'].__setitem__(1,d['preparation_ids'][0]),
         lysate+'-unique_declared_simulated_preparations'),
        ('altered_sampled_matrix',lysate+'/matrix.json',
         lambda d:d['means_au'][0].__setitem__(0,d['means_au'][0][0]+100),
         lysate+'-raw_generated_triplicates_bind_every_matrix_entry'),
        ('altered_recipe_field',lysate+'/conditioning.json',
         lambda d:d['formulations'][0]['composition'].__setitem__('K_gluta','987654'),
         lysate+'-exact_original_conditioning_and_recipe_controls'),
        ('promoted_predictive_coverage',lysate+'/predictive-panel.json',
         lambda d:d.__setitem__('pooled_group_coverage',1.),
         lysate+'-exact_comparison_predictions_and_exclusions')]


def manifest(folder):
    return {str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob('*')if p.is_file()}


def main():
    watch_parent()
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--study',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    source=a.study.resolve();out=a.output.resolve()
    if out.is_relative_to(source)or source.is_relative_to(out):p.error('Study and fresh assessment must be separate directories')
    config=json.loads((source/'config.json').read_text());out.mkdir(parents=True,exist_ok=False)
    sources=[ROOT/name for name in SOURCES]
    for path in sources:(out/path.name).write_bytes(path.read_bytes())
    before=manifest(source);base=audit_run(source)
    (out/'baseline-audit.json').write_text(json.dumps(base,indent=2,allow_nan=False)+'\n')
    checks=[dict(name='original_source_acquisition_and_sampling_verified',passed=base['execution_integrity_passed']is True
                 and base['empirical_generalization_qualified']is False and base['physical_execution_qualified']is False)]
    for name,file,change,target in cases(config['cohorts'][0]['lysate']):
        case=out/name;case.mkdir()
        with tempfile.TemporaryDirectory(prefix='autolab-matched-biology-audit-')as tmp:
            folder=Path(tmp)/'study';shutil.copytree(source,folder);data=json.loads((folder/file).read_text());change(data)
            raw=(json.dumps(data,allow_nan=False)+'\n').encode();(folder/file).write_bytes(raw)
            (case/Path(file).name).write_bytes(raw);result=audit_run(folder)
            (case/'audit.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
            rejected=any(r['name']==target and r['passed']is False for r in result['checks'])
            checks.append(dict(name=name,passed=result['status']=='failed'and result['error']is None and rejected,
                expected_rejected_check=target,modified_file=file,modified_sha256=hashlib.sha256(raw).hexdigest()))
    checks.append(dict(name='original_evidence_unchanged',passed=before==manifest(source)))
    checks.append(dict(name='assessment_sources_unchanged',passed=all(path.read_bytes()==(out/path.name).read_bytes()for path in sources)))
    result=dict(status='passed'if all(c['passed']for c in checks)else'failed',checks=checks,scope=__doc__,
        original_study=str(source.relative_to(ROOT))if source.is_relative_to(ROOT)else str(source),original_input_sha256=before,
        baseline_audit_sha256=hashlib.sha256((out/'baseline-audit.json').read_bytes()).hexdigest(),
        empirical_generalization_qualified=False,physical_execution_qualified=False,
        source_sha256={str(path.relative_to(ROOT)):hashlib.sha256(path.read_bytes()).hexdigest()for path in sources},
        reconstruction='Copy the unchanged original study, then replace modified_file with the retained JSON bytes before reassessment.')
    (out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('BIOLOGY MATCHED AUDITOR',result['status'],len(checks),'checks',flush=True)
    return 0 if result['status']=='passed'else 1


if __name__=='__main__':raise SystemExit(main())
