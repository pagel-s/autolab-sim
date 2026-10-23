"""Characterize exact-recipe source panels and finite optical reread ancestry.

CPU only. The unchanged conditional endpoint sampler is fitted to predeclared
source control groups, with predictions frozen before comparison scoring.
Physical plates, panel views, wells, optical reads and lysate batches are distinct.
No broad empirical validation or new biological experiment is claimed.
"""
import argparse
from datetime import datetime,timezone
import gzip
import hashlib
import json
from pathlib import Path
import re
from statistics import mean
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'scripts'))
from labenv.owned_command import watch_parent
from labenv.biology_source_panel import SourcePanel,role_recipes,REVISION
from labenv.biology_acquisition import RawAcquisition,RecordedReaderSequence,independent_units
from labenv.biology_repeats import SimulatedRepeatPlate
from labenv.biology_repeat_validation import source_parameters,read_panel,predictive_panel,assess_sampling,composition_key
from recorded_biology_controls import ControlledPlate


def main():
    watch_parent()
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--config',type=Path,default=ROOT/'configs/biology.matched-panels.json');a=p.parse_args()
    config=json.loads(a.config.read_text());n=config['simulated_preparations']
    if (config['schema_version']!='biology-matched-panels-1'or config['source_revision']!=REVISION
            or type(n)is not int or not 100<=n<=20000 or type(config['seed'])is not int or config['seed']<0
            or len({c['lysate']for c in config['cohorts']})!=len(config['cohorts'])or not config['cohorts']):p.error('Explicit pinned matched-panel study required')
    if any(type(config[k])not in(int,float)or not 0<=config[k]<=1 for k in ('batch_cv','noise_floor_cv'))or not 0<config['nominal_predictive_coverage']<1:p.error('Finite declared sampling parameters required')
    specs=[s for c in config['cohorts']for s in [c['conditioning'],*c['comparisons']]]
    if (any(not re.fullmatch(r'[A-Z][A-Z0-9_]{0,15}',c['lysate'])or not c['comparisons']for c in config['cohorts'])
            or any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',key)for key in config['acquisitions'])
            or len({s['panel']for s in specs})!=len(specs)):p.error('Distinct safe cohort/panel identities and nonempty comparisons required')
    if any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',s['panel'])or s['source_plate']not in config['acquisitions']for s in specs):p.error('Safe panel identifiers and declared raw acquisition required')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);(out/'config.json').write_bytes(a.config.read_bytes());(out/'sources').mkdir()
    source_names=['scripts/characterize_biology_matched_panels.py','labenv/biology_source_panel.py','labenv/biology_acquisition.py','labenv/biology_repeats.py',
        'labenv/biology_repeat_validation.py','labenv/biology_matched_audit.py','labenv/owned_command.py','scripts/recorded_biology.py','scripts/recorded_biology_controls.py']
    source_paths=[ROOT/name for name in source_names]
    for path in source_paths:(out/path.name).write_bytes(path.read_bytes())
    q=dict(status='preparing',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),empirically_validated=False,physical_execution=False,
        source_sha256={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest()for name in source_names},inputs={},cohorts=[],sampling_checkpoints=[])
    def save():
        path=out/'study.tmp';path.write_text(json.dumps(q,indent=2,allow_nan=False)+'\n');path.replace(out/'study.json')
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest for name,digest in q['source_sha256'].items()):raise RuntimeError('Biology matched-panel study sources changed')
        if a.config.read_bytes()!=(out/'config.json').read_bytes():raise RuntimeError('Predeclared biology panel design changed')
        for name,record in q['inputs'].items():
            if hashlib.sha256((out/name).read_bytes()).hexdigest()!=record['sha256']:raise RuntimeError('Frozen biology source changed')
    def snapshot(spec,name):
        root=(ROOT/'.cache/active_learning_cell_free').resolve();path=(root/spec['member']).resolve()
        if not path.is_relative_to(root):raise ValueError('Source member escaped pinned checkout')
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=spec['sha256']:raise ValueError('Pinned source checksum differs')
        relative='sources/'+name;(out/relative).write_bytes(raw);q['inputs'][relative]=dict(member=spec['member'],sha256=spec['sha256']);return raw
    save()
    try:
        roles_raw=snapshot(config['role_source'],'roles.csv');roles=role_recipes(roles_raw,config['role_source'])
        acquisitions={key:RawAcquisition(snapshot(spec,'acquisition-'+key+'.csv'),spec)for key,spec in config['acquisitions'].items()}
        for cohort in config['cohorts']:
            snapshot(cohort['conditioning'],cohort['lysate']+'-conditioning.csv')
            for spec in cohort['comparisons']:snapshot(spec,spec['panel']+'.csv')
        q['status']='sampling';q['design_frozen_utc']=datetime.now(timezone.utc).isoformat();save();guard()
        comparison_readouts=[]
        for cohort in config['cohorts']:
            q.update(status='sampling',active_lysate=cohort['lysate']);save()
            lysate=cohort['lysate'];folder=out/lysate;folder.mkdir();spec=cohort['conditioning']
            panel=SourcePanel((out/'sources'/(lysate+'-conditioning.csv')).read_bytes(),spec,lysate=lysate,roles=roles)
            lineage=acquisitions[spec['source_plate']].bind_endpoint(panel)
            (folder/'conditioning.json').write_text(json.dumps(panel.result('source','recorded-source'),indent=2)+'\n')
            (folder/'endpoint-lineage.json').write_text(json.dumps(lineage,indent=2)+'\n')
            parameters=source_parameters(panel.result('source','recorded-source'),config['noise_floor_cv'])
            (folder/'parameters.json').write_text(json.dumps(parameters,indent=2)+'\n')
            # The new source adapter must retain the same conditional statistics
            # as the selected control groups of the existing full source provider.
            original=ControlledPlate(lysate).result('original','original')
            old=[r for r in original['formulations']if all(w[0]in spec['well_rows']for w in r['candidate_wells'])]
            old_stats=source_parameters(dict(formulations=old),config['noise_floor_cv'])
            comparable=lambda values:sorted([{k:v for k,v in r.items()if k!='id'}for r in values],key=lambda r:r['composition'])
            if comparable(parameters)!=comparable(old_stats):raise RuntimeError('Selected conditioning statistics differ from the existing source provider')
            matrix=[];ids=[];rereads=[]
            with gzip.open(folder/'simulated-readouts.jsonl.gz','wt')as stream:
                for index in range(n):
                    identity=f'matched-{config["seed"]}-{lysate}-{index}';ids.append(identity)
                    plate=SimulatedRepeatPlate(panel,preparation_id=identity,seed=config['seed'],batch_cv=config['batch_cv'],noise_floor_cv=config['noise_floor_cv'])
                    result=plate.result('simulated-preparation','read-a');stream.write(json.dumps(result)+'\n')
                    matrix.append([mean(v['fluorescence_au']for v in r['readings'])for r in result['formulations']])
                    if index<8:rereads.append(dict(first=result,second=plate.result('simulated-preparation','read-b')))
            (folder/'matrix.json').write_text(json.dumps(dict(preparation_ids=ids,condition_order=[r['id']for r in parameters],means_au=matrix))+'\n')
            (folder/'rereads.json').write_text(json.dumps(rereads)+'\n')
            sampled=datetime.now(timezone.utc).isoformat();guard()
            q['sampling_checkpoints'].append(dict(lysate=lysate,finished_utc=sampled,
                matrix_sha256=hashlib.sha256((folder/'matrix.json').read_bytes()).hexdigest(),parameters_sha256=hashlib.sha256((folder/'parameters.json').read_bytes()).hexdigest()))
            q['status']='comparing';save()
            sampling=assess_sampling(matrix,parameters,batch_cv=config['batch_cv'],z_limit=6.)
            targets=[];target_clusters={};bindings=[]
            for target in cohort['comparisons']:
                source=SourcePanel((out/'sources'/(target['panel']+'.csv')).read_bytes(),target,lysate=lysate,roles=roles)
                raw=acquisitions[target['source_plate']];bindings.append(dict(panel=target['panel'],**raw.bind_endpoint(source)))
                targets.append(dict(plate=target['panel'],rows=source.rows));target_clusters[target['panel']]=raw.sha256
                reader=RecordedReaderSequence(source,raw)
                comparison_readouts.extend(reader.acquire(target['panel'],target['panel']+'-read-'+str(i))for i in range(1,6))
            prediction=predictive_panel(matrix,parameters,targets,coverage=config['nominal_predictive_coverage'])
            (folder/'predictive-panel.json').write_text(json.dumps(prediction,indent=2)+'\n')
            (folder/'comparison-lineage.json').write_text(json.dumps(bindings,indent=2)+'\n')
            (folder/'sampling-assessment.json').write_text(json.dumps(sampling,indent=2)+'\n')
            q['cohorts'].append(dict(lysate=lysate,sampling_finished_utc=sampled,comparison_finished_utc=datetime.now(timezone.utc).isoformat(),
                preparations=n,parameters_match_legacy_control_subset=True,panel_acquisition_clusters=target_clusters,
                sampling_verified=sampling['passed'],scored_groups=prediction['scored_groups'],normalized_groups=len(prediction['normalized_candidate_predictions']),
                raw_coverage=prediction['pooled_group_coverage'],normalized_coverage=prediction['normalized_candidate_coverage']))
            save()
        (out/'recorded-reader-acquisitions.json').write_text(json.dumps(comparison_readouts)+'\n')
        (out/'recorded-reader-units.json').write_text(json.dumps(independent_units(comparison_readouts),indent=2)+'\n')
        guard();q['status']='executed_unqualified'
    except BaseException as exc:q.update(status='failed',error=repr(exc));raise
    finally:q['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    from labenv.biology_matched_audit import audit_run
    result=audit_run(out);(out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('BIOLOGY MATCHED PANELS',result['status'],result.get('summary'),flush=True)
    return 0 if result['execution_integrity_passed']else 1


if __name__=='__main__':raise SystemExit(main())
