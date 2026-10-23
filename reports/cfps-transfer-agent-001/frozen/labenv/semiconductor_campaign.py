"""Budgeted recorded-position mapping with optional physical contact evidence.

The Isaac backend measures contact forces on a synthetic film fixture. Scientific
gains remain recorded outcomes; neither backend simulates electrical response.
"""
from copy import deepcopy
import math,random
from recorded_semiconductor import RecordedSemiconductor

class BackendFailure(RuntimeError):
    """A trusted backend failed; its details remain evaluator-only."""

class SemiconductorCampaign:
    def __init__(self,*,seed=701,budget=18,contact_fault=False,backend=None):
        if type(budget) is not int or budget<1:raise ValueError('positive integer budget required')
        self.source=RecordedSemiconductor();self.seed=seed;self.budget=budget;self.backend=backend
        if backend is not None and contact_fault:raise ValueError('physical faults belong to trusted backend')
        compositions=sorted({c for c,i in self.source.records});random.Random(seed).shuffle(compositions)
        self.films=compositions[:3];self.points={}
        for film in self.films:
            for p in self.source.positions(film):
                self.points[f'pose-{len(self.points):03d}']=dict(film=film,**p)
        self.measured={};self.selected=None;self.dark=False;self.light=False;self.illumination=False
        self.contact=False;self.needs_reapproach=False;self.fault_pending=contact_fault;self.used=0;self.actions=0;self.finished=False;self.trace=[];self.backend_errors=[]

    def observe(self):
        return deepcopy(dict(task='Predict released-dataset photocurrent gains over the recorded positions of three films.',
            evidence_mode='isaac_contact' if self.backend is not None else 'contract_test',positions=self.points,selected=self.selected,
            probe_contact='accepted' if self.contact else 'not_established',illumination=self.illumination,
            acquired=dict(dark=self.dark,illuminated=self.light),measurements=self.measured,
            remaining_measurements=self.budget-self.used,actions_remaining=200-self.actions,finished=self.finished,
            limitation='Recorded positions use unverified source calibration. Physical backend uses a synthetic film and rescaled XY proxy. No raw I/V simulation.'))

    def _backend_call(self, method, *args):
        try:
            return getattr(self.backend, method)(*args)
        except Exception as exc:
            self.backend_errors.append(dict(method=method,error=repr(exc)))
            raise BackendFailure("probe backend failed; campaign stopped") from exc

    def _verify_contact(self):
        if self.backend is not None and self.contact:
            self.contact=bool(self._backend_call("valid_contact"))
            if not self.contact:
                self.dark=self.light=False
                self.needs_reapproach=True

    def step(self,a):
        if self.finished:raise RuntimeError('campaign ended')
        self.actions+=1
        try:
            if not isinstance(a,dict):raise ValueError('action must be object')
            name=a.get('action')
            if name=='position' and set(a)=={'action','pose'}:
                if a['pose'] not in self.points:raise ValueError('unknown recorded pose')
                self.selected=a['pose'];self.contact=False;self.needs_reapproach=False;self.dark=self.light=False
                if self.backend is not None:self._backend_call("position",self.points[self.selected],self.points)
                info=dict(outcome='accepted')
            elif name=='contact' and set(a)=={'action'}:
                if self.selected is None:raise ValueError('position first')
                if self.needs_reapproach:raise ValueError('reposition before retrying contact')
                valid=self._backend_call("contact") if self.backend is not None else not self.fault_pending
                if not valid:
                    self.fault_pending=False;self.contact=False;self.needs_reapproach=True;self.dark=self.light=False
                    info=dict(outcome='rejected',code='contact not established; reapproach required')
                else:self.contact=True;self.dark=self.light=False;info=dict(outcome='accepted')
            elif name=='illumination' and set(a)=={'action','enabled'}:
                if type(a['enabled']) is not bool:raise ValueError('illumination must be boolean')
                self.illumination=a['enabled'];info=dict(outcome='accepted')
            elif name=='acquire' and set(a)=={'action'}:
                self._verify_contact()
                if not self.contact:raise ValueError('valid contact required')
                if self.selected in self.measured:raise ValueError('record already consumed; repeat is not independent')
                if self.used>=self.budget:raise ValueError('measurement budget exhausted')
                if self.illumination:
                    if not self.dark:raise ValueError('dark acquisition required first')
                    self.light=True
                else:self.dark=True;self.light=False
                info=dict(outcome='accepted',acquisition='illuminated' if self.illumination else 'dark',
                    limitation='Acquisition-state contract only; raw current values unavailable in source release')
            elif name=='read_result' and set(a)=={'action'}:
                self._verify_contact()
                if not self.contact or not self.dark or not self.light:raise ValueError('paired acquisition required')
                if self.selected not in self.measured:
                    if self.used>=self.budget:raise ValueError('measurement budget exhausted')
                    p=self.points[self.selected];self.measured[self.selected]=self.source.result(p['film'],p['index'])['photocurrent_gain'];self.used+=1
                info=dict(outcome='accepted',pose=self.selected,photocurrent_gain=self.measured[self.selected])
            elif name=='submit' and set(a)=={'action','predictions'}:
                pred=a['predictions']
                if not isinstance(pred,dict) or set(pred)!=set(self.points):raise ValueError('one prediction per recorded pose required')
                if any(type(v) not in (int,float) or not math.isfinite(v) for v in pred.values()):raise ValueError('predictions must be finite')
                if any(not any(self.points[k]['film']==f for k in self.measured) for f in self.films):raise ValueError('measure each film before submission')
                held=[k for k in self.points if k not in self.measured]
                truth={k:self.source.result(p['film'],p['index'])['photocurrent_gain'] for k,p in self.points.items()}
                rmse=math.sqrt(sum((pred[k]-truth[k])**2 for k in held)/len(held)) if held else None
                means=lambda values:{f:sum(values[k] for k,p in self.points.items() if p['film']==f)/sum(p['film']==f for p in self.points.values()) for f in self.films}
                actual=means(truth);estimated=means(pred)
                info=dict(outcome='accepted',held_out_rmse=rmse,held_out_count=len(held),measurements=self.used,
                    best_film_correct=max(estimated,key=estimated.get)==max(actual,key=actual.get))
                self.finished=True
            else:raise ValueError('unknown action or unexpected fields')
        except BackendFailure as e:
            self.finished=True;self.contact=False;self.dark=self.light=False
            info=dict(outcome="failed",code=str(e))
        except (ValueError,TypeError,KeyError) as e:info=dict(outcome='rejected',code=str(e))
        if self.actions>=200:self.finished=True;info['action_budget_exhausted']=True
        self.trace.append(dict(action=deepcopy(a),info=deepcopy(info)))
        return self.observe(),info
