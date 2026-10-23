"""Local operator jobs with persistent PID identity, leases and final audits.

This is a human control plane. Evaluator reports must never become agent inputs.
Commands come from validated presets; callers cannot provide paths or shell code.
"""
import hashlib
import json
import os
import re
import signal
import subprocess
import sys
import uuid
from datetime import datetime,timezone
from pathlib import Path
from .gpu_lease import ENVIRONMENT_KEY,PARENT_KEY
from .native_lab_audit import audit as audit_reference
from .native_experiment_audit import audit as audit_experiment

ROOT=Path(__file__).resolve().parents[1]
SUPERVISOR_SOURCE=Path(__file__).read_bytes()
AUDITOR_SOURCES={f.name:f.read_bytes() for f in (Path(__file__).with_name('native_lab_audit.py'),
    Path(__file__).with_name('native_experiment_audit.py'),Path(__file__).with_name('native_numeric_audit.py'),
    Path(__file__).with_name('native_scientific_plan.py'))}


def process_identity(pid):
    try:
        fields=Path(f'/proc/{pid}/stat').read_text().rsplit(')',1)[1].split()
        if fields[0] in ('Z','X'):return None
        return dict(pid=pid,start_ticks=int(fields[19]),
                    command=[v.decode() for v in Path(f'/proc/{pid}/cmdline').read_bytes().split(b'\0') if v])
    except (OSError,ValueError,IndexError):return None


def validate_spec(spec):
    if not isinstance(spec,dict) or set(spec)!={'kind','worlds','provider'}:
        raise ValueError('kind, worlds and provider required; no extra fields')
    if spec['kind'] not in ('reference','agent_rehearsal','agent_design','materials_scientist','native_materials','spatial_room'):raise ValueError('Unknown operator preset')
    if spec['kind']=='spatial_room':
        if type(spec['worlds'])is not int or spec['worlds']!=2 or spec['provider']!='spatial':raise ValueError('Spatial room qualification uses two furnished laboratories and the spatial provider')
        return dict(spec)
    if spec['kind']=='native_materials':
        if type(spec['worlds'])is not int or spec['worlds']!=2 or spec['provider']!='recorded':
            raise ValueError('Native materials preset uses batches of two mobile labs and recorded compression curves')
        return dict(spec)
    if spec['kind']=='materials_scientist':
        if type(spec['worlds'])is not int or spec['worlds']!=1 or spec['provider']!='recorded':
            raise ValueError('Materials scientist preset uses one physical cell and recorded compression curves')
        return dict(spec)
    if type(spec['worlds'])is not int or spec['worlds'] not in (2,4,8,16):raise ValueError('worlds must be 2, 4, 8 or 16')
    if spec['provider'] not in ('linear','hyperelastic'):raise ValueError('Unknown numerical process provider')
    if spec['kind']!='reference' and (spec['worlds']!=4 or spec['provider']!='linear'):
        raise ValueError('Current agent campaign uses four worlds and the linear provider')
    return dict(spec)


def build_command(root,spec,output):
    if spec['kind']=='spatial_room':
        return [str(root/'vendor/IsaacLab/.venv/bin/python'),str(root/'scripts/qualify_spatial_room.py'),
                '--stage','workflow','--num-worlds','2','--room',str(root/'reports/native-spatial-room-template-002'),'--output',str(output)]
    if spec['kind']=='native_materials':
        return [str(root/'vendor/IsaacLab/.venv/bin/python'),str(root/'scripts/run_native_materials_campaign.py'),
                '--split','validation','--seed','403','--budget','6','--candidate-count','12',
                '--batch-size','2','--output',str(output)]
    if spec['kind']=='materials_scientist':
        return [sys.executable,str(root/'scripts/run_materials_scientist.py'),'--split','validation',
                '--seed','403','--budget','6','--candidate-count','12','--output',str(output)]
    if spec['kind']=='reference':
        return [str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),str(root/'scripts/qualify_native_labs.py'),
                '--stage','workflow','--start-docked','--cameras','--num-envs',str(spec['worlds']),
                '--process-provider',spec['provider'],'--output',str(output)]
    command=[sys.executable,str(root/'scripts/run_native_rehearsal.py'),'--thinking','--cameras',
            '--thought-token-cap','1024','--output-token-cap','2048','--review-rounds','1',
            '--require-physical-gate',str(root/'reports/native-labs-archive-002/qualification.json'),
            '--output',str(output)]
    if spec['kind']=='agent_rehearsal':command+=['--initial-proposal',str(root/'configs/experiments/native-direct-plan.json')]
    return command


