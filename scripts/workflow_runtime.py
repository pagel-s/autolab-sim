"""Backend-neutral orchestration contract; does not simulate robot success."""
from dataclasses import dataclass, field
import json, math
from copy import deepcopy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
class Rejected(ValueError): pass
@dataclass
class Evidence:
    sample_id: str
    destination: str
    settled: bool
    robot_clear: bool
    position_error_m: float
    source: str
@dataclass
class Sample:
    identity: str
    kind: str
    location: str='input'
    verified: bool=False
    completed: set=field(default_factory=set)
    results: list=field(default_factory=list)
class Workflow:
    def __init__(self, name, samples, mode='contract_test', *, definition=None, devices=None, destinations=None):
        self.definition=deepcopy(definition) if definition is not None else json.loads((ROOT/'configs'/f'{name}.workflow.json').read_text())
        self.devices=deepcopy(devices) if devices is not None else json.loads((ROOT/'configs'/'devices.json').read_text())
        self.samples={s.identity:s for s in samples};self.jobs={};self.occupancy={};self.events=[];self.mode=mode
        self.destinations=set(destinations or [])|{s.location for s in samples}
        self.clock=0.;self.counter=0
    def record(self,event,**data):self.events.append(dict(time=self.clock,event=event,**data))
    def identify(self,sid,observed_id):
        if sid!=observed_id:
            self.samples[sid].verified=False
            self.record('identity_rejected',sample=sid)
            raise Rejected('identity uncertain: inspect again or quarantine')
        self.samples[sid].verified=True;self.samples[sid].completed.add('identify');self.record('identified',sample=sid)
    def transfer(self,sid,destination,evidence):
        s=self.samples[sid]
        destinations=self.destinations|set(self.devices)|{step['destination'] for step in self.definition['steps'] if 'destination' in step}|{'input'}
        if destination not in destinations:raise Rejected('unknown destination')
        if not s.verified:raise Rejected('identity not verified')
        if any(j['sample']==sid and j['state']=='running' for j in self.jobs.values()):raise Rejected('sample locked by running job')
        if destination in self.occupancy and self.occupancy[destination]!=sid:raise Rejected('destination occupied')
        if destination in self.devices and s.kind not in self.devices[destination]['accepts']:raise Rejected('incompatible labware')
        if evidence.sample_id!=sid or evidence.destination!=destination:raise Rejected('evidence does not match transfer')
        if not evidence.settled or not evidence.robot_clear or not math.isfinite(evidence.position_error_m) or not 0<=evidence.position_error_m<=.002:raise Rejected('physical placement unverified')
        if self.mode!='contract_test' and evidence.source!='isaac_contact':raise Rejected('production transfer requires physics evidence')
        if self.occupancy.get(s.location)==sid:del self.occupancy[s.location]
        s.location=destination;self.occupancy[destination]=sid;self.record('transfer',sample=sid,destination=destination,evidence_source=evidence.source)
    def start(self,sid,step_id,device,ready,duration_s):
        s=self.samples[sid];step=next(x for x in self.definition['steps'] if x['id']==step_id)
        if not s.verified:raise Rejected('identity not verified')
        if step_id in s.completed:raise Rejected('step already completed')
        if not set(step['requires'])<=s.completed:raise Rejected('workflow dependency missing')
        if self.occupancy.get(device)!=sid:raise Rejected('sample is not loaded')
        if step.get('capability') not in self.devices[device]['capabilities']:raise Rejected('device capability mismatch')
        if any(j['device']==device and j['state']=='running' for j in self.jobs.values()):raise Rejected('device busy')
        if not all(ready.get(g,False) for g in self.devices[device]['gates']):raise Rejected('instrument readiness gate failed')
        if not math.isfinite(duration_s) or duration_s<0:raise Rejected('invalid duration')
        self.counter+=1;jid=f'job-{self.counter}';self.jobs[jid]=dict(sample=sid,step=step_id,device=device,state='running',end=self.clock+duration_s)
        self.record('job_started',job=jid,sample=sid);return jid
    def advance(self,seconds):
        if not math.isfinite(seconds) or seconds<0:raise Rejected('clock cannot go backwards')
        self.clock+=seconds
    def finish(self,jid,result):
        j=self.jobs[jid]
        if j['state']!='running' or self.clock<j['end']:raise Rejected('job incomplete or already consumed')
        if result.get('sample_id')!=j['sample'] or result.get('job_id')!=jid:raise Rejected('result association mismatch')
        if result.get('provenance') not in ('synthetic_debug','recorded_data','validated_surrogate','simulated_sensor','simulated_repeat'):raise Rejected('missing outcome provenance')
        if result['provenance']=='simulated_repeat' and (not isinstance(result.get('preparation_id'),str) or not result['preparation_id'] or not isinstance(result.get('model'),dict) or not result['model'].get('name') or not result.get('limitation')):raise Rejected('simulated repeat requires preparation identity, model and limitations')
        if self.mode!='contract_test' and result['provenance']=='synthetic_debug':raise Rejected('debug outcome forbidden in physical episode')
        try: snapshot=json.loads(json.dumps(result,allow_nan=False))
        except (ValueError,TypeError) as exc:raise Rejected('result must be finite JSON data') from exc
        s=self.samples[j['sample']];s.results.append(snapshot);s.completed.add(j['step']);j['state']='completed';self.record('job_completed',job=jid,sample=s.identity)
    def archive(self,sid,destination,evidence):
        step=self.definition['steps'][-1];s=self.samples[sid]
        if destination!=step['destination'] or not set(step['requires'])<=s.completed:raise Rejected('archive prerequisites missing')
        self.transfer(sid,destination,evidence);s.completed.add('archive')
    def success(self,sid):return {x['id'] for x in self.definition['steps']}<=self.samples[sid].completed
