"""Independent moment/covariance assessment; empirical biology stays separate."""
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
from statistics import mean,stdev

from .biology_repeat_validation import read_panel,source_parameters,assess_sampling,predictive_panel,validate_config


def audit_run(folder):
    folder=Path(folder).resolve();checks=[];files={};numerical=None;comparison=None;error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def bind(name):
        p=(folder/name).resolve()
        if not p.is_relative_to(folder):raise ValueError('Biology validation evidence escaped owning directory')
        files[name]=hashlib.sha256(p.read_bytes()).hexdigest();return p
    def read(name):return json.loads(bind(name).read_text())
    try:
        root=read('study.json');config=read('config.json');conditioning=read('conditioning-result.json');parameters=read('parameters.json');matrix=read('matrix.json')
        validate_config(config)
        check('executed_cpu_study_without_empirical_upgrade',root['status']=='executed_unqualified' and root['empirically_validated']is False and root['physical_execution']is False)
        for name,digest in root['source_sha256'].items():check('source_'+name,hashlib.sha256(bind(name).read_bytes()).hexdigest()==digest)
        check('conditioning_record_has_pinned_source_identity',conditioning['provenance']=='recorded_data' and conditioning['sha256']==config['conditioning_source']['sha256'] and conditioning['revision']==config['source_revision'])
        source_rows=read_panel(bind('sources/conditioning.csv').read_bytes(),config['conditioning_source']['sha256'])
        independent=[]
        for row in source_rows:
            values=row['reported'];center=mean(values);wells=set(row['candidate_wells'])
            role='background' if wells=={'A6','A12','A18'} else 'reference' if wells=={'P3','P10','P17'} else 'formulation'
            independent.append(dict(id=f'{config["source_lysate"]}-row-{row["line"]}',role=role,composition=row['composition'],mean_au=center,
                within_cv=max(stdev(values)/center if center>0 else 0,config['noise_floor_cv']),reported_source_readings=values))
        check('conditioning_statistics_recomputed_from_original_csv',parameters==independent==source_parameters(conditioning,config['noise_floor_cv']))
        n=config['simulated_preparations'];ids=[f'validation-{config["seed"]}-{i}' for i in range(n)]
        check('complete_unique_simulated_preparation_set',matrix['preparation_ids']==ids and len(set(ids))==n and matrix['condition_order']==[p['id'] for p in parameters])
        raw_path=bind('simulated-readouts.jsonl.gz');raw_means=[];raw_first=[];readout_binding=True;count=0
        with gzip.open(raw_path,'rt') as stream:
            for i,line in enumerate(stream):
                if i>=n:raise ValueError('More readouts than declared preparations')
                row=json.loads(line);count+=1;forms=row['formulations']
                if i<8:raw_first.append(row)
                readout_binding=readout_binding and row['provenance']=='simulated_repeat' and row['preparation_id']==ids[i] and row['parent_source']['sha256']==conditioning['sha256']
                readout_binding=readout_binding and row['model']['name']=='source_conditioned_lognormal_endpoint_v1' and row['model']['source_code_sha256']==root['source_sha256']['biology_repeats.py']
                readout_binding=readout_binding and row['model']['batch_cv']==config['batch_cv'] and row['model']['noise_floor_cv']==config['noise_floor_cv'] and [r['id'] for r in forms]==matrix['condition_order']
                for r in forms:
                    readout_binding=readout_binding and len(r['readings'])==3 and all(v['replicate_id']==f'{ids[i]}:{r["id"]}:{k}' and v['well']is None and v['quality']=='reported' for k,v in enumerate(r['readings']))
                raw_means.append([mean(v['fluorescence_au'] for v in r['readings']) for r in forms])
        check('actual_generated_readouts_match_every_matrix_row',count==n and readout_binding and raw_means==matrix['means_au'])
        rereads=read('rereads.json')
        check('rereads_are_same_observation_not_new_preparations',len(rereads)==8 and all(r['preparation_id']==ids[i] and r['first']==raw_first[i]
            and r['second']==dict(raw_first[i],job_id='read-b') for i,r in enumerate(rereads)))
        numerical=assess_sampling(matrix['means_au'],parameters,batch_cv=config['batch_cv'],z_limit=config['monte_carlo_z_limit']);check('analytic_mean_variance_shared_preparation_covariance',numerical['passed'])
        panels=[dict(plate=r['plate'],rows=read_panel(bind('sources/'+r['plate']+'.csv').read_bytes(),r['sha256'])) for r in config['heldout_sources']]
        comparison=predictive_panel(matrix['means_au'],parameters,panels,coverage=config['nominal_predictive_coverage'])
        check('exact_exploratory_heldout_predictions_and_exclusions',comparison==read('predictive-panel.json'))
        check('sampling_precedes_empirical_comparison',datetime.fromisoformat(root['sampling_finished_utc'])<=datetime.fromisoformat(root['finished_utc']))
    except (OSError,KeyError,ValueError,TypeError,IndexError,StopIteration) as exc:error=repr(exc);check('complete_readable_biology_validation',False)
    passed=bool(checks) and all(c['passed'] for c in checks)
    return dict(status='sampling_verified_empirically_unqualified' if passed else 'failed',numerical_verification_passed=passed,empirical_validation_passed=False,
        raw_predictive_coverage=comparison.get('pooled_group_coverage') if comparison else None,normalized_candidate_coverage=comparison.get('normalized_candidate_coverage') if comparison else None,
        numerical_assessment=numerical,checks=checks,error=error,input_sha256=files,scope=__doc__,
        limits=['Conditional sampling verification is not biological validity.','ORI control-panel observations cannot qualify the AB domain used in earlier physical repeats.',
            'Indexed source plates are not new experiments or identified independent lysate batches.','Source outlier processing and ambiguous well mappings remain inherited.',
            'Conditioning mean/variance are estimated from few source readings; parameter uncertainty is not modeled.','No kinetics, liquid physics, temperature response or intervention model is validated.'])


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_run(folder);dest=folder/'independent-auditor';dest.mkdir(exist_ok=True)
    sources=[Path(__file__),Path(__file__).with_name('biology_repeat_validation.py')]
    for s in sources:
        p=dest/s.name;p.write_bytes(s.read_bytes());result['input_sha256'][str(p.relative_to(folder))]=hashlib.sha256(p.read_bytes()).hexdigest()
    result['audit_sources_sha256']={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources}
    (folder/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');return result
