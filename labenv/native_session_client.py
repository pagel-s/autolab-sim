"""Owned native GPU session and independent per-world scientific clients.

Every action waits for a new public boundary or a terminal episode. Terminal
reward is fetched separately, after operations end. Observation timeouts never
restart a worker or claim that it exited. Session ownership is separate from
individual world clients, so closing a world cannot stop another laboratory.
"""
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from urllib.parse import urlparse

from .gpu_lease import GpuLease
from .native_session_control import TERMINAL

ROOT=Path(__file__).resolve().parents[1]


class NativeWorkerError(RuntimeError):
    pass


class NativeSessionClient:
    def __init__(self, endpoint, world, *, process=None, physical_output=None, trace_path=None, timeout=600.,episode_limit=None):
        parsed=urlparse(endpoint)
        if parsed.scheme not in ('http','https') or not parsed.hostname or parsed.username or parsed.password or parsed.query:
            raise ValueError('Credential-free explicit HTTP(S) native endpoint required')
        if type(world) is not int or world<0:raise ValueError('Nonnegative world id required')
        self.endpoint=endpoint.rstrip('/');self.world=world;self.process=process
        self.physical_output=Path(physical_output) if physical_output else None
        self.trace_path=Path(trace_path) if trace_path else None
        self.timeout=timeout;self.observation=None;self.epoch=None;self.trace=[];self.episode_limit=episode_limit

    def _save(self):
        if self.trace_path:
            temp=self.trace_path.with_suffix('.tmp')
            temp.write_text(json.dumps(dict(world=self.world,protocol_version=2,events=self.trace),indent=2)+'\n')
            temp.replace(self.trace_path)

    def _fetch(self,path,body=None):
        req=Request(self.endpoint+path,data=json.dumps(body).encode() if body is not None else None,
                    headers={'Content-Type':'application/json'})
        try:
            with urlopen(req,timeout=5) as response:return json.load(response)
        except HTTPError as exc:
            message=exc.read(4096).decode(errors='replace');exc.close()
            raise ValueError('Native request refused: '+message) from exc

    def _final_observation(self):
        if self.physical_output is None:return None
        try:
            data=json.loads((self.physical_output/'public-control-final.json').read_text())
            return next(w for w in data['worlds'] if w['id']==self.world)
        except (OSError,ValueError,KeyError,StopIteration):return None

    def observe(self):
        if self.process is not None and self.process.poll() is not None:
            obs=self._final_observation()
            if obs is None:raise NativeWorkerError('Worker exited without a final public snapshot')
        else:obs=None
        if obs is None:
            return self._live_observation()
        return self._check_observation(obs)

    def _live_observation(self):
        try:obs=self._fetch('/world/'+str(self.world))
        except OSError:
            # Only a confirmed exited process permits file fallback. A timeout
            # or transient socket error while it lives is not a terminal event.
            if self.process is None or self.process.poll() is None:raise
            obs=self._final_observation()
            if obs is None:raise NativeWorkerError('Worker exited without a final public snapshot')
        return self._check_observation(obs)

    def _check_observation(self,obs):
        if not isinstance(obs,dict) or set(obs)!={'id','revision','status','observations','commands'} or obs['id']!=self.world:
            raise NativeWorkerError('Unexpected public world envelope')
        if obs['status']=='closed':raise NativeWorkerError('Worker closed an unfinished episode')
        return obs

    def _wait(self,predicate):
        deadline=time.monotonic()+self.timeout
        while time.monotonic()<deadline:
            try:
                obs=self.observe()
                if predicate(obs):return obs
                if obs['status'] in TERMINAL:raise NativeWorkerError('Episode ended before the requested observation boundary')
            except OSError:
                if self.process is not None and self.process.poll() is not None:
                    raise NativeWorkerError('Worker exited while awaiting a public boundary')
            time.sleep(.03)
        raise TimeoutError('Native observation deadline expired; worker was not restarted')

    @staticmethod
    def episode(obs):
        events=[o for o in obs['observations'] if o['type']=='episode']
        if len(events)!=1:raise NativeWorkerError('One public episode identity required')
        return events[0]['epoch']

    def reset(self):
        if self.observation and self.observation['status'] in TERMINAL and self.episode_limit is not None and self.epoch+1>=self.episode_limit:
            raise ValueError('Session episode budget exhausted; provision a new owning session')
        current=self.observe()
        row=dict(kind='reset',before=deepcopy(current),status='requesting')
        self.trace.append(row);self._save()
        try:
            if current['status'] in TERMINAL and self.epoch is not None:
                row['response']=self._fetch('/reset',dict(world=self.world,revision=current['revision']))
                minimum=current['revision']
            elif self.epoch is not None:
                raise ValueError('Cannot reset an active episode')
            else:minimum=-1
            obs=self._wait(lambda o:(o['status']=='awaiting_action' or o['status'] in TERMINAL) and o['revision']>minimum)
            if obs['commands']:raise ValueError('Cannot attach reset to an already controlled episode')
            self.epoch=self.episode(obs);self.observation=obs
            if obs['status'] in TERMINAL:
                result=self._evaluation(self.epoch)
                if result['world']!=self.world or result['epoch']!=self.epoch:raise NativeWorkerError('Cross-episode initial terminal result')
                if self.process is None or self.process.poll()is None:self._fetch('/ack',dict(world=self.world,revision=obs['revision']))
                row.update(status='terminal_before_action',observation=deepcopy(obs),terminal_evaluation=deepcopy(result));self._save()
                return deepcopy(obs),dict(epoch=self.epoch,terminal_evaluation=deepcopy(result))
            row.update(status='ready',observation=deepcopy(obs));self._save()
            return deepcopy(obs),dict(epoch=self.epoch)
        except BaseException as exc:
            row.update(status='failed',error=repr(exc));self._save();raise

    def _evaluation(self,epoch):
        if self.process is not None and self.process.poll() is not None:
            if self.physical_output is None:raise NativeWorkerError('Worker exited without accessible terminal evidence')
            values=json.loads((self.physical_output/'terminal-evaluations.json').read_text())
            return next(v for v in values if v['world']==self.world and v['epoch']==epoch)
        try:return self._fetch(f'/world/{self.world}/evaluation?epoch={epoch}')
        except OSError:
            if self.process is None or self.process.poll() is None or self.physical_output is None:raise
            values=json.loads((self.physical_output/'terminal-evaluations.json').read_text())
            return next(v for v in values if v['world']==self.world and v['epoch']==epoch)

    def step(self,command):
        if self.observation is None or self.observation['status']!='awaiting_action':
            raise ValueError('Reset to a fresh action boundary before stepping')
        before=deepcopy(self.observation)
        row=dict(kind='action',epoch=self.epoch,observation=before,command=deepcopy(command),status='requesting')
        self.trace.append(row);self._save();start=time.monotonic()
        try:
            row['response']=self._fetch('/action',dict(world=self.world,revision=before['revision'],command=command))
            obs=self._wait(lambda o:o['revision']>before['revision'] and (o['status']=='awaiting_action' or o['status'] in TERMINAL))
            if self.episode(obs)!=self.epoch:raise NativeWorkerError('Another client reset the episode before delivery')
            reward=0.;terminated=truncated=False;info=dict(epoch=self.epoch)
            if obs['status'] in TERMINAL:
                result=self._evaluation(self.epoch)
                if result['world']!=self.world or result['epoch']!=self.epoch:raise NativeWorkerError('Cross-episode terminal result')
                reward=result['reward'];terminated=result['terminated'];truncated=result['truncated']
                info['terminal_evaluation']=result
                row['terminal_evaluation']=deepcopy(result)
                try:self._fetch('/ack',dict(world=self.world,revision=obs['revision']))
                except OSError:
                    if self.process is None or self.process.poll() is None:raise
            self.observation=obs
            row.update(status='completed',next_observation=deepcopy(obs),seconds=time.monotonic()-start)
            self._save()
            return deepcopy(obs),reward,terminated,truncated,info
        except BaseException as exc:
            row.update(status='failed',error=repr(exc),seconds=time.monotonic()-start);self._save();raise

    def abort(self,reason='policy_error'):
        obs=self.observe()
        self._fetch('/abort',dict(world=self.world,revision=obs['revision'],reason=reason))
        terminal=self._wait(lambda o:o['status']=='aborted')
        result=self._evaluation(self.episode(terminal))
        self._fetch('/ack',dict(world=self.world,revision=terminal['revision']))
        self.observation=terminal
        return result


