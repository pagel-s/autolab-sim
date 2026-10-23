"""Configurable facility orchestration, independent of science and robot control.

The default backend is an operational contract model, NOT mobile-robot physics.
No configurations silently opt into physical validation.
"""
from copy import deepcopy
import heapq
import json
import math
from pathlib import Path


class Rejected(ValueError):
    pass


def number(value, positive=False):
    return type(value) in (int, float) and math.isfinite(value) and (
        value > 0 if positive else value >= 0)


def vector(value, length):
    return isinstance(value, list) and len(value) == length and all(
        type(v) in (int, float) and math.isfinite(v) for v in value)


def clear_segment(a, b, obstacles, radius):
    """Exact segment intersection against conservatively inflated XY rectangles."""
    for obstacle in obstacles:
        lo = [obstacle['center'][i]-obstacle['size'][i]/2-radius for i in range(2)]
        hi = [obstacle['center'][i]+obstacle['size'][i]/2+radius for i in range(2)]
        enter, leave = 0., 1.
        for i in range(2):
            delta = b[i]-a[i]
            if abs(delta) < 1e-12:
                if a[i] < lo[i] or a[i] > hi[i]:
                    enter, leave = 1., 0.
                    break
            else:
                t0, t1 = sorted(((lo[i]-a[i])/delta, (hi[i]-a[i])/delta))
                enter, leave = max(enter, t0), min(leave, t1)
        if enter <= leave:
            return False
    return True


def load_facility(path):
    p = Path(path)
    c = json.loads(p.read_text())
    for field in ('layout', 'workflow', 'catalog', 'robot'):
        if isinstance(c[field], str):
            c[field] = json.loads((p.parent/c[field]).read_text())
    validate_facility(c)
    return c


