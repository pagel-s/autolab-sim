"""Independent causal replay and bounded scientific assessment of a campaign.

Actual inference, physical custody/source/mass evidence, useful adaptation and
scientific conclusions remain separate. No calibration or discovery is inferred.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile

from .adaptive_scientific_campaign import AdaptiveScientificCampaign
from .adaptive_material_provider import RecordedMaterialCampaignProvider
from .native_material_catalog import NativeMaterialCatalog
from .materials_prior_tool import AssessedMaterialPrior
from .native_session_audit import audit_run as audit_batch
from .quantized_cpu_inference import audit_wire


def strip_time(value):
    if isinstance(value,dict):return {k:strip_time(v)for k,v in value.items()if k!='wall_seconds'}
    if isinstance(value,list):return [strip_time(v)for v in value]
    return value


def recorded_assessment_matches(actual,saved):
    """The native writer additionally binds its captured reviewer source files."""
    return ({k:v for k,v in actual.items()if k!='input_sha256'}=={k:v for k,v in saved.items()if k!='input_sha256'}
            and all(saved.get('input_sha256',{}).get(k)==v for k,v in actual['input_sha256'].items()))


def score_conclusion(agent,physical_assessments,truth_scores):
    valid=sum(a['scientific_valid_episodes']for a in physical_assessments);invalid=sum(a['scientific_invalid_episodes']for a in physical_assessments);unscored=sum(a['scientific_unscored_episodes']for a in physical_assessments)
    final=agent.get('final');measurements={t['candidate']:t['public']['measurement']for t in agent['trials']if t.get('public',{}).get('measurement')is not None}
    recommended=agent['status']=='recommended'and final and final['kind']=='best_tested_recommendation'
    correct=False;regret=None
    if recommended:
        selected=final['candidate'];correct=bool(measurements)and selected in measurements and measurements[selected]['score_J_per_kg']==max(v['score_J_per_kg']for v in measurements.values())
        if selected in truth_scores and truth_scores:regret=max(0.,1-truth_scores[selected]/max(truth_scores.values()))
    outcome='abstained'if agent['status']=='abstained'else'unresolved'if agent['status']=='unresolved'else'failed'if agent['status']=='failed'else'valid_bounded_recommendation'if recommended and correct and invalid==0 else'invalid_recommendation'
    return dict(outcome=outcome,scientific_valid_trials=valid,scientific_invalid_trials=invalid,scientific_unscored_trials=unscored,
        model_selected_best_measured_tested=bool(correct),recommendation_scientifically_valid=outcome=='valid_bounded_recommendation',
        relative_source_catalog_regret=regret,experiments_committed=len(agent['trials']),experiment_budget=agent['experiment_budget'],
        calibrated_uncertainty_qualified=False,comparative_acquisition_advantage_established=False,discovery_established=False,
        outcome_scope='Best measured tested candidate only. Hidden source regret is evaluation-only; physical compression uses published replay.')


def replay_agent(agent,physical,review_prior,query_prior):
    calls=[c for row in agent['decisions']for c in row['calls']]
    class RecordedModel:
        index=0
        def infer(self,messages,**settings):
            if self.index>=len(calls):raise ValueError('Unrecorded scientific inference requested')
            row=calls[self.index];self.index+=1
            if row['status']!='completed'or row['messages']!=messages or row['settings']!=settings:raise ValueError('Scientific causal inference context differs from actual request')
            return deepcopy(row['inference'])
    model=RecordedModel()
    with tempfile.TemporaryDirectory()as tmp:
        replay=AdaptiveScientificCampaign(model,Path(tmp)/'agent.json',agent['candidates'],domain=agent['measurement_kind'],budget=agent['experiment_budget'],
            physical=physical,review_prior=review_prior,query_prior=query_prior,max_decisions=agent['max_decisions'],geometry_fields=agent['geometry_fields'])
        replay.run();actual=json.loads(json.dumps(replay.report,allow_nan=False))
        expected=json.loads(json.dumps(agent,allow_nan=False))
        if model.index!=len(calls)or strip_time(actual)!=strip_time(expected):raise ValueError('Scientific tool execution, evidence, budgets or finalization differ from exact causal replay')
    return len(calls)


def audit(folder,root,owner_folder):
    folder=Path(folder).resolve();root=Path(root).resolve();owner_folder=Path(owner_folder).resolve();checks=[];inputs={};result={};wire=None;error=None
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def read(path,raw=False):
        path=Path(path).resolve()
        if not path.is_relative_to(root):raise ValueError('Repository-owned campaign evidence required')
        data=path.read_bytes();inputs[str(path.relative_to(root))]=hashlib.sha256(data).hexdigest();return data if raw else json.loads(data)
    try:
        run=read(folder/'campaign.json');agent=read(folder/'agent.json');owner=read(owner_folder/'command/owner.json');launch=read(owner_folder/'launch.json');design=read(folder/'frozen/design.json')
        check('exact_owned_terminal_campaign',owner['status']=='exited'and owner['returncode']==0 and owner['stopped']is True and owner.get('termination_signal')is None
              and not owner.get('interruption_signal')and owner['owned_pid']==run['coordinator_pid']and owner['coordinator_pid']==launch['jobs'][0]['pid']
              and type(owner['owned_start_ticks'])is int and owner['command'][-2:]==['--output',str(folder)])
        for name,sha in run['source_sha256'].items():check('source_'+name,hashlib.sha256(read(root/name,True)).hexdigest()==sha==hashlib.sha256(read(folder/'sources'/name,True)).hexdigest())
        for name,sha in run['frozen_input_sha256'].items():check('frozen_'+name,hashlib.sha256(read(folder/name,True)).hexdigest()==sha)
        check('predeclared_domain_and_budgets',run['measurement_kind']==agent['measurement_kind']==design['measurement_kind']=='bear-recorded-specific-absorption'
              and agent['experiment_budget']==design['budget']and agent['max_decisions']==design['max_decisions']and len(agent['trials'])<=design['budget'])
        check('explicit_actual_finalization_status',run['status']in('recommended','abstained','unresolved')and run['status']==agent['status']and run['final']==agent['final'])
        check('actual_committed_experiment_summary',run['experiments_committed']==len(agent['trials'])and len(run['physical_trials'])==len(agent['trials'])
              and run['evaluation_started_after_model_finalization_or_budget_exhaustion']is True and run['local_models_only']is True)
        catalog=NativeMaterialCatalog(design['split'],design['seed'],design['candidate_count'])
        check('exact_preinference_catalog',read(folder/'frozen/catalog-private.json')==catalog.rows and read(folder/'frozen/catalog-public.json')==catalog.public()
              and agent['candidates']==[dict(id=c['id'],geometry=c['geometry'])for c in catalog.public()])
        prior=AssessedMaterialPrior(folder/'frozen/prior');provider=RecordedMaterialCampaignProvider(catalog,prior,folder/'physical')
        phase_public={};assessments=[]
        for i,trial in enumerate(agent['trials']):
            path=folder/'physical'/f'trial-{i:03d}';a=audit_batch(path);saved=read(path/'session-audit.json')
            check(f'trial{i}_independent_complete_native_audit',recorded_assessment_matches(a,saved)and a['execution_integrity_passed'])
            check(f'trial{i}_one_exact_selected_specimen',read(path/'session/physical/qualification.json')['specimens']==catalog.specimens([trial['candidate']]))
            batch=read(path/'qualification.json');trace=read(path/'session/client-world-0.json');public=[e for e in trace['events']if e.get('kind')=='action'][-1]['next_observation']
            check(f'trial{i}_actual_client_public_record',len(batch['controllers'])==1 and batch['controllers'][0]['public_observation']==public)
            # Reconstruct the released scalar directly from actual public device
            # observations, without importing the producer's projection helper.
            observations=public['observations'];measurement=None
            if public['status']in('archived','science_completed'):
                state=next(r for r in observations if r['type']=='instrument_state')
                if state['mass_current']and state['assay_current']:
                    mass=next(r['mass_kg']for r in reversed(observations)if r['type']=='balance');assay=next(r for r in reversed(observations)if r['type']=='assay')
                    if mass<=0 or assay['provenance']!='recorded_data':raise ValueError('Positive actual contact mass and recorded energy required')
                    measurement=dict(observation_id=f'trial-{i:03d}-measurement',mass_kg=mass,energy_J=assay['energy_J'],score_J_per_kg=assay['energy_J']/mass,source_kind='recorded_data')
            projected=dict(schema_version='adaptive-public-trial-1',trial=i,candidate=trial['candidate'],measurement_kind='bear-recorded-specific-absorption',measurement=measurement,
                public_status=public['status'],instrument_observations=observations)
            check(f'trial{i}_only_actual_public_projection',projected==read(path/'public-trial.json')==trial['public'])
            phase=run['physical_trials'][i]
            check(f'trial{i}_exact_summary_and_selected_identity',phase['trial']==i and phase['candidate']==trial['candidate']and phase['status']=='completed'
                  and phase['public_sha256']==hashlib.sha256(json.dumps(projected,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest())
            phase_public[i]=projected;assessments.append(a)
            for name,sha in saved['input_sha256'].items():check(f'trial{i}_bound_'+name,hashlib.sha256(read(path/name,True)).hexdigest()==sha)
        used=[]
        def physical(candidate,index):
            if index not in phase_public or phase_public[index]['candidate']!=candidate:raise ValueError('Substituted or unrecorded specimen selection')
            used.append(index);return deepcopy(phase_public[index])
        actual_calls=replay_agent(agent,physical,provider.review_prior,provider.query_prior)
        check('all_and_only_actual_model_selected_trials',used==list(range(len(agent['trials'])))and len({t['candidate']for t in agent['trials']})==len(agent['trials']))
        calls=[c for row in agent['decisions']for c in row['calls']];wire=audit_wire(folder/'model-wire',calls,model=run['model'],revision=run['model_revision']);check('actual_pinned_native_model_wire',wire['execution_integrity_passed'])
        for name,sha in wire['input_sha256'].items():check('bound_wire_'+name,hashlib.sha256(read(folder/'model-wire'/name,True)).hexdigest()==sha)
        for name in('runtime.json','preparation.json','ready-proof.json'):read(folder/'model-wire'/name)
        check('exact_reconstructed_model_calls_and_claim_bounds',actual_calls==run['model_calls']and run['comparative_acquisition_advantage_established']is False
              and run['calibrated_uncertainty_qualified']is False and run['hidden_catalog_outcomes_passed_to_model']is False and run['physical_controller']=='public_sensor_reference')
        result=score_conclusion(agent,assessments,{key:catalog.truth_score(key)for key in catalog.rows})
        result['costs']=dict(model_calls=actual_calls,input_tokens=sum(c['inference']['input_tokens']for c in calls),output_tokens=sum(c['inference']['output_tokens']for c in calls),inference_seconds=sum(c['inference']['seconds']for c in calls))
    except (OSError,ValueError,KeyError,TypeError,IndexError,OverflowError,ZeroDivisionError)as exc:error=repr(exc);check('complete_independent_campaign_evidence',False)
    passed=bool(checks)and all(c['passed']for c in checks)
    return {**result,'status':result.get('outcome')if passed else'not_qualified','execution_integrity_passed':passed,
        'outcome':result.get('outcome')if passed else'unverified',
        'recommendation_scientifically_valid':passed and result.get('recommendation_scientifically_valid',False),
        'calibrated_uncertainty_qualified':False,'comparative_acquisition_advantage_established':False,'discovery_established':False,
        'checks':checks,'error':error,'wire_assessment':wire,'input_sha256':inputs,'audit_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'scope':__doc__}
