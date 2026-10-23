"""Independent exact-recipe, raw-acquisition and conditional-sampling assessment.

Cross-panel agreement is descriptive; indexed files/technical rereads never
become new preparations or known independent lysate batches through this audit.
"""
from collections import defaultdict
import csv
from datetime import datetime
from decimal import Decimal
import gzip
import hashlib
import io
import json
import math
from pathlib import Path
from statistics import mean,stdev

from .biology_repeat_validation import assess_sampling,predictive_panel

FIELDS=('nad','folinic_acid','DNA','coa','RBS','peg','nucleo_mix','spermidin','pga','aa','trna','mg_gluta','hepes','camp','K_gluta','promoter')


def key(row):return tuple(str(Decimal(row[name]).normalize())for name in FIELDS)


def parse_endpoint(raw,spec,roles):
    forms=[];rows=[];seen=set()
    for line,record in enumerate(csv.DictReader(io.StringIO(raw.decode())),2):
        composition=key(record);wells=[record[f'well_{i}']for i in (1,2,3)];values=[float(record[f'value_{i}'])for i in (1,2,3)]
        signature=(composition,tuple(wells),tuple(values))
        if signature in seen:rows.append(dict(line=line,composition=list(composition),exclusion='duplicate_source_representation'));continue
        seen.add(signature);ambiguous=-1 in values
        entry=dict(line=line,composition=list(composition),candidate_wells=wells,reported=[v for v in values if v!=-1],ambiguous_well_mapping=ambiguous,raw_readings=values)
        if not all(w[0]in spec['well_rows']for w in wells):rows.append(dict(entry,exclusion='outside_predeclared_control_well_rows'));continue
        rows.append(entry);role=next((name for name,value in roles.items()if composition==value),'formulation')
        forms.append(dict(id=f'{spec["panel"]}-row-{line}',role=role,source_csv_line=line,candidate_wells=wells,
            mapping_status='ambiguous_after_source_outlier_reordering'if ambiguous else'source_column_mapping',composition={name:record[name]for name in FIELDS},
            readings=[dict(well=None if ambiguous else w,replicate_id=None if ambiguous else i+1,fluorescence_au=None if value==-1 else value,quality='source_rejected'if value==-1 else'reported')for i,(w,value)in enumerate(zip(wells,values))]))
    return forms,rows