def validate_facility(c):
    json.dumps(c, allow_nan=False)
    if c.get('schema_version') != 'facility-1':
        raise ValueError('unsupported facility schema')
    if type(c['max_actions']) is not int or c['max_actions'] < 1:
        raise ValueError('positive integer action budget required')
    robot, layout, catalog = c['robot'], c['layout'], c['catalog']
    if robot['kind'] != 'mobile_manipulator':
        raise ValueError('facility v1 supports mobile_manipulator contracts only')
    if not number(robot['footprint_radius_m'], True) or not number(robot['speed_m_s'], True) or not number(robot['station_envelope_m'], True):
        raise ValueError('invalid mobile footprint/speed')
    for k in ('dock_position_tolerance_m', 'dock_yaw_tolerance_deg'):
        if not number(robot[k], True):
            raise ValueError('invalid docking tolerance')
    if robot.get('transport_storage', 'transport_tray') not in ('transport_tray', 'secured_grasp'):
        raise ValueError('unsupported transport storage')
    if type(robot.get('transport_requires_stow', False)) is not bool:
        raise ValueError('transport_requires_stow must be boolean')
    if not vector(layout['room_size_m'], 2) or min(layout['room_size_m']) <= 0:
        raise ValueError('invalid room')
    nodes = layout['nodes']
    if robot['start_node'] not in nodes:
        raise ValueError('robot start absent')
    for xy in nodes.values():
        if not vector(xy, 2) or any(abs(xy[i])+robot['footprint_radius_m'] >= layout['room_size_m'][i]/2 for i in range(2)):
            raise ValueError('navigation node outside room')
    for obstacle in layout['obstacles']:
        if not vector(obstacle['center'], 2) or not vector(obstacle['size'], 2) or min(obstacle['size']) <= 0:
            raise ValueError('invalid obstacle')
    adjacency = {n: set() for n in nodes}
    for edge in layout['edges']:
        if len(edge) != 2 or any(n not in nodes for n in edge) or edge[0] == edge[1]:
            raise ValueError('invalid navigation edge')
        a, b = edge
        if not clear_segment(nodes[a], nodes[b], layout['obstacles'], robot['footprint_radius_m']):
            raise ValueError('navigation edge intersects inflated obstacle')
        adjacency[a].add(b)
        adjacency[b].add(a)
    reached, todo = set(), [robot['start_node']]
    while todo:
        n = todo.pop()
        if n not in reached:
            reached.add(n)
            todo.extend(adjacency[n]-reached)
    if reached != set(nodes):
        raise ValueError('disconnected navigation graph')
    stations = layout['stations']
    for sid, station in stations.items():
        if station['device'] not in catalog or station['dock_node'] not in nodes:
            raise ValueError('unknown station device/dock')
        if type(catalog[station['device']].get('guarded', False)) is not bool:
            raise ValueError('guarded flag must be boolean')
        if not vector(station['position_m'], 3) or not number(station.get('dock_error_m', 0)):
            raise ValueError('invalid station placement')
        if type(station['yaw_deg']) not in (int, float) or not math.isfinite(station['yaw_deg']):
            raise ValueError('invalid station yaw')
        if not isinstance(station['slots'], list) or not station['slots'] or len(set(station['slots'])) != len(station['slots']):
            raise ValueError('station slots must be distinct')
        retained = station.get('retained_carrier_slots', [])
        if not isinstance(retained, list) or len(set(retained)) != len(retained) or set(retained) & set(station['slots']):
            raise ValueError('retained carrier slots must be distinct from loading slots')
        if not set(catalog[station['device']]['accepts']) & set(robot['accepts']):
            raise ValueError('robot cannot handle station labware')
        # Explicit coarse envelope gate; not an IK/reachability certificate.
        if math.dist(station['position_m'][:2], nodes[station['dock_node']]) > robot['station_envelope_m']:
            raise ValueError('station outside configured docking envelope')
        for a, b in station.get('downtime_s', []):
            if not number(a) or not number(b) or a >= b:
                raise ValueError('invalid downtime')
    steps = c['workflow']['steps']
    ids = [s['id'] for s in steps]
    if len(set(ids)) != len(ids) or not steps:
        raise ValueError('duplicate/empty workflow')
    resources = c.get('resources', {})
    if not isinstance(resources, dict) or any(not isinstance(k, str) or not number(v) for k, v in resources.items()):
        raise ValueError('invalid resource inventory')
    seen = set()
    for step in steps:
        costs = step.get('consumes', {})
        if not isinstance(costs, dict) or any(k not in resources or not number(v, True) for k, v in costs.items()):
            raise ValueError('invalid resource consumption')
        for field in ('required_state', 'state_updates'):
            states = step.get(field, {})
            if not isinstance(states, dict) or any(not isinstance(k, str) or type(v) is not bool for k, v in states.items()):
                raise ValueError('invalid sample state contract')
        if step['kind'] not in ('identify', 'process', 'archive') or not set(step['requires']) <= seen:
            raise ValueError('unsupported step or cyclic/unsorted workflow')
        seen.add(step['id'])
        if step['kind'] == 'process':
            if not number(step['duration_s'], True):
                raise ValueError('invalid process duration')
            if not any(step['capability'] in catalog[s['device']]['capabilities'] for s in stations.values()):
                raise ValueError('missing device capability')
            if step['provider'] not in ('process_event', 'bear_mass', 'bear_compression', 'cell_free_controls', 'physical_contact_mass', 'physical_elastic_assay'):
                raise ValueError('unsupported scientific provider')
            if 'inspection_tolerance_mm' in step and not number(step['inspection_tolerance_mm'], True):
                raise ValueError('invalid inspection tolerance')
            lock = step.get('handling_locked_until')
            if lock and (lock not in ids or ids.index(lock) <= ids.index(step['id'])):
                raise ValueError('handling lock needs a later workflow step')
            if 'output_carrier' in step:
                if step.get('input_carrier') not in robot['accepts'] or step['output_carrier'] not in robot['accepts']:
                    raise ValueError('unsupported carrier transformation')
                if step.get('retain_input_carrier') is not True:
                    raise ValueError('carrier change must preserve input carrier custody')
                if not any(step['capability'] in catalog[t['device']]['capabilities']
                           and {step['input_carrier'], step['output_carrier']} <= set(catalog[t['device']]['accepts'])
                           and t.get('retained_carrier_slots') for t in stations.values()):
                    raise ValueError('carrier transformation needs return storage')
        if step['kind'] == 'identify' and 'station_capability' in step:
            if not any(step['station_capability'] in catalog[t['device']]['capabilities'] for t in stations.values()):
                raise ValueError('missing identification station capability')
        if step['kind'] == 'archive' and step['destination_role'] not in {s['role'] for s in stations.values()}:
            raise ValueError('missing archive role')
    samples = c['samples']
    if not samples or len({s['id'] for s in samples}) != len(samples):
        raise ValueError('duplicate/empty samples')
    for sample in samples:
        fixture = sample.get('inspection_fixture', {})
        if not isinstance(fixture, dict) or not number(fixture.get('residual_mm', 0)) or type(fixture.get('recoverable', True)) is not bool:
            raise ValueError('invalid inspection fixture')
    occupied = set()
    for s in samples:
        station = stations.get(s['station'])
        key = (s['station'], s['slot'])
        if not station or s['slot'] not in station['slots'] or key in occupied:
            raise ValueError('invalid/occupied sample slot')
        occupied.add(key)
        if s['carrier'] not in robot['accepts'] or s['carrier'] not in catalog[station['device']]['accepts']:
            raise ValueError('incompatible carrier')
        carrier = s['carrier']
        for step in steps:
            if step['kind'] == 'identify' and 'station_capability' in step:
                if not any(step['station_capability'] in catalog[t['device']]['capabilities']
                           and carrier in catalog[t['device']]['accepts'] for t in stations.values()):
                    raise ValueError('carrier incompatible with identification station')
            if step['kind'] == 'process':
                if not any(step['capability'] in catalog[t['device']]['capabilities'] and carrier in catalog[t['device']]['accepts'] for t in stations.values()):
                    raise ValueError('sample lacks compatible process station')
                if 'output_carrier' in step:
                    if step['input_carrier'] != carrier:
                        raise ValueError('carrier transformation input mismatch')
                    carrier = step['output_carrier']
                if step['provider'].startswith('bear_') and s.get('source', {}).get('kind') != 'bear':
                    raise ValueError('missing BEAR source binding')
                if step['provider'] == 'cell_free_controls' and s.get('source', {}).get('kind') != 'cell_free':
                    raise ValueError('missing cell-free source binding')
            if step['kind'] == 'archive' and not any(t['role'] == step['destination_role'] and carrier in catalog[t['device']]['accepts'] for t in stations.values()):
                raise ValueError('sample lacks compatible archive')