class NativeLabSession:
    def __init__(self,output,*,num_worlds=2,episodes_per_world=1,command_budget=20,
                 stage='workflow',port=8794,cameras=False,physical_cases=None,process_provider='linear',specimens=None,
                 placement_cases=None,diagnostic_views=False,template=None,network=None,world_bundle=None,root=ROOT):
        if type(num_worlds) is not int or not 1<=num_worlds<=16:raise ValueError('World count must be 1..16')
        if type(episodes_per_world) is not int or not 1<=episodes_per_world<=64:raise ValueError('Episode cap must be 1..64')
        if type(command_budget) is not int or not 1<=command_budget<=20:raise ValueError('Command budget must be 1..20')
        if stage not in ('balance','workflow'):raise ValueError('Scientific fixture or complete workflow stage required')
        if process_provider not in ('linear','hyperelastic','recorded_compression','spatial'):raise ValueError('Declared native provider required')
        if process_provider=='recorded_compression' and specimens is None:raise ValueError('Recorded compression needs explicit specimens')
        self.root=Path(root).resolve();self.output=Path(output).resolve();self.count=num_worlds
        self.episodes=episodes_per_world;self.budget=command_budget;self.stage=stage;self.port=port
        self.cameras=cameras;self.cases=Path(physical_cases).resolve() if physical_cases else None
        self.provider=process_provider
        self.specimens=Path(specimens).resolve() if specimens else None
        self.placement_cases=Path(placement_cases).resolve() if placement_cases else None
        self.diagnostic_views=diagnostic_views
        self.template=Path(template).resolve() if template else None
        self.network=Path(network).resolve() if network else None
        self.world_bundle=Path(world_bundle).resolve() if world_bundle else None
        if self.world_bundle:
            from .room_worlds import load_bundle
            if process_provider!='spatial' or stage!='workflow' or template is not None or network is not None:raise ValueError('World bundle owns its spatial workflow scene/network inputs')
            bundle=load_bundle(self.world_bundle,num_worlds)
            self.template=bundle['templates'][0];self.network=self.world_bundle.parent/bundle['manifest']['worlds'][0]['network']
        if diagnostic_views and not cameras:raise ValueError('Diagnostic views require actual cameras')
        if type(port) is not int or not 0<=port<=65535:raise ValueError('Valid local port required')
        self.process=None;self.log=None;self.clients={};self.lease=GpuLease.from_environment(self.root/'reports/.lab-gpu-owner.lock',legacy_flock=True)
        self.report=dict(status='not_started',protocol_version=2,num_worlds=num_worlds,
            episodes_per_world=episodes_per_world,command_budget=command_budget,process_provider=process_provider,source_sha256={},session_id=uuid.uuid4().hex)

    def _save(self):
        temp=self.output/'session.tmp';temp.write_text(json.dumps(self.report,indent=2)+'\n');temp.replace(self.output/'session.json')

    def start(self):
        self.output.mkdir(parents=True,exist_ok=False)
        for source in (Path(__file__),self.root/'labenv/gpu_lease.py'):
            raw=source.read_bytes();(self.output/source.name).write_bytes(raw)
            self.report['source_sha256'][source.name]=hashlib.sha256(raw).hexdigest()
        self.report.update(status='waiting_for_gpu_lease',coordinator_pid=os.getpid());self._save()
        try:
            self.lease.acquire()
            import socket
            with socket.socket() as probe:
                probe.setsockopt(socket.SOL_SOCKET,socket.SO_REUSEADDR,1);probe.bind(('127.0.0.1',self.port))
                self.port=probe.getsockname()[1]
            command=[str(self.root/'vendor/IsaacLab-Arena/.venv/bin/python'),str(self.root/'scripts/qualify_native_labs.py'),
                '--num-envs',str(self.count),'--stage',self.stage,'--start-docked','--control-port',str(self.port),
                '--control-protocol','2','--command-budget',str(self.budget),'--episodes-per-world',str(self.episodes),
                '--control-session-id',self.report['session_id'],
                '--process-provider',self.provider,
                '--max-steps',str(180000*self.episodes),'--output',str(self.output/'physical')]
            if self.cameras:command+=['--cameras']
            if self.diagnostic_views:command+=['--diagnostic-views']
            for name,path,flag in [('frozen-template.usdc',self.template,'--template'),('frozen-station-network.json',self.network,'--network')]:
                if path is not None:
                    raw=path.read_bytes();(self.output/name).write_bytes(raw)
                    self.report.setdefault('scene_input_sha256',{})[name]=hashlib.sha256(raw).hexdigest()
                    command+=[flag,str(self.output/name)]
            if self.world_bundle:
                from .room_worlds import load_bundle
                bundle=load_bundle(self.world_bundle,self.count);dest=self.output/'frozen-worlds';dest.mkdir()
                for name in bundle['manifest']['files_sha256']:
                    target=dest/name;target.parent.mkdir(parents=True,exist_ok=True);raw=(self.world_bundle.parent/name).read_bytes();target.write_bytes(raw)
                    self.report['scene_input_sha256'][str(target.relative_to(self.output))]=hashlib.sha256(raw).hexdigest()
                raw=self.world_bundle.read_bytes();(dest/'worlds.json').write_bytes(raw)
                self.report['scene_input_sha256']['frozen-worlds/worlds.json']=hashlib.sha256(raw).hexdigest()
                load_bundle(dest/'worlds.json',self.count);command+=['--world-bundle',str(dest/'worlds.json')]
            if self.cases:
                raw=self.cases.read_bytes();(self.output/'frozen-physical-cases.json').write_bytes(raw)
                command+=['--physical-cases',str(self.output/'frozen-physical-cases.json')]
            if self.specimens:
                raw=self.specimens.read_bytes();(self.output/'frozen-specimens.json').write_bytes(raw)
                command+=['--specimens',str(self.output/'frozen-specimens.json')]
            if self.placement_cases:
                raw=self.placement_cases.read_bytes();(self.output/'frozen-placement-cases.json').write_bytes(raw)
                command+=['--placement-cases',str(self.output/'frozen-placement-cases.json')]
            self.log=(self.output/'physical.log').open('w')
            self.process=subprocess.Popen(command,cwd=self.root,stdout=self.log,stderr=subprocess.STDOUT,
                start_new_session=True,**self.lease.child_options({**os.environ,'OMNI_KIT_ACCEPT_EULA':'yes'}))
            self.report.update(status='starting',command=command,owned_pid=self.process.pid,gpu_lease=self.lease.metadata());self._save()
            deadline=time.monotonic()+240
            while time.monotonic()<deadline:
                if self.process.poll() is not None:raise NativeWorkerError('Native session exited before readiness')
                try:
                    with urlopen(f'http://127.0.0.1:{self.port}/health',timeout=2) as response:health=json.load(response)
                    if health.get('protocol_version')!=2 or health.get('worlds')!=self.count or health.get('session_id')!=self.report['session_id']:raise NativeWorkerError('Wrong native session endpoint')
                    if health.get('status')=='ready':break
                except OSError:pass
                time.sleep(.1)
            else:raise TimeoutError('Native session startup deadline expired')
            self.report.update(status='running',health=health);self._save();return self
        except BaseException as exc:
            self.report.update(status='failed',error=repr(exc));self.close();raise

    def client(self,world,*,timeout=900.):
        if self.process is None:raise ValueError('Start the native session first')
        if type(world) is not int or not 0<=world<self.count:raise ValueError('Unknown world')
        if world not in self.clients:
            self.clients[world]=NativeSessionClient(f'http://127.0.0.1:{self.port}',world,process=self.process,
                physical_output=self.output/'physical',trace_path=self.output/f'client-world-{world}.json',timeout=timeout)
            self.clients[world].episode_limit=self.episodes
        return self.clients[world]

    def wait(self,timeout=60.):
        if self.process is None:raise ValueError('No native worker')
        code=self.process.wait(timeout=timeout)
        self.report.update(status='completed' if code==0 else 'failed',returncode=code);self._save()
        if code:raise NativeWorkerError('Native session ended with an execution error')

    def close(self):
        if self.process is not None:
            if self.process.poll() is None:
                os.killpg(self.process.pid,signal.SIGINT)
                try:self.process.wait(timeout=30)
                except subprocess.TimeoutExpired:os.killpg(self.process.pid,signal.SIGKILL);self.process.wait(timeout=5)
                if self.report['status'] not in ('failed','completed'):self.report['status']='stopped'
            self.report['shutdown']=dict(pid=self.process.pid,stopped=self.process.poll() is not None,returncode=self.process.returncode)
            self.report['returncode']=self.process.returncode
            if self.report['status'] in ('running','starting','waiting_for_gpu_lease'):
                self.report.update(status='failed',error=self.report.get('error') or 'Worker exited before confirmed session completion')
        if self.log is not None:self.log.close();self.log=None
        if self.output.is_dir():self._save()
        self.lease.close()

    def __enter__(self):return self.start()
    def __exit__(self,*args):self.close()
