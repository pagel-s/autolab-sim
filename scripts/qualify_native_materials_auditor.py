"""Probe a completed native materials audit using changed temporary copies.

Exercises causal acquisition, actual choices, physical mass and source-curve
integrity. Original model/physics records remain read-only. These probes qualify
the named checks; they do not establish arbitrary tamper resistance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.native_material_campaign_audit import audit_campaign


def mutate(copy,name):
    def read(file):return json.loads((copy/file).read_text())
    def write(file,value):(copy/file).write_text(json.dumps(value,indent=2)+'\n')
    if name=='future_measurement_in_causal_context':
        file='scientist.json';value=read(file);row=value['decisions'][0]
        # Alter both the claimed context and the prompts consistently. The
        # independent causal reconstruction must still reject a future outcome.
        candidate=read('qualification.json')['completed_trials'][0]['candidate']
        score=read('qualification.json')['completed_trials'][0]['score_J_per_kg']
        row['public_context']['completed_retrieved_scores_J_per_kg'][candidate]=score
        for call in row['calls']:call['messages'][1]['content']=json.dumps(row['public_context'])
        write(file,value);return [file]
    if name=='substituted_actual_selection':
        file='qualification.json';value=read(file)
        a,b=value['decisions'][:2]
        a['candidate'],b['candidate']=b['candidate'],a['candidate']
        write(file,value);return [file]
    if name=='constant_mass_body_claim':
        file='batches/batch-000/session/physical/qualification.json';value=read(file)
        value['specimen_dynamics']['body_mass_kg'][0]=.008
        write(file,value);return [file]
    if name=='rescaled_public_measurement':
        file='qualification.json';value=read(file);trial=value['completed_trials'][0]
        trial['mass_kg']=.008;trial['score_J_per_kg']=trial['author_reported_energy_J']/.008
        write(file,value);return [file]
    if name=='altered_curve_with_updated_digest':
        # Updating an artifact's own digest must not bypass comparison against
        # the independently parsed pinned source archive.
        directory=copy/'batches/batch-000/session/physical'
        record_file=sorted(directory.glob('recorded-curves/*.json'))[0]
        value=json.loads(record_file.read_text())
        def alter(row):
            if isinstance(row,list):
                if row and all(isinstance(v,(float,int)) for v in row):row[-1]+=1.;return True
                return any(alter(v) for v in row)
            if isinstance(row,dict):
                for key in ('force_N','displacement_m','time_s'):
                    if key in row and isinstance(row[key],list) and row[key]:row[key][-1]+=1.;return True
                return any(alter(v) for v in row.values())
            return False
        if not alter(value):raise ValueError('No curve sample changed')
        old_digest=hashlib.sha256(record_file.read_bytes()).hexdigest()
        record_file.write_text(json.dumps(value,indent=2)+'\n')
        new_digest=hashlib.sha256(record_file.read_bytes()).hexdigest()
        changed=[str(record_file.relative_to(copy))]
        def replace(row):
            if isinstance(row,dict):return {k:replace(v) for k,v in row.items()}
            if isinstance(row,list):return [replace(v) for v in row]
            return new_digest if row==old_digest else row
        # Change claimed hashes wherever recorded, while preserving the file
        # path. Source comparison, rather than a self-hash, must reject this.
        for file in sorted(copy.rglob('*.json')):
            if file==record_file:continue
            original=json.loads(file.read_text());updated=replace(original)
            if updated!=original:
                file.write_text(json.dumps(updated,indent=2)+'\n');changed.append(str(file.relative_to(copy)))
        return changed
    raise ValueError(name)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run',type=Path)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();run=args.run.resolve();output=args.output.resolve()
    baseline=audit_campaign(run)
    if not baseline['execution_integrity_passed']:
        parser.error('A completed campaign with a passing independent audit is required')
    output.mkdir(parents=True,exist_ok=False)
    checks=[dict(name='original_execution_integrity',passed=True)];outcomes=[]
    expected_checks={
        'future_measurement_in_causal_context':'decision_0_only_past_completed_measurements',
        'substituted_actual_selection':'decision_0_real_choice_not_replaced',
        'constant_mass_body_claim':'batch-000_physical_specimen_loading_range_and_dimensions',
        'rescaled_public_measurement':'batch-000_world_0_score_uses_actual_contact_mass',
        'altered_curve_with_updated_digest':'_numerical_job_load_and_result'}
    for name in ('future_measurement_in_causal_context','substituted_actual_selection',
                 'constant_mass_body_claim','rescaled_public_measurement','altered_curve_with_updated_digest'):
        with tempfile.TemporaryDirectory(prefix='autolab-native-materials-audit-') as tmp:
            copy=Path(tmp)/'campaign';shutil.copytree(run,copy)
            changed=mutate(copy,name);result=audit_campaign(copy)
            failed=[r['name'] for r in result['checks'] if not r['passed']]
            rejected_by_target=any(r.endswith(expected_checks[name]) for r in failed)
            checks.append(dict(name=name,passed=bool(changed) and not result['execution_integrity_passed']
                and result.get('error') is None and rejected_by_target))
            outcomes.append(dict(name=name,changed_files=changed,audit_status=result['status'],
                failed_checks=failed,target_check_suffix=expected_checks[name],target_rejection_verified=rejected_by_target,error=result.get('error')))
    checks.append(dict(name='original_input_bytes_unchanged',passed=all(
        hashlib.sha256((run/name).read_bytes()).hexdigest()==sha for name,sha in baseline['input_sha256'].items())))
    sources=[Path(__file__),*(ROOT/'labenv'/name for name in (
        'native_material_campaign_audit.py','native_material_catalog.py','native_session_audit.py',
        'native_recorded_audit.py','native_specimens.py','native_scientific_plan.py',
        'native_control_audit.py','native_numeric_audit.py','materials_acquisition.py','model_choice.py','native_placement.py','native_placement_audit.py')),
        ROOT/'scripts/recorded_materials.py']
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    report=dict(status='passed' if all(r['passed'] for r in checks) else 'failed',checks=checks,
        mutations=outcomes,baseline_status=baseline['status'],run=str(run.relative_to(ROOT)),scope=__doc__,
        input_sha256={str((run/name).relative_to(ROOT)):sha for name,sha in baseline['input_sha256'].items()},
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources})
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['status'],len(checks),'checks')
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