class ContractMobileBackend:
    evidence_mode = 'operational_contract'

    def reset(self, config):
        self.config = config
        self.failed_docks = set()
        self.release_retries = set()

    def navigate(self, path):
        return {'accepted': True, 'path': path, 'evidence_mode': self.evidence_mode}

    def dock(self, station, refine):
        # Optional one-shot offset is a declared test fixture, not a sensor reading.
        error = self.config['layout']['stations'][station].get('dock_error_m', 0)
        if refine:
            self.failed_docks.add(station)
        if station in self.failed_docks:
            error = 0
        return {'accepted': error <= self.config['robot']['dock_position_tolerance_m'],
                'position_error_m': error, 'yaw_error_deg': 0,
                'evidence_mode': self.evidence_mode}

    def transfer(self, sample, station, operation):
        return {'accepted': True, 'evidence_mode': self.evidence_mode}

    def access(self, station, mode):
        return {'accepted': True, 'evidence_mode': self.evidence_mode}

    def inspect_geometry(self, sample):
        spec = next(s for s in self.config['samples'] if s['id'] == sample)
        fixture = spec.get('inspection_fixture', {})
        residual = fixture.get('residual_mm', 0.)
        if sample in self.release_retries and fixture.get('recoverable', True):
            residual = 0.
        return dict(residual_mm=residual, evidence_mode=self.evidence_mode,
                    measurement_kind='declared_geometry_fixture_not_camera')

    def retry_release(self, sample):
        self.release_retries.add(sample)
        return {'accepted': True, 'evidence_mode': self.evidence_mode}