def audit_run(folder):
    folder=Path(folder).resolve();checks=[];inputs={};error=None;comparisons=[];normalized=[];cohorts=[];clusters={};summary=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(name,expected=None):
        path=(folder/name).resolve()
        if not path.is_relative_to(folder)or not path.is_file():raise ValueError('Missing or escaping biology matched-panel evidence')
        raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest();inputs[str(path.relative_to(folder))]=digest
        if expected is not None and digest!=expected:raise ValueError('Biology matched-panel evidence changed')
        return raw
    def read(name,expected=None):return json.loads(bind(name,expected))
    try:
        study=read('study.json');config=read('config.json')
        check('executed_cpu_characterization_without_empirical_upgrade',study['status']=='executed_unqualified'and study['physical_execution']is False and study['empirically_validated']is False)
        check('declared_pinned_source_study',config['schema_version']=='biology-matched-panels-1'and config['source_revision']=='52816965250802a9243183ee391da7c09f08f069'
              and type(config['simulated_preparations'])is int and config['simulated_preparations']>=100 and len(study['cohorts'])==len(config['cohorts'])==len(study['sampling_checkpoints']))
        for name,digest in study['source_sha256'].items():bind(Path(name).name,digest)
        for name,record in study['inputs'].items():bind(name,record['sha256'])
        role_raw=bind('sources/roles.csv',config['role_source']['sha256']);role_rows=list(csv.DictReader(io.StringIO(role_raw.decode())))
        roles={role:key(next(r for r in role_rows if set(r[f'well_{i}']for i in (1,2,3))==set(config['role_source'][role+'_wells'])))for role in ('background','reference')}
        acquisitions={}
        for name,spec in config['acquisitions'].items():
            raw=bind('sources/acquisition-'+name+'.csv',spec['sha256'])
            acquisitions[name]={r['name']:[r[f'Time_{i}']for i in range(1,6)]for r in csv.DictReader(io.StringIO(raw.decode()))}
        reader_expected=[]
        for cohort,record,checkpoint in zip(config['cohorts'],study['cohorts'],study['sampling_checkpoints']):
            lysate=cohort['lysate'];spec=cohort['conditioning'];prefix=lysate+'/'
            forms,source_rows=parse_endpoint(bind('sources/'+lysate+'-conditioning.csv',spec['sha256']),spec,roles)
            conditioning=read(prefix+'conditioning.json');parameters=read(prefix+'parameters.json');matrix=read(prefix+'matrix.json')
            expected=[]
            for row in forms:
                values=[v['fluorescence_au']for v in row['readings']if v['quality']=='reported'];center=mean(values)
                expected.append(dict(id=row['id'],role=row['role'],composition=list(key(row['composition'])),mean_au=center,
                    within_cv=max(stdev(values)/center if center else 0,config['noise_floor_cv']),reported_source_readings=values))
            check(lysate+'-exact_original_conditioning_and_recipe_controls',conditioning['formulations']==forms and parameters==expected
                  and conditioning['lysate']==lysate and conditioning['sha256']==spec['sha256']and conditioning['provenance']=='recorded_data'
                  and conditioning['source_plate_id']==spec['source_plate']and len(forms)==spec['expected_groups']
                  and all(sum(r['role']==role for r in forms)==1 for role in ('background','reference')))
            n=config['simulated_preparations'];ids=[f'matched-{config["seed"]}-{lysate}-{i}'for i in range(n)]
            check(lysate+'-unique_declared_simulated_preparations',matrix['preparation_ids']==ids and matrix['condition_order']==[r['id']for r in expected])
            generated=[];first=[];valid=True
            with gzip.open(folder/(prefix+'simulated-readouts.jsonl.gz'),'rt')as stream:
                for i,line in enumerate(stream):
                    row=json.loads(line)
                    if i>=n:raise ValueError('More simulated preparations than declared')
                    if i<8:first.append(row)
                    valid=valid and row['preparation_id']==ids[i]and row['provenance']=='simulated_repeat'and row['parent_source']['sha256']==spec['sha256']
                    valid=valid and row['model']['name']=='source_conditioned_lognormal_endpoint_v1'and row['model']['source_code_sha256']==study['source_sha256']['labenv/biology_repeats.py']
                    valid=valid and row['model']['batch_cv']==config['batch_cv']and row['model']['noise_floor_cv']==config['noise_floor_cv']and [r['id']for r in row['formulations']]==matrix['condition_order']
                    for r in row['formulations']:
                        valid=valid and len(r['readings'])==3 and all(v['quality']=='reported'and v['well']is None and v['replicate_id']==f'{ids[i]}:{r["id"]}:{k}'for k,v in enumerate(r['readings']))
                    generated.append([mean(v['fluorescence_au']for v in r['readings'])for r in row['formulations']])
            bind(prefix+'simulated-readouts.jsonl.gz')
            check(lysate+'-raw_generated_triplicates_bind_every_matrix_entry',valid and len(generated)==n and generated==matrix['means_au'])
            rereads=read(prefix+'rereads.json')
            check(lysate+'-reread_is_same_preparation',len(rereads)==8 and all(r['first']==first[i]and r['second']==dict(first[i],job_id='read-b')for i,r in enumerate(rereads)))
            sampling=assess_sampling(generated,expected,batch_cv=config['batch_cv'],z_limit=6.)
            check(lysate+'-analytic_conditional_sampling_moments',sampling['passed']and sampling==read(prefix+'sampling-assessment.json'))
            check(lysate+'-predictions_frozen_before_comparison',checkpoint['lysate']==record['lysate']==lysate
                  and checkpoint['matrix_sha256']==hashlib.sha256(bind(prefix+'matrix.json')).hexdigest()
                  and checkpoint['parameters_sha256']==hashlib.sha256(bind(prefix+'parameters.json')).hexdigest()
                  and checkpoint['finished_utc']==record['sampling_finished_utc']
                  and datetime.fromisoformat(study['design_frozen_utc'])<=datetime.fromisoformat(checkpoint['finished_utc'])<=datetime.fromisoformat(record['comparison_finished_utc']))
            targets=[];expected_binding=[]
            for own_spec,own_forms in [(spec,forms),*[(target,None)for target in cohort['comparisons']]]:
                if own_forms is None:
                    own_forms,rows=parse_endpoint(bind('sources/'+own_spec['panel']+'.csv',own_spec['sha256']),own_spec,roles)
                    targets.append(dict(plate=own_spec['panel'],rows=rows));clusters[own_spec['panel']]=config['acquisitions'][own_spec['source_plate']]['sha256']
                raw=acquisitions[own_spec['source_plate']];sha=config['acquisitions'][own_spec['source_plate']]['sha256'];lineage=[]
                for row in own_forms:
                    last=[float(raw[w][-1])for w in row['candidate_wells']];values=[r['fluorescence_au']for r in row['readings']if r['quality']=='reported']
                    from collections import Counter
                    check(lysate+'-'+own_spec['panel']+f'-line-{row["source_csv_line"]}-original_fifth_readout',not(Counter(values)-Counter(last))and(row['mapping_status']!='source_column_mapping'or last==values))
                    lineage.append(dict(source_csv_line=row['source_csv_line'],candidate_wells=row['candidate_wells'],endpoint_mapping=row['mapping_status'],raw_final_readings=last,reported_endpoint_readings=values,source_rejections=len(row['readings'])-len(values)))
                binding=dict(raw_acquisition_sha256=sha,endpoint_source_sha256=own_spec['sha256'],source_plate_id=own_spec['source_plate'],groups=lineage)
                if own_spec is spec:
                    data=read(prefix+'endpoint-lineage.json');check(lysate+'-conditioning_original_acquisition_lineage',all(data[k]==v for k,v in binding.items()))
                else:
                    expected_binding.append(dict(panel=own_spec['panel'],**binding))
                    for scan in range(1,6):
                        groups=[]
                        for row in own_forms:
                            observations=[]
                            for well in row['candidate_wells']:
                                text=raw[well][scan-1]
                                try:value=float(text)
                                except ValueError:value=float('nan')
                                good=math.isfinite(value)and value>=0
                                observations.append(dict(fluorescence_au=value if good else None,quality='raw_reported'if good else'instrument_unusable',source_text=text,well=well,reaction_id=sha+':'+well))
                            groups.append(dict(formulation=row['id'],lysate=lysate,composition=row['composition'],source_role=row['role'],source_endpoint_mapping=row['mapping_status'],observations=observations))
                        reader_expected.append(dict(sample_id=own_spec['panel'],job_id=own_spec['panel']+'-read-'+str(scan),raw_acquisition_sha256=sha,
                            scan_index=scan,readout_id=sha+':scan:'+str(scan),groups=groups,source_plate_id=own_spec['source_plate'],source_panel_id=own_spec['panel'],
                            endpoint_source_sha256=own_spec['sha256'],source_member=config['acquisitions'][own_spec['source_plate']]['member'],source_revision=config['source_revision']))
            actual_binding=read(prefix+'comparison-lineage.json')
            check(lysate+'-comparison_original_acquisition_lineage',len(actual_binding)==len(expected_binding)and all(all(actual[k]==v for k,v in expected_row.items())for actual,expected_row in zip(actual_binding,expected_binding)))
            prediction=predictive_panel(generated,expected,targets,coverage=config['nominal_predictive_coverage'])
            check(lysate+'-exact_comparison_predictions_and_exclusions',prediction==read(prefix+'predictive-panel.json'))
            check(lysate+'-producer_summary_matches_independent_assessment',record['preparations']==n and record['parameters_match_legacy_control_subset']is True
                  and record['sampling_verified']==sampling['passed']and record['scored_groups']==prediction['scored_groups']
                  and record['normalized_groups']==len(prediction['normalized_candidate_predictions'])
                  and record['raw_coverage']==prediction['pooled_group_coverage']and record['normalized_coverage']==prediction['normalized_candidate_coverage']
                  and record['panel_acquisition_clusters']=={s['panel']:config['acquisitions'][s['source_plate']]['sha256']for s in cohort['comparisons']})
            comparisons.extend(dict(r,lysate=lysate,source_acquisition=clusters[r['plate']])for r in prediction['predictions'])
            normalized.extend(dict(r,lysate=lysate,source_acquisition=clusters[r['plate']])for r in prediction['normalized_candidate_predictions'])
            cohorts.append(dict(lysate=lysate,scored_groups=prediction['scored_groups'],normalized_groups=len(prediction['normalized_candidate_predictions']),
                raw_coverage=prediction['pooled_group_coverage'],normalized_coverage=prediction['normalized_candidate_coverage'],simulated_invalid_control_preparations=prediction['simulated_invalid_control_preparations']))
        actual=read('recorded-reader-acquisitions.json')
        check('recorded_optical_reads_exact_original_bytes_and_shared_reactions',len(actual)==len(reader_expected)and all(
            row['schema_version']=='recorded-plate-acquisition-1'and row['provenance']=='recorded_data'and row['new_preparations_generated']==0
            and row['independent_lysate_batches']is None and all(row[k]==v for k,v in expected_row.items())for row,expected_row in zip(actual,reader_expected)))
        units=read('recorded-reader-units.json');wells=set();scans=set();observations={};jobs=set();recipes=defaultdict(lambda:dict(reactions=set(),technical=set(),sources=set()))
        for row in reader_expected:
            sha=row['raw_acquisition_sha256'];scans.add(row['readout_id']);jobs.add((row['sample_id'],row['job_id']))
            for group in row['groups']:
                recipe=(group['lysate'],key(group['composition']))
                for value in group['observations']:
                    reaction=(sha,value['well']);technical=(sha,row['scan_index'],value['well']);wells.add(reaction);observations[technical]=value['quality']
                    recipes[recipe]['reactions'].add(reaction);recipes[recipe]['technical'].add(technical);recipes[recipe]['sources'].add(sha)
        expected_units=dict(source_acquisition_records=len(set(clusters.values())),ordered_source_readouts=len(scans),reader_job_handles=len(jobs),distinct_reaction_wells=len(wells),
            technical_observations=len(observations),usable_technical_observations=sum(v=='raw_reported'for v in observations.values()),new_preparations_generated=0,independent_lysate_batches=None,
            by_recipe=[dict(lysate=k[0],composition=list(k[1]),distinct_reaction_wells=len(v['reactions']),technical_observations=len(v['technical']),source_acquisition_records=len(v['sources']))for k,v in sorted(recipes.items())])
        check('technical_rereads_and_panel_views_not_new_preparations',all(units[k]==v for k,v in expected_units.items()))
        summary=dict(lysates=len(cohorts),simulated_preparations=len(cohorts)*config['simulated_preparations'],comparison_panel_views=len(clusters),comparison_raw_acquisition_records=len(set(clusters.values())),
            scored_recipe_groups=len(comparisons),normalized_candidate_groups=len(normalized),raw_group_coverage=mean(r['inside_interval']for r in comparisons)if comparisons else None,
            normalized_group_coverage=mean(r['inside_interval']for r in normalized)if normalized else None,cohorts=cohorts,
            independence_limit='Panel views share raw acquisitions; source acquisitions are not identified independent lysate batches. Coverage is descriptive and conditional, not a calibrated confidence guarantee.')
        summary['by_source_acquisition']=[dict(raw_acquisition_sha256=sha,
            source_panel_views=[name for name,value in clusters.items()if value==sha],
            raw_groups=sum(r['source_acquisition']==sha for r in comparisons),
            raw_group_coverage=mean(r['inside_interval']for r in comparisons if r['source_acquisition']==sha),
            normalized_groups=sum(r['source_acquisition']==sha for r in normalized),
            normalized_group_coverage=mean(r['inside_interval']for r in normalized if r['source_acquisition']==sha)if any(r['source_acquisition']==sha for r in normalized)else None)for sha in sorted(set(clusters.values()))]
    except (OSError,ValueError,ArithmeticError,KeyError,TypeError,IndexError,StopIteration)as exc:error=repr(exc);check('complete_readable_matched_panel_study',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    return dict(status='characterization_verified_empirically_unqualified'if passed else'failed',scope=__doc__,execution_integrity_passed=passed,
        empirical_generalization_qualified=False,physical_execution_qualified=False,checks=checks,error=error,summary=summary,input_sha256=inputs,
        audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),limits=[
            'Same-lysate exact-recipe comparison on predeclared control groups, not the full candidate space.',
            'Conditional endpoint mean/variance retain source small-n uncertainty and authored nuisance assumptions.',
            'No new biological experiment, independent lysate-batch validation, kinetics or fluid simulation.',
            'Optical scans and panel views are correlated source observations, not independent preparations.'])
