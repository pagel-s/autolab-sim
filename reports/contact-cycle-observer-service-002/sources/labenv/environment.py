"""Agent-facing orchestration API. Backend evidence never appears in requests.

In-process Python is not a security sandbox. Serve this behind the local HTTP
boundary when evaluating an untrusted agent; keep evaluator reports separate.
"""
from copy import deepcopy
import json
import math
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from workflow_runtime import Workflow, Sample, Rejected

ACTION_FIELDS = {
    'inspect': {'sample'}, 'pick': {'sample'}, 'place': {'sample', 'destination'},
    'start_job': {'sample', 'step', 'device'}, 'await_job': {'job'},
    'read_result': {'job'}, 'wait': {'seconds'}, 'stop': set(),
}


class LabEnvironment:
    def __init__(self, config, backend):
        self._config = deepcopy(config)
        self._backend = backend
        self._ready = False

    def reset(self, *, seed=0, options=None):
        if type(seed) is not int or seed < 0:
            raise ValueError('seed must be a nonnegative integer')
        options = dict(options or {})
        if set(options) - {'fault'} or options.get('fault', 'nominal') not in (
                'nominal', 'misaligned_load', 'identity_uncertain'):
            raise ValueError('unsupported reset options')
        self._ready = False
        c = self._config
        samples = [Sample(s['id'], s['type'], s['initial_location']) for s in c['samples']]
        active = {x['id'] for x in c['layout']['instances']}
        devices = {k: v for k,v in c['devices'].items() if k in active}
        self._workflow = Workflow(None, samples, mode=self._backend.evidence_mode,
                                  definition=c['workflow'], devices=devices, destinations=c['destination_bindings'])
        self._handles = {f'sample-{i}': s.identity for i,s in enumerate(samples)}
        self._observed_ids = {h: None for h in self._handles}
        self._physical_at = {s.identity: s.location for s in samples}
        self._pending = set()
        self._read_results = set()
        self._occupied_stations = {s.location:s.identity for s in samples}
        self._archive_destinations = {s['id']:s.get('archive_destination', c['workflow']['steps'][-1]['destination']) for s in c['samples']}
        self._held = None
        self._steps = 0
        self._terminated = self._truncated = False
        self._trace = []
        self._error = None
        self._seed = seed
        self._fault = options.get('fault', 'nominal')
        self._backend.reset(c, seed, self._fault, self._workflow.advance, self._workflow.record)
        self._ready = True
        return self.observe(), {'api_version': '1.0'}

    def observe(self):
        if not self._ready:
            raise RuntimeError('reset required')
        w = self._workflow
        return deepcopy({
            'task': {'steps': self._config['workflow']['steps'], 'capability_bindings': self._config['capability_bindings']},
            'samples': [{'handle': h, 'observed_id': self._observed_ids[h],
                         'type': w.samples[sid].kind, 'identity_verified': w.samples[sid].verified,
                         'reported_location': 'unknown' if self._error else ('gripper' if self._held == sid else self._physical_at[sid]),
                         'placement_status': 'unknown' if self._error else ('unverified' if sid in self._pending else 'accepted'),
                         'archive_destination': self._archive_destinations[sid],
                         'completed_steps': sorted(w.samples[sid].completed)} for h,sid in self._handles.items()],
            'devices': {d: {'capabilities': v['capabilities'],
                            'status': 'unavailable' if self._unavailable(d,w.clock,w.clock) else 'busy' if any(j['device']==d and j['state']=='running' for j in w.jobs.values()) else 'idle',
                            'availability_windows': self._config.get('device_downtime',{}).get(d,[])}
                        for d,v in w.devices.items()},
            'destinations': sorted(set(w.devices) | set(self._config['destination_bindings'])),
            'jobs': {jid: {'device': j['device'], 'step': j['step'], 'state': j['state'], 'sample': next(h for h,sid in self._handles.items() if sid==j['sample']), 'result_read': jid in self._read_results}
                     for jid,j in w.jobs.items()},
            'occupancy': {station:next(h for h,sid in self._handles.items() if sid==s) for station,s in self._occupied_stations.items()},
            'robot': {'holding': None if self._error else next((h for h,sid in self._handles.items() if sid==self._held), None),
                      'status': 'unknown' if self._error else 'ready'},
            'elapsed_s': w.clock, 'actions_remaining': max(0,self._config['max_actions']-self._steps),
        })

    def _sample(self, handle):
        if handle not in self._handles:
            raise Rejected('unknown sample handle')
        return self._handles[handle]

    def _unavailable(self,device,start,end):
        return any((a<=start<b) if end==start else (start<b and end>a)
                   for a,b in self._config.get('device_downtime',{}).get(device,[]))

    def _station(self, destination):
        if destination in self._workflow.devices:
            return destination
        if destination in self._config['destination_bindings']:
            return self._config['destination_bindings'][destination]
        raise Rejected('unknown destination')

    def _result(self, jid):
        w = self._workflow
        j = w.jobs.get(jid)
        if not j or j['state'] != 'completed':
            raise Rejected('result is not available')
        raw = next(r for r in w.samples[j['sample']].results if r['job_id']==jid)
        if raw.get('schema_version')=='recorded-plate-acquisition-1':
            from .biology_optical import public_optical_result
            return public_optical_result(raw)
        # Only completed measurements are released. Reference parameters, source
        # row, hashes, true state, backend paths and fault labels stay evaluator-only.
        result = {k: deepcopy(raw[k]) for k in ('job_id', 'provenance', 'preparation_id', 'mass_kg', 'curve_columns', 'curve', 'author_reported_toughness_J', 'wells', 'formulations', 'lysate', 'units', 'programmed_temperature_C', 'programmed_duration_s', 'limitation', 'displacement_m', 'elastic_strain_energy_J', 'max_axial_strain', 'within_declared_small_strain_domain') if k in raw}
        if raw.get('provenance')=='simulated_repeat':
            result['model']={k:deepcopy(raw['model'][k]) for k in ('name','batch_cv','noise_floor_cv') if k in raw['model']}
        if 'formulations' in result:
            result['formulations']=[{k:v for k,v in row.items() if k!='source_csv_line'} for row in result['formulations']]
        if 'wells' in result:
            result['wells'] = [{k:v for k,v in well.items() if k not in ('source_csv_line', 'source_well_column', 'source_replicate_slot')} for well in result['wells']]
        return result

    def step(self, action):
        if not self._ready:
            raise RuntimeError('reset required')
        if self._terminated or self._truncated:
            raise RuntimeError('episode ended; reset required')
        self._steps += 1
        info = {'outcome': 'accepted'}
        reward = 0.
        w = self._workflow
        try:
            if not isinstance(action, dict) or not isinstance(action.get('action'), str):
                raise Rejected('action must be an object with an action name')
            name = action['action']
            if name not in ACTION_FIELDS or set(action) != ACTION_FIELDS[name] | {'action'}:
                raise Rejected('unknown action or unexpected fields')
            if name=='wait':
                seconds=action['seconds']
                if type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0 < seconds <= 3600:
                    raise Rejected('wait seconds must be finite and in (0, 3600]')
            elif any(not isinstance(action[k], str) for k in ACTION_FIELDS[name]):
                raise Rejected('action arguments must be strings')
            sid = self._sample(action['sample']) if 'sample' in action else None
            if name == 'inspect':
                observed = self._backend.inspect(sid)
                self._observed_ids[action['sample']] = observed
                w.identify(sid, observed)
            elif name == 'pick':
                s = w.samples[sid]
                if not s.verified: raise Rejected('identity not verified')
                if self._held is not None: raise Rejected('gripper already occupied')
                if any(j['sample']==sid and j['state']=='running' for j in w.jobs.values()):
                    raise Rejected('sample locked by running job')
                if 'archive' in s.completed: raise Rejected('sample already archived')
                self._backend.pick(sid, self._physical_at[sid])
                self._held = sid
                self._occupied_stations.pop(self._physical_at[sid], None)
                if w.occupancy.get(s.location)==sid: del w.occupancy[s.location]
                s.location = 'gripper'
                self._pending.discard(sid)
                w.record('picked', sample=sid)
            elif name == 'place':
                if self._held != sid: raise Rejected('sample is not held')
                destination = action['destination']
                station = self._station(destination)
                s = w.samples[sid]
                if station in self._occupied_stations and self._occupied_stations[station] != sid:
                    raise Rejected('destination occupied')
                if destination in w.occupancy and w.occupancy[destination] != sid:
                    raise Rejected('destination occupied')
                if destination in w.devices and s.kind not in w.devices[destination]['accepts']:
                    raise Rejected('incompatible labware')
                archive = destination == self._archive_destinations[sid]
                if archive and not set(self._config['workflow']['steps'][-1]['requires']) <= s.completed:
                    raise Rejected('archive prerequisites missing')
                source = self._physical_at[sid]
                if f'{source}->{station}' not in self._config['motion']['routes']:
                    raise Rejected('no configured route to destination')
                evidence = self._backend.place(sid, source, station, destination)
                self._held = None
                self._physical_at[sid] = station
                self._occupied_stations[station] = sid
                self._pending.add(sid)
                if archive:
                    w.transfer(sid, destination, evidence)
                    s.completed.add('archive')
                else: w.transfer(sid, destination, evidence)
                self._pending.discard(sid)
            elif name == 'start_job':
                step = next((s for s in self._config['workflow']['steps'] if s['id']==action['step']), None)
                if not step or 'capability' not in step: raise Rejected('unknown measurement step')
                device = action['device']
                if device not in self._config['capability_bindings'].get(step['capability'], []):
                    raise Rejected('device is not bound to this capability')
                if sid in self._pending or w.occupancy.get(device)!=sid:
                    raise Rejected('sample placement not accepted')
                if not set(step['requires']) <= w.samples[sid].completed:
                    raise Rejected('workflow dependency missing')
                if not w.samples[sid].verified: raise Rejected('identity not verified')
                if step['id'] in w.samples[sid].completed: raise Rejected('step already completed')
                if any(j['device']==device and j['state']=='running' for j in w.jobs.values()):
                    raise Rejected('device busy')
                ready = self._backend.readiness(sid, device, w.samples[sid].completed)
                duration = self._backend.duration(step['id'])
                if self._unavailable(device,w.clock,w.clock+duration):
                    raise Rejected('device unavailable during requested job')
                jid = w.start(sid, step['id'], device, ready, duration)
                info['job_id'] = jid
            elif name == 'await_job':
                jid = action['job']
                j = w.jobs.get(jid)
                if not j or j['state'] != 'running': raise Rejected('job is not running')
                self._backend.await_job(max(0,j['end']-w.clock))
                ready = self._backend.readiness(j['sample'], j['device'], w.samples[j['sample']].completed)
                if not all(ready.get(g,False) for g in w.devices[j['device']]['gates']):
                    raise Rejected('instrument readiness gate failed')
                w.finish(jid, self._backend.result(j['sample'], j['step'], jid, j['device']))
            elif name == 'read_result':
                info['result'] = self._result(action['job'])
                self._read_results.add(action['job'])
            elif name == 'wait':
                self._backend.await_job(seconds)
            elif name == 'stop':
                self._truncated = True
                info['code'] = 'agent_stopped'
            if all(w.success(sid) for sid in self._handles.values()):
                self._terminated = True
                reward = self._config['reward']['success']
                info['code'] = 'task_completed'
        except Rejected as exc:
            reward = self._config['reward']['rejection']
            info = {'outcome': 'rejected', 'code': str(exc)}
        except Exception as exc:
            self._terminated = True
            self._error = repr(exc)
            info = {'outcome': 'failed', 'code': 'backend_execution_failed'}
        if self._steps >= self._config['max_actions'] and not self._terminated:
            self._truncated = True
            info['budget_exhausted'] = True
        transition = (self.observe(), reward, self._terminated, self._truncated, info)
        # Agent requests and released responses are stored separately from truth.
        self._trace.append({'action': deepcopy(action), 'response': deepcopy(transition)})
        return transition

    def evaluator_report(self):
        """Trusted harness only; deliberately absent from the HTTP routes."""
        return deepcopy({'seed': self._seed, 'fault': self._fault, 'terminated': self._terminated,
                         'truncated': self._truncated, 'success': all(self._workflow.success(s) for s in self._handles.values()),
                         'error': self._error, 'events': self._workflow.events, 'agent_trace': self._trace,
                         'results': [r for s in self._workflow.samples.values() for r in s.results],
                         'backend': self._backend.report()})

    def close(self):
        self._backend.close()
        self._ready = False
