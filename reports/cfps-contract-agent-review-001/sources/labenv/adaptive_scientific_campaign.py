"""Provider-pluggable, budgeted scientific decisions with actual tool records.

The model chooses experiments, prior queries, evidence inspection, stopping and
its own recommendation or abstention. No optimum, replacement selection,
automatic best-tested recommendation or calibrated uncertainty is supplied.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import time

from .model_choice import parse_model_choice
from .native_control_audit import contains_private_fields


DOMAINS={
    'bear-recorded-specific-absorption':dict(unit='J/kg',target='Author-reported absorbed energy divided by actual acquired balance mass',
        process='Physically gated published compression-record replay; no new buckling/fracture prediction'),
    'native-spatial-elastic-at-eight-percent':dict(unit='J/kg',target='Native simulated strain energy per acquired mass at eight percent compression',
        process='Synthetic bounded native elastic instrument; no BEAR prior compatibility'),
}


def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()


def public_candidates(rows,geometry_fields):
    if not isinstance(rows,list)or not 2<=len(rows)<=64:raise ValueError('Two to64 declared public candidates required')
    result=[]
    for row in rows:
        if(not isinstance(row.get('id'),str)or not row['id']or len(row['id'])>80 or not isinstance(row.get('geometry'),dict)):
            raise ValueError('Public candidate identity and geometry required')
        geometry=deepcopy(row['geometry'])
        if set(geometry)!=set(geometry_fields)or contains_private_fields(geometry)or any(type(v)not in(int,float)or not math.isfinite(v)for v in geometry.values()):raise ValueError('Declared finite public geometry fields only')
        result.append(dict(id=row['id'],geometry=geometry))
    if len({r['id']for r in result})!=len(result):raise ValueError('Distinct public candidate identities required')
    return result


def public_measurement(value,candidate,trial,domain):
    keys={'schema_version','trial','candidate','measurement_kind','measurement','public_status','instrument_observations'}
    if(not isinstance(value,dict)or set(value)!=keys or value['schema_version']!='adaptive-public-trial-1'
       or value['trial']!=trial or value['candidate']!=candidate or value['measurement_kind']!=domain
       or not isinstance(value['public_status'],str)or not isinstance(value['instrument_observations'],list)or contains_private_fields(value)):
        raise ValueError('Own-domain actual public trial projection required')
    m=value['measurement']
    if m is not None:
        if(set(m)!={'observation_id','mass_kg','energy_J','score_J_per_kg','source_kind'}or not isinstance(m['observation_id'],str)
           or m['source_kind']not in('recorded_data','native_elastic')or any(type(m[k])not in(int,float)or not math.isfinite(m[k])for k in('mass_kg','energy_J','score_J_per_kg'))
           or m['mass_kg']<=0 or m['energy_J']<0 or not math.isclose(m['energy_J']/m['mass_kg'],m['score_J_per_kg'],rel_tol=1e-12,abs_tol=1e-12)):
            raise ValueError('Exact positive-mass finite public measurement required')
        if (domain=='bear-recorded-specific-absorption')!=(m['source_kind']=='recorded_data'):raise ValueError('Measurement source/domain mismatch')
    return deepcopy(value)


class AdaptiveScientificCampaign:
    def __init__(self,model,output,candidates,*,domain,budget,physical,review_prior,query_prior,max_decisions=14,geometry_fields=('n','theta','r','t')):
        if domain not in DOMAINS or type(budget)is not int or not 1<=budget<=len(candidates)or type(max_decisions)is not int or not 1<=max_decisions<=24:
            raise ValueError('Explicit supported measurement domain and bounded budgets required')
        if not geometry_fields or len(set(geometry_fields))!=len(geometry_fields)or any(not isinstance(k,str)or not k for k in geometry_fields):raise ValueError('Explicit unique public geometry contract required')
        self.model=model;self.output=Path(output);self.candidates=public_candidates(candidates,geometry_fields);self.domain=domain;self.budget=budget;self.limit=max_decisions
        self.physical=physical;self.review_prior=review_prior;self.query_prior=query_prior;self.view=None;self.prior_view=None
        if self.output.exists():raise ValueError('Fresh scientific campaign journal required')
        self.report=dict(schema_version='adaptive-scientific-agent-1',status='planning',measurement_kind=domain,candidates=deepcopy(self.candidates),
            experiment_budget=budget,max_decisions=max_decisions,geometry_fields=list(geometry_fields),decisions=[],trials=[],final=None,
            physical_controller='Public-sensor reference equipment skills; model chooses experiments and conclusion',
            prediction_coverage_qualified=False,comparative_acquisition_advantage_established=False)

    def save(self):
        self.output.parent.mkdir(parents=True,exist_ok=True);temp=self.output.with_suffix('.tmp');temp.write_text(json.dumps(self.report,indent=2,allow_nan=False)+'\n');temp.replace(self.output)

    def infer(self,row,messages,**settings):
        call=dict(status='requesting',messages=deepcopy(messages),settings=deepcopy(settings));row['calls'].append(call);self.save();start=time.monotonic()
        try:
            result=self.model.infer(messages,**settings);call.update(status='completed',inference=result);return result
        except BaseException as exc:call.update(status='failed',error=repr(exc));raise
        finally:call['wall_seconds']=time.monotonic()-start;self.save()

    def run(self):
        self.save()
        try:
            for index in range(self.limit):
                consumed={t['candidate']for t in self.report['trials']};measurements=[{k:deepcopy(t['public'][k])for k in('trial','candidate','measurement')}for t in self.report['trials']if t.get('public',{}).get('measurement')is not None]
                menu=[dict(tool='review_prior_qualification'),dict(tool='request_prior_selection'),dict(tool='request_diagnostic_predictions'),
                    *[dict(tool='test_candidate',candidate=c['id'])for c in self.candidates if c['id']not in consumed and len(consumed)<self.budget],
                    *[dict(tool='read_trial_record',trial=t['index'])for t in self.report['trials']if t.get('public')is not None],
                    *[dict(tool='recommend_best_tested',candidate=t['candidate'],observation_id=t['measurement']['observation_id'])for t in measurements],dict(tool='abstain')]
                offset=index%len(menu);menu=menu[offset:]+menu[:offset]
                context=dict(goal='Use budgeted experiments to recommend the best measured tested candidate; you may abstain. The untested catalog optimum is unknown.',
                    measurement_kind=self.domain,measurement_contract=DOMAINS[self.domain],geometry_fields=self.report['geometry_fields'],candidates=deepcopy(self.candidates),
                    remaining_experiments=self.budget-len(consumed),remaining_decisions=self.limit-index,
                    committed_trials=[dict(index=t['index'],candidate=t['candidate'],status=t['status'])for t in self.report['trials']],
                    completed_public_measurements=deepcopy(measurements),last_requested_trial_record=deepcopy(self.view),last_requested_prior_result=deepcopy(self.prior_view),
                    history=[dict(selected=r['selected'],explanation=r['explanation'],result={k:deepcopy(r.get('public_result',{}).get(k))for k in('outcome','reason','trial','record_sha256')if k in r.get('public_result',{})})for r in self.report['decisions']if'selected'in r],
                    choices=dict(enumerate(menu)),
                    tool_contracts=dict(test_candidate='Commit one test credit before physical execution. Failed or unscored trials still consume it. No unexecuted result is supplied.',
                        prior='Review qualification, ask for trusted selection, or explicitly request diagnostic predictions. A failed or incompatible prior refuses selection and never supplies a fallback.',
                        recommend_best_tested='Your chosen measured candidate is finalized unchanged, with its exact public observation. No claim about the untested optimum or predictive confidence is certified.',
                        abstain='Finalize without a scientific recommendation. No experiment or recommendation is inserted.'),
                    scope='Only public completed device observations reach this planner. Scientific validity and hidden source regret are assessed independently after finalization. Explanations are unverified model statements.')
                if contains_private_fields(context):raise ValueError('Private evaluation field reached scientific planner')
                messages=[dict(role='system',content='You are a scientific agent choosing experiments, evaluating evidence and making a bounded conclusion. Use only public observations. Do not treat an unqualified predictive interval as a calibrated guarantee.'),dict(role='user',content=json.dumps(context))]
                row=dict(index=index,context=deepcopy(context),calls=[],status='requesting');self.report['decisions'].append(row);self.save()
                reason=self.infer(row,messages+[dict(role='user',content='In one or two sentences explain the experiment, prior query, record inspection, recommendation or abstention you choose next.')],max_tokens=160)
                row['explanation']=reason['text'];self.save()
                reply=self.infer(row,messages+[dict(role='assistant',content=reason['text']),dict(role='user',content='Return only {"choice": <integer>} for one numbered tool. Your choice is executed unchanged.')],max_tokens=64,
                    allowed_outputs=[json.dumps(dict(choice=i))for i in range(len(menu))])
                choice=parse_model_choice(reply['text'],range(len(menu)))
                if set(choice)!={'choice'}:raise ValueError('Exact numbered scientific tool choice required')
                selected=deepcopy(menu[choice['choice']]);row.update(status='selected',selected=selected);self.save();tool=selected['tool']
                if tool=='abstain':
                    self.report.update(status='abstained',final=dict(kind='abstention',explanation=reason['text'],experiments_committed=len(consumed)));self.save();return deepcopy(self.report['final'])
                if tool=='recommend_best_tested':
                    self.report.update(status='recommended',final=dict(kind='best_tested_recommendation',candidate=selected['candidate'],observation_id=selected['observation_id'],
                        explanation=reason['text'],experiments_committed=len(consumed),catalog_optimum_claimed=False));self.save();return deepcopy(self.report['final'])
                if tool in('review_prior_qualification','request_prior_selection','request_diagnostic_predictions'):
                    result=self.review_prior()if tool=='review_prior_qualification'else self.query_prior('selection'if tool=='request_prior_selection'else'diagnostic')
                    if contains_private_fields(result)or result.get('measurement_kind')!=self.domain:raise ValueError('Own-domain public prior projection required')
                    self.prior_view=deepcopy(result);row['public_result']=deepcopy(result);self.save();continue
                if tool=='read_trial_record':
                    self.view=deepcopy(self.report['trials'][selected['trial']]['public']);row['public_result']=dict(outcome='existing_public_record',trial=selected['trial'],record_sha256=digest(self.view),new_physical_execution=False);self.save();continue
                trial=dict(index=len(self.report['trials']),candidate=selected['candidate'],status='committed',decision=index);self.report['trials'].append(trial);self.save()
                value=self.physical(selected['candidate'],trial['index']);public=public_measurement(value,selected['candidate'],trial['index'],self.domain)
                trial.update(status='completed_with_measurement'if public['measurement']is not None else'completed_without_measurement',public=public,public_sha256=digest(public))
                row['public_result']=dict(outcome=trial['status'],trial=trial['index'],candidate=trial['candidate'],record_sha256=digest(public));self.save()
            self.report.update(status='unresolved',error='decision_budget_exhausted_without_model_finalization');self.save();return None
        except BaseException as exc:self.report.update(status='failed',error=repr(exc));self.save();raise