class PublishedProviders:
    """Loads only on result retrieval, behind the agent-facing boundary."""
    def result(self, provider, sample, job):
        if provider == 'process_event':
            return dict(provenance='declared_process_model', sample_id=sample['id'],
                        job_id=job, scientific_prediction=False)
        if provider in ('bear_mass', 'bear_compression'):
            from scripts.recorded_materials import RecordedCompression
            source = RecordedCompression(**{k: v for k, v in sample['source'].items() if k != 'kind'})
            if provider == 'bear_mass':
                return dict(sample_id=sample['id'], job_id=job, mass_kg=source.mass_kg,
                            provenance='recorded_mass_not_simulated_balance', **source.hashes)
            return source.result(sample['id'], job)
        if provider == 'cell_free_controls':
            # Existing source module has sibling imports.
            import sys
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
            from recorded_biology_controls import ControlledPlate
            return ControlledPlate(sample['source']['lysate']).result(sample['id'], job)
        raise ValueError('unsupported scientific provider')


class Facility:
    ACTIONS = {
        'navigate': {'station'}, 'dock': {'station', 'refine'},
        'inspect': {'sample'}, 'pick': {'sample'},
        'place': {'station', 'slot'}, 'start': {'sample', 'step', 'station'},
        'wait': {'seconds'}, 'read': {'job'},
        'read_page': {'handle', 'field', 'offset', 'limit'},
        'archive': {'sample', 'step'},
        'retry_release': {'sample'},
        'diagnose_measurement': {'sample'}, 'repair_measurement': {'sample'},
        'stow': set(), 'unstow': set(), 'access': {'station', 'mode'},
    }

    def __init__(self, config, backend=None, providers=None):
        validate_facility(config)
        if any(s.get('provider') in ('physical_contact_mass', 'physical_elastic_assay') for s in config['workflow']['steps']) and not getattr(providers, 'capture_on_complete', False):
            raise ValueError('Physical providers require completion-time acquisition')
        self.c = deepcopy(config)
        self.backend = backend or ContractMobileBackend()
        self.providers = providers or PublishedProviders()
        self.reset()

    def reset(self):
        from labenv.measurement_tools import PublicMeasurementStore
        self.store = PublicMeasurementStore()
        self.time = 0.
        self.node = self.c['robot']['start_node']
        self.docked = self.held = self.stowed = None
        self.actions = 0
        self.terminal_error = None
        self.backend.reset(self.c)
        self.samples = {s['id']: dict(station=s['station'], slot=s['slot'],
                        carrier=s['carrier'], carrier_id=s['id']+'-carrier',
                        completed=[], identified=False, handling_lock=None, state={}, inspection=None, release_retries=0) for s in self.c['samples']}
        self.jobs, self.trace = {}, []
        self.retained_carriers = {}
        self.resources = deepcopy(self.c.get('resources', {}))
        self.access = {sid: 'closed' for sid, station in self.c['layout']['stations'].items()
                       if self.c['catalog'][station['device']].get('guarded', False)}
        self.steps = {s['id']: s for s in self.c['workflow']['steps']}
        return self.observe()

    def observe(self):
        stations = {}
        for sid, s in self.c['layout']['stations'].items():
            stations[sid] = dict(role=s['role'], capabilities=self.c['catalog'][s['device']]['capabilities'],
                accepts=self.c['catalog'][s['device']]['accepts'], slots=s['slots'],
                occupancy={v['slot']: k for k, v in self.samples.items() if v['station'] == sid},
                busy=any(j['station'] == sid and j['state'] == 'running' for j in self.jobs.values()),
                access=self.access.get(sid, 'open'), guarded=sid in self.access,
                retained_carrier_slots=s.get('retained_carrier_slots', []),
                unavailable=self._down(sid, self.time, self.time), downtime_s=s.get('downtime_s', []))
        # Source bindings and backend internals are intentionally absent.
        return deepcopy(dict(evidence_mode=self.backend.evidence_mode, workflow=self.c['workflow'],
            elapsed_s=self.time, robot=dict(node=self.node, docked=self.docked, holding=self.held, secured_load=self.stowed),
            retained_carriers=self.retained_carriers, resources=self.resources,
            stations=stations, samples=self.samples,
            jobs={k: {a: b for a, b in v.items() if a != 'result'} for k, v in self.jobs.items()},
            actions_remaining=max(0, self.c['max_actions']-self.actions),
            success=self.success, terminated=self.terminal_error is not None,
            truncated=self.actions >= self.c['max_actions'] and not self.success))

    @property
    def success(self):
        return all(set(s['completed']) == set(self.steps) for s in self.samples.values())

    def _down(self, sid, start, end):
        return any((a <= start < b) if start == end else (start < b and end > a)
                   for a, b in self.c['layout']['stations'][sid].get('downtime_s', []))

    def _require(self, condition, message):
        if not condition:
            raise Rejected(message)

    def _advance(self, seconds):
        self.time += seconds
        for job in self.jobs.values():
            if job['state'] == 'running' and job['end_s'] <= self.time:
                # Live providers acquire while the sample is still locked in its job.
                # A failed acquisition must never mark the process complete.
                if getattr(self.providers, 'capture_on_complete', False):
                    spec = next(s for s in self.c['samples'] if s['id'] == job['sample'])
                    job_id = next(k for k, v in self.jobs.items() if v is job)
                    job['result'] = self.store.capture(self.providers.result(self.steps[job['step']]['provider'], spec, job_id))
                job['state'] = 'complete'
                sample, step = self.samples[job['sample']], self.steps[job['step']]
                sample['completed'].append(job['step'])
                sample['state'].update(step.get('state_updates', {}))
                if 'inspection_tolerance_mm' in step:
                    measurement = self.backend.inspect_geometry(job['sample'])
                    if not number(measurement.get('residual_mm')):
                        raise ValueError('invalid inspection measurement')
                    sample['inspection'] = deepcopy(measurement)
                    sample['state']['inspection_valid'] = measurement['residual_mm'] <= step['inspection_tolerance_mm']
                    job['inspection'] = deepcopy(measurement)

                if sample['handling_lock'] == step['id']:
                    sample['handling_lock'] = None
                if step.get('handling_locked_until'):
                    sample['handling_lock'] = step['handling_locked_until']
                if 'output_carrier' in step:
                    retained = self.retained_carriers[sample['carrier_id']]
                    retained['state'] = 'retained_empty'
                    sample['carrier'] = step['output_carrier']
                    sample['carrier_id'] = job['sample']+'-'+step['id']+'-carrier'

    def _path(self, destination):
        nodes = self.c['layout']['nodes']
        graph = {n: [] for n in nodes}
        for a, b in self.c['layout']['edges']:
            graph[a].append(b)
            graph[b].append(a)
        queue, visited = [(0., self.node, [self.node])], set()
        while queue:
            distance, node, path = heapq.heappop(queue)
            if node == destination:
                return distance, path
            if node not in visited:
                visited.add(node)
                for other in graph[node]:
                    heapq.heappush(queue, (distance+math.dist(nodes[node], nodes[other]), other, path+[other]))
        raise Rejected('no route')

    def step(self, action):
        if self.terminal_error or (self.success and (not isinstance(action, dict) or action.get('action') not in ('read', 'read_page'))) or self.actions >= self.c['max_actions']:
            return self.observe(), dict(accepted=False, reason='episode finished')
        self.actions += 1
        try:
            self._require(isinstance(action, dict), 'action must be an object')
            kind = action.get('action')
            self._require(isinstance(kind, str) and kind in self.ACTIONS, 'unknown action')
            self._require(set(action) == self.ACTIONS[kind] | {'action'}, 'action fields mismatch')
            for key in set(action)-{'action', 'refine', 'seconds', 'offset', 'limit'}:
                self._require(isinstance(action[key], str), 'identifiers must be strings')
            result = self._execute(kind, action)
            feedback = {'accepted': True, **(result or {})}
        except Rejected as exc:
            feedback = dict(accepted=False, reason=str(exc))
        except Exception as exc:
            # Backend/provider failures are evaluator-only, terminal and fail closed.
            self.terminal_error = repr(exc)
            feedback = dict(accepted=False, reason='backend failure; episode terminated')
        self.trace.append(deepcopy(dict(action=action, response=feedback, elapsed_s=self.time)))
        return self.observe(), feedback

    def _execute(self, kind, a):
        stations = self.c['layout']['stations']
        sid = a.get('sample')
        station = a.get('station')
        if sid is not None:
            self._require(sid in self.samples, 'unknown sample')
        if station is not None:
            self._require(station in stations, 'unknown station')
        sample = self.samples.get(sid)
        if kind == 'navigate':
            self._require(self.held is None or not self.c['robot'].get('transport_requires_stow', False),
                          'secure load before navigating')
            distance, path = self._path(stations[station]['dock_node'])
            self.docked = None
            response = self.backend.navigate(path)
            self._require(response['accepted'], 'navigation rejected')
            self.node, self.docked = path[-1], None
            self._advance(distance/self.c['robot']['speed_m_s'])
            return dict(distance_m=distance, path=path)
        if kind == 'dock':
            self._require(type(a['refine']) is bool, 'refine must be boolean')
            self._require(self.node == stations[station]['dock_node'], 'navigate to station first')
            self.docked = None
            response = self.backend.dock(station, a['refine'])
            self._advance(2.)
            valid = (number(response['position_error_m']) and number(response['yaw_error_deg'])
                     and response['position_error_m'] <= self.c['robot']['dock_position_tolerance_m']
                     and response['yaw_error_deg'] <= self.c['robot']['dock_yaw_tolerance_deg'])
            self._require(response['accepted'] and valid, 'docking rejected; refine localization')
            self.docked = station
            return response
        if kind == 'inspect':
            self._require(sample['station'] == self.docked and self.docked is not None, 'dock at sample first')
            for step in self.steps.values():
                if step['kind'] == 'identify' and set(step['requires']) <= set(sample['completed']):
                    if step.get('station_capability') not in (None, *self.c['catalog'][stations[self.docked]['device']]['capabilities']):
                        continue
                    if step['id'] not in sample['completed']:
                        sample['completed'].append(step['id'])
                    sample['identified'] = True
            return dict(observed_id=sid)
        if kind == 'pick':
            self._require(self.held is None and self.docked is not None and sample['station'] == self.docked, 'sample not available at dock')
            self._require(sample['identified'], 'inspect sample first')
            self._require(not sample['handling_lock'], 'sample handling locked until '+str(sample['handling_lock']))
            self._require(not any(j['sample'] == sid and j['state'] == 'running' for j in self.jobs.values()), 'sample processing')
            self._require(not self._down(self.docked, self.time, self.time), 'station unavailable')
            self._require(self.access.get(self.docked, 'open') == 'open', 'open guard before loading/unloading')
            self._require(self.backend.transfer(sid, self.docked, 'pick')['accepted'], 'pick rejected')
            self.held = sid
            sample.update(station=None, slot=None)
            self._advance(4.)
        elif kind == 'stow':
            self._require(self.held is not None and self.stowed is None and self.docked is not None, 'no load or transport storage occupied')
            self._require(self.backend.transfer(self.held, self.c['robot'].get('transport_storage', 'transport_tray'), 'stow')['accepted'], 'transport retention unverified')
            self.stowed, self.held = self.held, None
            self._advance(3.)
        elif kind == 'unstow':
            self._require(self.stowed is not None and self.held is None and self.docked is not None, 'dock before retrieving secured load')
            self._require(self.backend.transfer(self.stowed, self.c['robot'].get('transport_storage', 'transport_tray'), 'unstow')['accepted'], 'retrieval failed')
            self.held, self.stowed = self.stowed, None
            self._advance(3.)
        elif kind == 'access':
            self._require(station in self.access and a['mode'] in ('open', 'closed'), 'unsupported access command')
            self._require(self.docked == station, 'dock before operating guard')
            self._require(self.held is None, 'gripper must be clear before operating guard')
            self._require(not any(j['station'] == station and j['state'] == 'running' for j in self.jobs.values()), 'instrument operating')
            self._require(self.backend.access(station, a['mode'])['accepted'], 'guard position unverified')
            self.access[station] = a['mode']
            self._advance(2.)
        elif kind == 'place':
            self._require(self.held is not None and self.docked == station, 'dock with a held sample first')
            self._require(a['slot'] in stations[station]['slots'], 'unknown slot')
            self._require(not any(s['station'] == station and s['slot'] == a['slot'] for s in self.samples.values()), 'slot occupied')
            self._require(not self._down(station, self.time, self.time), 'station unavailable')
            self._require(self.access.get(station, 'open') == 'open', 'open guard before loading/unloading')
            carrier = self.samples[self.held]['carrier']
            self._require(carrier in self.c['catalog'][stations[station]['device']]['accepts'], 'incompatible carrier')
            self._require(self.backend.transfer(self.held, station, 'place')['accepted'], 'placement rejected')
            self.samples[self.held].update(station=station, slot=a['slot'])
            self.held = None
            self._advance(4.)
        elif kind in ('diagnose_measurement', 'repair_measurement'):
            self._require(callable(getattr(self.providers, 'diagnostic', None)), 'measurement diagnostics unavailable')
            self._require(sample['station'] == self.docked and self.docked is not None, 'dock at sample first')
            self._require(self.held is None and not sample['handling_lock'], 'sample must be released and unlocked')
            self._require(not any(j['sample'] == sid and j['state'] == 'running' for j in self.jobs.values()), 'sample processing')
            repair = kind == 'repair_measurement'
            if repair:
                self._require(sample['state'].get('support_contact_detected') is True, 'positive support inspection required')
            response = self.providers.diagnostic(sample, repair=repair)
            self._require(response.get('outcome') == 'accepted', 'diagnostic rejected')
            if repair:
                invalid = {s['id'] for s in self.steps.values() if s.get('provider') == 'physical_contact_mass'}
                while True:
                    more = {s['id'] for s in self.steps.values() if set(s['requires']) & invalid}
                    if more <= invalid:break
                    invalid |= more
                sample['completed'] = [s for s in sample['completed'] if s not in invalid]
                for job in self.jobs.values():
                    if job['sample'] == sid and job['step'] in invalid:job['superseded'] = True
                sample['state'].pop('support_contact_detected', None)
                sample['state']['measurement_revision'] = sample['state'].get('measurement_revision', 0)+1
            else:
                value = response.get('inspection', {}).get('support_contact_N')
                self._require(number(value), 'invalid support observation')
                sample['state']['support_contact_detected'] = value > .001
            return response
        elif kind == 'retry_release':
            self._require(sample['station'] == self.docked and self.docked is not None, 'dock at sample first')
            self._require('detach' in self.c['catalog'][stations[self.docked]['device']]['capabilities'], 'release station required')
            self._require(sample['state'].get('inspection_valid') is False, 'failed inspection required')
            self._require(sample['release_retries'] < 1, 'release retry budget exhausted')
            self._require(not any(j['sample'] == sid and j['state'] == 'running' for j in self.jobs.values()), 'sample processing')
            self._require(self.backend.retry_release(sid)['accepted'], 'release retry rejected')
            sample['release_retries'] += 1
            sample['completed'] = [x for x in sample['completed'] if 'inspection_tolerance_mm' not in self.steps[x]]
            # A commanded retry is not evidence of successful release. Reinspection is mandatory.
            sample['state']['inspection_valid'] = False
            self._advance(10.)
        elif kind in ('start', 'archive'):

            step = self.steps.get(a['step'])
            self._require(step is not None, 'unknown step')
            self._require(step['id'] not in sample['completed'], 'step already complete')
            self._require(set(step['requires']) <= set(sample['completed']), 'dependencies incomplete')
            self._require(not any(j['sample'] == sid and j['state'] == 'running' for j in self.jobs.values()), 'sample processing')
            if kind == 'archive':
                self._require(step['kind'] == 'archive' and sample['station'] is not None, 'not an archive placement')
                self._require(stations[sample['station']]['role'] == step['destination_role'], 'wrong archive role')
                sample['completed'].append(step['id'])
                return
            self._require(step['kind'] == 'process', 'not a process step')
            self._require(sample['station'] == station, 'sample not loaded')
            self._require(step['capability'] in self.c['catalog'][stations[station]['device']]['capabilities'], 'missing capability')
            self._require(self.access.get(station, 'closed') == 'closed', 'close guard before processing')
            self._require(not any(j['station'] == station and j['state'] == 'running' for j in self.jobs.values()), 'device busy')
            self._require(not self._down(station, self.time, self.time+step['duration_s']), 'device unavailable during job')
            self._require(all(sample['state'].get(k) == v for k, v in step.get('required_state', {}).items()), 'sample state incompatible')
            costs = step.get('consumes', {})
            self._require(all(self.resources[k] >= v for k, v in costs.items()), 'consumable depleted or waste capacity exhausted')
            if 'output_carrier' in step:
                self._require(sample['carrier'] == step['input_carrier'], 'wrong input carrier')
                occupied = {v['slot'] for v in self.retained_carriers.values() if v['station'] == station}
                return_slot = next((s for s in stations[station].get('retained_carrier_slots', []) if s not in occupied), None)
                self._require(return_slot is not None, 'empty carrier return storage full')
                self.retained_carriers[sample['carrier_id']] = dict(station=station, slot=return_slot,
                    carrier=sample['carrier'], state='reserved_until_detachment')
            for resource, amount in costs.items():
                self.resources[resource] -= amount
            job = f'job-{len(self.jobs)}'
            self.jobs[job] = dict(sample=sid, station=station, step=step['id'], state='running',
                                  start_s=self.time, end_s=self.time+step['duration_s'], read=False)
            return dict(job=job)
        elif kind == 'wait':
            self._require(number(a['seconds'], True) and a['seconds'] <= 86400, 'wait must be in (0,86400]')
            self._advance(a['seconds'])
        elif kind == 'read':
            self._require(a['job'] in self.jobs, 'unknown job')
            job = self.jobs[a['job']]
            self._require(job['state'] == 'complete', 'measurement not ready')
            if 'result' not in job:
                spec = next(s for s in self.c['samples'] if s['id'] == job['sample'])
                job['result'] = self.store.capture(self.providers.result(self.steps[job['step']]['provider'], spec, a['job']))
            job['read'] = True
            return dict(result=deepcopy(job['result']))
        elif kind == 'read_page':
            try:
                return self.store.read_page(a['handle'], a['field'], offset=a['offset'], limit=a['limit'])
            except ValueError as exc:
                raise Rejected(str(exc)) from exc

    def report(self):
        return dict(success=self.success, evidence_mode=self.backend.evidence_mode,
                    mobile_physics_validated=False, elapsed_s=self.time,
                    scientific_score=None, success_scope='workflow completion only',
                    backend_error=self.terminal_error, actions=self.actions, trace=deepcopy(self.trace))
