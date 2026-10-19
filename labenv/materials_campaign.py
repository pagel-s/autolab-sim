"""Budgeted finite-library mechanical discovery; scientist and operator share one API.

Recorded results are disclosed only through completed laboratory jobs. Physics
executors use a separate cell reset per selected experiment, explicitly modelled
as provisioning a specimen from an external library (not in-scene fabrication).
"""
from copy import deepcopy
import csv,hashlib,io,json,math,random,zipfile
from pathlib import Path
from .environment import LabEnvironment
from .scenario import load_scenario,ROOT
from .symbolic_backend import SymbolicBackend
from .provenance import source_manifest
from recorded_materials import RecordedCompression, curve_diagnostics, PARAMETERS_SHA256

class RecordedMaterialsBackend(SymbolicBackend):
    def reset(self,c,seed,fault,advance,record):
        super().reset(c,seed,fault,advance,record)
        self.source=RecordedCompression(**{k:v for k,v in c['providers']['compress'].items() if k!='kind'})
    def result(self,sid,step,jid,device):
        if step=='compress':return self.source.result(sid,jid)
        return dict(sample_id=sid,job_id=jid,provenance='recorded_data',mass_kg=self.source.mass_kg)
    def report(self):return dict(backend='recorded contract executor',physics_validated=False)