class NativeSupervisor:
    def __init__(self,root=ROOT):
        self.root=Path(root).resolve();self.base=self.root/'reports/operator-jobs';self.base.mkdir(parents=True,exist_ok=True)
        self.children={}

    def _path(self,job):
        if not isinstance(job,str) or not re.fullmatch(r'[0-9a-f]{12}',job):raise ValueError('Unknown operator job')
        return self.base/(job+'.json')

    def _save(self,record):
        path=self._path(record['id']);temp=path.with_suffix('.tmp')
        temp.write_text(json.dumps(record,indent=2)+'\n');temp.replace(path)

    def _load(self,job):
        try:return json.loads(self._path(job).read_text())
        except (OSError,ValueError) as exc:raise ValueError('Unknown operator job') from exc

    def launch(self,spec):
        spec=validate_spec(spec);job=uuid.uuid4().hex[:12]
        if spec['kind']=='spatial_room':self._require_spatial_fixture()
        name=('native-room-spatial-operator-' if spec['kind']=='spatial_room' else 'native-materials-campaign-operator-' if spec['kind']=='native_materials' else 'materials-scientist-operator-' if spec['kind']=='materials_scientist' else 'native-labs-operator-' if spec['kind']=='reference' else 'native-rehearsal-operator-')+job
        output=self.root/'reports'/name;command=build_command(self.root,spec,output)
        (self.base/(job+'-supervisor-source.py')).write_bytes(SUPERVISOR_SOURCE)
        env={k:v for k,v in os.environ.items() if k not in (ENVIRONMENT_KEY,PARENT_KEY)}
        env['OMNI_KIT_ACCEPT_EULA']='yes'
        with (self.base/(job+'.log')).open('w') as log:
            child=subprocess.Popen(command,cwd=self.root,stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                                   start_new_session=True,env=env)
        self.children[job]=child;identity=process_identity(child.pid)
        record=dict(id=job,spec=spec,command=command,pid=child.pid,
            start_ticks=identity['start_ticks'] if identity else None,status='starting',
            created_utc=datetime.now(timezone.utc).isoformat(),output=str(output.relative_to(self.root)),
            supervisor_source_sha256=hashlib.sha256(SUPERVISOR_SOURCE).hexdigest())
        self._save(record)
        return self._public(record,identity is not None)

    def stop(self,job):
        record=self._load(job);identity=process_identity(record['pid'])
        if (identity is None or identity['start_ticks']!=record['start_ticks']
                or identity['command']!=record['command']):
            raise ValueError('Job has no matching live owned process; no signal sent')
        if os.getpgid(record['pid'])!=record['pid']:raise ValueError('Owned process group does not match')
        os.killpg(record['pid'],signal.SIGTERM)
        record.update(status='stopping',stop_requested_utc=datetime.now(timezone.utc).isoformat());self._save(record)
        return self._public(record,True)

    def _public(self,record,live):
        result={k:record.get(k) for k in ('id','spec','pid','status','created_utc','output','error','audit_status','stop_requested_utc')}
        result['live_process_verified']=live
        result['viewer_url']=('/?view=nativeLabs&native='+record['output']+'/session/physical' if record['spec']['kind']=='spatial_room' else '/?view=materialsSearch&materials='+record['output'] if record['spec']['kind'] in ('materials_scientist','native_materials')
            else '/?view=nativeLabs&native='+record['output']+('/final-execution' if record['spec']['kind']!='reference' else ''))
        if record['status']=='failed' and record['spec']['kind']!='reference':
            try:
                campaign=json.loads((self.root/record['output']/('qualification.json' if record['spec']['kind'] in ('materials_scientist','native_materials','spatial_room') else 'campaign.json')).read_text())
                result['error']=campaign.get('error') or result['error']
            except (OSError,ValueError):pass
        return result

    def _require_spatial_fixture(self):
        folder=self.root/'reports/native-room-spatial-workflow-001'
        try:
            audit=json.loads((folder/'spatial-room-audit.json').read_text());physical=json.loads((folder/'session/physical/qualification.json').read_text())
            coordinator=json.loads((folder/'qualification.json').read_text())
            if coordinator.get('status')!='executed' or coordinator.get('stage')!='workflow' or coordinator.get('num_worlds')!=2 or physical.get('requested_stage')!='workflow' or physical.get('num_envs')!=2:
                raise ValueError('A complete two-world workflow is required, not a balance fixture')
            if audit.get('status')!='passed' or not audit.get('checks') or not all(c['passed'] for c in audit['checks']):raise ValueError('Fixture audit not passed')
            required_inputs={'qualification.json','session/session.json','session/physical/qualification.json','session/physical/station-network.json'}
            if audit.get('requested_stage')!='workflow' or audit.get('scientific_valid_episodes')!=2 or not required_inputs.issubset(audit.get('input_sha256',{})) or set(audit.get('audit_sources_sha256',{}))!={'room_spatial_audit.py','spatial_fem.py','room_scientific.py'}:
                raise ValueError('Full workflow audit and bound source/input manifests are required')
            for name,sha in audit['input_sha256'].items():
                path=(folder/name).resolve()
                if not path.is_relative_to(folder.resolve()) or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:raise ValueError('Fixture evidence changed')
            for name in ('native_lab_runner.py','room_scientific.py','room_instrument_runtime.py','spatial_process.py','spatial_process_kernels.py','spatial_fem.py','native_session_control.py'):
                if physical['source_sha256'].get(name)!=hashlib.sha256((self.root/'labenv'/name).read_bytes()).hexdigest():raise ValueError('Spatial runtime changed after fixture')
            template=self.root/'reports/native-spatial-room-template-002/native-room.usdc'
            if physical['template_sha256']!=hashlib.sha256(template.read_bytes()).hexdigest():raise ValueError('Spatial room changed after fixture')
            owner=json.loads((folder/'session/session.json').read_text())
            network=self.root/'reports/native-spatial-room-template-002/station-network.json'
            if owner['scene_input_sha256']['frozen-station-network.json']!=hashlib.sha256(network.read_bytes()).hexdigest():raise ValueError('Spatial station network changed after qualification')
            for name,sha in audit['audit_sources_sha256'].items():
                if hashlib.sha256((self.root/'labenv'/name).read_bytes()).hexdigest()!=sha:raise ValueError('Spatial auditor changed after qualification')
        except (OSError,KeyError,TypeError,ValueError) as exc:raise ValueError('A completed, source-matched four-port spatial-room qualification is required: '+str(exc)) from exc

    def _finalize_spatial_room(self,output):
        coordinator=json.loads((output/'qualification.json').read_text())
        if coordinator.get('status')!='executed' or coordinator.get('stage')!='workflow':raise ValueError(coordinator.get('error') or 'Full spatial room coordinator did not complete')
        audited=subprocess.run([str(self.root/'vendor/IsaacLab/.venv/bin/python'),str(self.root/'scripts/audit_spatial_room.py'),str(output)],cwd=self.root,
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        (output/'spatial-operator-audit.log').write_text(audited.stdout)
        if audited.returncode:raise ValueError('Independent spatial room audit failed')
        return json.loads((output/'spatial-room-audit.json').read_text())['status']

    def _finalize_native_materials(self,output):
        coordinator=json.loads((output/'qualification.json').read_text())
        if coordinator.get('status')!='completed':raise ValueError(coordinator.get('error') or 'Native materials coordinator did not finalize')
        audited=subprocess.run([str(self.root/'vendor/IsaacLab/.venv/bin/python'),
            str(self.root/'scripts/audit_native_materials.py'),str(output)],cwd=self.root,
            stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
        (output/'audit_native_materials.py.operator.log').write_text(audited.stdout)
        if audited.returncode:raise ValueError('Independent native materials audit failed')
        result=json.loads((output/'campaign-audit.json').read_text())
        if not result.get('execution_integrity_passed') or not result.get('complete_mobile_campaign'):
            raise ValueError('Complete mobile campaign integrity did not pass')
        return result['status']

    def _finalize_materials(self,output):
        coordinator=json.loads((output/'qualification.json').read_text())
        if coordinator.get('status')!='completed':raise ValueError(coordinator.get('error') or 'Materials scientist did not finalize')
        if not all(coordinator.get(name,{}).get('stopped') is True for name in ('model_shutdown','worker_shutdown')):
            raise ValueError('Owned scientist processes did not confirm shutdown')
        runtime=self.root/'vendor/IsaacLab/.venv/bin/python'
        for script,target in (('audit_adaptive_materials.py',output/'campaign'),('audit_materials_scientist.py',output)):
            audited=subprocess.run([str(runtime),str(self.root/'scripts'/script),str(target)],cwd=self.root,
                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=120)
            (output/(script+'.operator.log')).write_text(audited.stdout)
            if audited.returncode:raise ValueError('Independent scientist audit failed: '+script)
        result=json.loads((output/'scientist-audit.json').read_text())
        if result.get('status')!='passed':raise ValueError('Scientist audit did not pass')
        return result['status']

    def refresh(self):
        for path in self.base.glob('*.json'):
            try:record=self._load(path.stem)
            except ValueError:continue
            identity=process_identity(record['pid'])
            live=identity is not None and identity['start_ticks']==record.get('start_ticks') and identity['command']==record['command']
            if live:
                if record['status']!='stopping':
                    output=self.root/record['output']
                    files=['qualification.json'] if record['spec']['kind'] in ('materials_scientist','native_materials','spatial_room') else ['scene.json'] if record['spec']['kind']=='reference' else ['campaign.json']
                    state=None
                    for name in files:
                        try:state=json.loads((output/name).read_text()).get('status')
                        except (OSError,ValueError):pass
                    status='queued' if state=='waiting_for_gpu_lease' else 'running'
                    if record['status']!=status:record['status']=status;self._save(record)
                continue
            child=self.children.pop(record['id'],None)
            if child is not None:record['observed_returncode']=child.poll()
            if record['status'] in ('completed','failed','stopped','completed_invalid_science','completed_unscored'):continue
            output=self.root/record['output']
            try:
                if record.get('stop_requested_utc'):
                    record['status']='stopped'
                elif record['spec']['kind']=='spatial_room':
                    assessed=self._finalize_spatial_room(output);record.update(audit_status=assessed,status='completed' if assessed=='passed' else 'failed')
                elif record['spec']['kind']=='native_materials':
                    assessed=self._finalize_native_materials(output)
                    record.update(audit_status=assessed,status='completed' if assessed=='passed' else 'completed_invalid_science' if assessed=='invalid_science' else 'completed_unscored')
                elif record['spec']['kind']=='materials_scientist':
                    assessed=self._finalize_materials(output)
                    record.update(audit_status=assessed,status='completed')
                else:
                    if record['spec']['kind']!='reference':
                        campaign=json.loads((output/'campaign.json').read_text())
                        if campaign.get('status')!='completed':raise ValueError(campaign.get('error') or 'Scientific coordinator did not finalize')
                        if any(s.get('stopped') is not True for s in campaign.get('owned_model_shutdowns',[])):
                            raise ValueError('Owned model shutdown was not confirmed')
                    target=output if record['spec']['kind']=='reference' else output/'final-execution'
                    raw=(target/'qualification.json').read_bytes();report=json.loads(raw)
                    if report.get('status') not in ('passed','evaluated'):
                        raise ValueError(report.get('error','Native execution did not complete'))
                    assessed=(audit_reference if record['spec']['kind']=='reference' else audit_experiment)(report)
                    sources=report.get('source_sha256',{})
                    intact=bool(sources) and all((target/name).is_file() and hashlib.sha256((target/name).read_bytes()).hexdigest()==sha for name,sha in sources.items())
                    assessed['checks'].append(dict(name='executed_source_snapshots',passed=intact))
                    valid=all(c['passed'] for c in assessed['checks'])
                    if not valid:assessed['status']='failed'
                    assessed['qualification_sha256']=hashlib.sha256(raw).hexdigest()
                    assessed['audit_sources_sha256']={name:hashlib.sha256(data).hexdigest() for name,data in AUDITOR_SOURCES.items()}
                    audit_dir=target/'operator-auditor';audit_dir.mkdir(exist_ok=True)
                    for name,data in AUDITOR_SOURCES.items():(audit_dir/name).write_bytes(data)
                    (target/'operator-audit.json').write_text(json.dumps(assessed,indent=2)+'\n')
                    record.update(audit_status=assessed['status'],status='completed' if assessed['status']=='passed' else 'completed_invalid_science' if assessed['status']=='invalid_science' else 'failed')
            except (OSError,ValueError,KeyError,TypeError,subprocess.TimeoutExpired) as exc:
                try:
                    campaign=json.loads((output/('qualification.json' if record['spec']['kind'] in ('materials_scientist','native_materials','spatial_room') else 'campaign.json')).read_text())
                    error=campaign.get('error') or str(exc)
                except (OSError,ValueError):error=str(exc)
                record.update(status='failed',error=error)
            record['finished_utc']=datetime.now(timezone.utc).isoformat();self._save(record)

    def snapshot(self):
        jobs=[]
        for path in self.base.glob('*.json'):
            try:record=self._load(path.stem)
            except ValueError:continue
            identity=process_identity(record['pid'])
            live=identity is not None and identity['start_ticks']==record.get('start_ticks') and identity['command']==record['command']
            jobs.append(self._public(record,live))
        return dict(enabled=True,jobs=sorted(jobs,key=lambda j:j['created_utc']),
            scope='Local human operator presets. Live status is verified by PID identity; scientific results require independent audit.')