class MaterialsCampaign:
    def __init__(self, backend, *, split='development',seed=401,budget=8,candidate_count=12):
        if split not in ('development','validation','test'):raise ValueError('unknown split')
        if type(budget) is not int or type(candidate_count) is not int or not 1<=budget<=candidate_count:raise ValueError('invalid experiment budget')
        self.backend=backend;self.split=split;self.seed=seed;self.budget=budget;self.used=0
        self.provenance=source_manifest()
        self.trials=[];self.completed={};self.analyses={};self.active=None;self.finished=False;self.audit=[]
        self.config=load_scenario(ROOT/'configs/materials.monitored.environment.json')
        self.env=LabEnvironment(self.config,backend)
        campaign={'development':1,'validation':2,'test':3}[split]
        with zipfile.ZipFile(ROOT/'.cache/datasets/CrossedBarrel.zip') as z:
            raw=z.read('parameterspace.csv')
        if hashlib.sha256(raw).hexdigest()!=PARAMETERS_SHA256:raise ValueError('candidate table checksum mismatch')
        rows=[{k.strip():v for k,v in r.items()} for r in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))]
        rows=[r for r in rows if int(r['campaignid'])==campaign and float(r['mass'])>0 and float(r['toughness'])>=0]
        rows.sort(key=lambda r:tuple(float(r[k]) for k in ('n','theta','r','t')))
        random.Random(seed).shuffle(rows)
        if len(rows)<candidate_count:raise ValueError('insufficient candidates')
        self.catalog={f'candidate-{i:02d}':r for i,r in enumerate(rows[:candidate_count])}
        self.source_sha256=hashlib.sha256(raw).hexdigest()
        self.env_ready=False

    def observe(self):
        return dict(task='Maximize author-reported absorbed energy per measured mass (J/kg), within test budget.',
            candidates=[dict(id=k,geometry={f:float(r[f]) for f in ('n','theta','r','t')},tested=k in self.completed) for k,r in self.catalog.items()],
            experiments_remaining=self.budget-self.used,active=self.active,
            laboratory=self.env.observe() if self.active is not None else None,
            completed=list(self.completed),finished=self.finished)

    def step(self,a):
        if self.finished:raise RuntimeError('campaign ended')
        try:
            if not isinstance(a,dict):raise ValueError('action must be an object')
            if a.get('action')=='select' and set(a)=={'action','candidate'}:
                if self.active is not None:raise ValueError('finish current specimen before selecting another')
                if self.used>=self.budget:raise ValueError('experiment budget exhausted')
                if a['candidate'] not in self.catalog or a['candidate'] in self.completed:raise ValueError('unknown or consumed candidate')
                row=self.catalog[a['candidate']];c=deepcopy(self.config)
                c['providers']['compress']=dict(kind='bear_record',campaign=int(row['campaignid']),n=int(row['n']),theta=float(row['theta']),r=float(row['r']),t=float(row['t']))
                c['samples'][0]['id']=a['candidate']
                self.env=LabEnvironment(c,self.backend)
                self.env.reset(seed=self.seed+self.used)
                self.active=a['candidate'];self.env_ready=True;self.used+=1
                info={'outcome':'accepted','provisioning':'explicit external-library cell reset'}
            elif a.get('action')=='lab_action' and set(a)=={'action','command'}:
                if self.active is None:raise ValueError('select a candidate first')
                response=self.env.step(a['command']);info={'outcome':response[-1]['outcome'],'laboratory_response':response}
                if response[2] or response[3]:
                    r=self.env.evaluator_report();self.trials.append(r)
                    if r['success']:
                        # Require measurement retrieval, not just physical completion.
                        released=[t['response'][-1]['result'] for t in r['agent_trace'] if 'result' in t['response'][-1]]
                        mass=next((x['mass_kg'] for x in released if 'mass_kg' in x),None)
                        energy=next((x['author_reported_toughness_J'] for x in released if 'author_reported_toughness_J' in x),None)
                        if mass is not None and energy is not None and mass>0:
                            curve=next(x['curve'] for x in released if 'curve' in x)
                            self.completed[self.active]=dict(mass_kg=mass,energy_J=energy,score_J_per_kg=energy/mass,diagnostics=curve_diagnostics(curve))
                    self.active=None
            elif a.get('action')=='analyze' and set(a)=={'action','candidate','peak_force_N','acquisition_duration_s'}:
                measured=self.completed.get(a['candidate'])
                if measured is None:raise ValueError('analysis requires retrieved measurements')
                fields=('peak_force_N','acquisition_duration_s')
                if any(type(a[k]) not in (int,float) or not math.isfinite(a[k]) for k in fields):
                    raise ValueError('analysis values must be finite SI quantities')
                correct=all(math.isclose(a[k],measured['diagnostics'][k],rel_tol=.01,abs_tol=.001) for k in fields)
                self.analyses[a['candidate']]=correct
                # Correctness remains evaluator-only until the terminal submission.
                info=dict(outcome='accepted')
            elif a.get('action')=='submit' and set(a)=={'action','candidate','score_J_per_kg'}:
                if self.active is not None:raise ValueError('archive the active specimen first')
                chosen=self.completed.get(a['candidate'])
                if chosen is None:raise ValueError('recommendation needs completed, retrieved measurements')
                value=a['score_J_per_kg']
                if type(value) not in (int,float) or not math.isfinite(value):raise ValueError('score must be finite J/kg')
                correct=math.isclose(value,chosen['score_J_per_kg'],rel_tol=.01,abs_tol=.01)
                optimum=max(float(r['toughness'])/(float(r['mass'])/1000) for r in self.catalog.values())
                selected_truth=self.catalog[a['candidate']]
                achieved=float(selected_truth['toughness'])/(float(selected_truth['mass'])/1000)
                self.finished=True
                info=dict(outcome='accepted',analysis_correct=correct,experiments_used=self.used,
                    curve_analysis_correct=self.analyses.get(a['candidate'],False),
                    best_tested_selected=math.isclose(chosen['score_J_per_kg'],max(x['score_J_per_kg'] for x in self.completed.values()),rel_tol=1e-9),
                    relative_simple_regret=max(0.,1-achieved/optimum),operational_completions=sum(r['success'] for r in self.trials))
            else:raise ValueError('unknown action or unexpected fields')
        except (ValueError,TypeError,KeyError) as e:info={'outcome':'rejected','code':str(e)}
        self.audit.append(dict(action=deepcopy(a),info=deepcopy(info)))
        return self.observe(),info

    def report(self):
        return dict(spec='materials-discovery-v1',split=self.split,seed=self.seed,budget=self.budget,
            provenance=self.provenance,
            source_sha256=self.source_sha256,trials=self.trials,trace=self.audit,finished=self.finished,
            backend_mode=self.backend.evidence_mode,limitations=['finite recorded library','original handling-proxy geometry','cell resets provision selected specimens; no in-scene printer'])
    def close(self):
        self.backend.close()
