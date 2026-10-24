"""Physically gated retrieval of published compression records in a native room.

The robot, released custody, weighing, guard and archive are physical. The
compression curve and author-reported absorbed energy are published-data replay,
not a new test, native deformation, simulated buckling or an elastic prediction.
Recorded mass and source parameters are PRIVATE evaluator/binding inputs and
must never be copied wholesale into scientific-agent observations.
"""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import re
import zipfile

from .native_specimens import DIMENSIONS_M,cuboid_inertia,validate_specimens,verify_dynamics_readback
from .room_instrument_runtime import RoomSpatialInstrument
from scripts.recorded_materials import RecordedCompression,ARCHIVE_SHA256,PARAMETERS_SHA256,ROOT

MEASUREMENT_KIND='bear-recorded-specific-absorption'
RESULT_SCHEMA='native-recorded-compression-observation-1'
ARCHIVE=ROOT/'.cache/datasets/CrossedBarrel.zip'


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x')as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')
    return dict(path=str(path.resolve()),sha256=sha(path))


def relative_artifact(path,root):
    path=Path(path).resolve();root=Path(root).resolve();relative=path.relative_to(root)
    return dict(path=str(relative),sha256=sha(path))


def bound_artifact(value,root):
    if not isinstance(value,dict)or set(value)!={'path','sha256'}or not isinstance(value.get('path'),str):
        raise ValueError('Typed relative source artifact required')
    name=Path(value['path'])
    if name.is_absolute()or '..'in name.parts:raise ValueError('Source artifact must stay inside its actual report root')
    path=(Path(root).resolve()/name).resolve();path.relative_to(Path(root).resolve())
    if not path.is_file()or sha(path)!=value['sha256']:raise ValueError('Recorded source artifact bytes changed')
    return path


def source_specimen_contract(specimens):
    """PRIVATE exact source identity/mass and uniform rigid-envelope inertia."""
    if not isinstance(specimens,dict)or not isinstance(specimens.get('specimens'),list):
        raise ValueError('Explicit native-specimens-1 input required')
    rows=specimens['specimens'];validate_specimens(specimens,len(rows))
    if not 1<=len(rows)<=16 or any('compression'not in row for row in rows):
        raise ValueError('Every native source specimen requires its exact published identity')
    bindings=[]
    for world,row in enumerate(rows):
        source=RecordedCompression(**row['compression'])
        if (not math.isclose(row['mass_kg'],source.mass_kg,rel_tol=1e-12,abs_tol=1e-12)
                or source.hashes['parameters_sha256']!=PARAMETERS_SHA256
                or not math.isfinite(float(source.parameters['toughness'])) or float(source.parameters['toughness'])<0):
            raise ValueError('Native specimen mass/record differs from the pinned published specimen')
        bindings.append(dict(world=world,id=row['id'],compression_source=deepcopy(row['compression']),
            source_member=source.member,recorded_mass_kg=source.mass_kg,source_sha256=deepcopy(source.hashes)))
    return dict(schema_version='native-recorded-specimen-contract-1',measurement_kind=MEASUREMENT_KIND,
        native_specimens=deepcopy(specimens),masses_kg=[row['recorded_mass_kg']for row in bindings],
        inertias_kg_m2=[cuboid_inertia(row['recorded_mass_kg'])for row in bindings],
        handling_dimensions_m=list(DIMENSIONS_M),handling_geometry='Uniform rigid cuboid envelope; not reconstructed crossed-barrel mechanics',
        bindings=bindings,archive_sha256=ARCHIVE_SHA256,private_evaluator_input=True,
        physical_properties_provisioned=False,native_elastic_assay_qualified=False)


def validate_parameters(parameters,contract):
    expected={'specimen_id','world','epoch','native_job_id','compression_source','actual_body_mass_kg','handling_dimensions_m'}
    if not isinstance(parameters,dict)or set(parameters)!=expected:raise ValueError('Exact native source-job parameters required')
    world=parameters['world'];epoch=parameters['epoch']
    if type(world)is not int or not 0<=world<len(contract['bindings'])or type(epoch)is not int or epoch<0:
        raise ValueError('Own world and reset epoch required')
    binding=contract['bindings'][world];mass=parameters['actual_body_mass_kg'];dims=parameters['handling_dimensions_m']
    if (parameters['specimen_id']!=binding['id'] or parameters['compression_source']!=binding['compression_source']
            or not isinstance(parameters['native_job_id'],str)
            or re.fullmatch(f'world-{world}-epoch-{epoch}-job-[1-9][0-9]*',parameters['native_job_id'])is None
            or type(mass)not in(int,float)or not math.isfinite(mass)
            or not math.isclose(mass,binding['recorded_mass_kg'],rel_tol=1e-5,abs_tol=1e-9)
            or not isinstance(dims,list)or len(dims)!=3
            or any(type(v)not in(int,float)or not math.isfinite(v)or not math.isclose(v,target,rel_tol=1e-6,abs_tol=1e-9)for v,target in zip(dims,DIMENSIONS_M))):
        raise ValueError('Native source job changed specimen/source/mass/envelope/world/epoch identity')
    return binding


def retrieve_recorded_batch(parameters,contract,output,*,artifact_root=None):
    """Fresh source-file reads and retained source bytes; no new measurement."""
    if not isinstance(parameters,list)or not 1<=len(parameters)<=len(contract['bindings']):
        raise ValueError('Bounded own-world source retrieval batch required')
    bindings=[validate_parameters(row,contract)for row in parameters]
    if len({row['world']for row in parameters})!=len(parameters):raise ValueError('One source retrieval per world per native batch')
    out=Path(output).resolve();out.mkdir(parents=True,exist_ok=False);results=[]
    artifact_root=out if artifact_root is None else Path(artifact_root).resolve();out.relative_to(artifact_root)
    for index,(job,binding)in enumerate(zip(parameters,bindings)):
        folder=out/f'job-{index}';folder.mkdir()
        source=RecordedCompression(**binding['compression_source'])
        if (source.member!=binding['source_member'] or source.hashes!=binding['source_sha256']
                or source.mass_kg!=binding['recorded_mass_kg']):raise ValueError('Pinned source changed between contract and retrieval')
        record=source.result(job['specimen_id'],job['native_job_id'])
        if (record.get('provenance')!='recorded_data'or record.get('sample_id')!=job['specimen_id']
                or record.get('job_id')!=job['native_job_id']):raise ValueError('Published provider returned a different identity/domain')
        write_json(folder/'source-result.json',record);source_artifact=relative_artifact(folder/'source-result.json',artifact_root)
        with zipfile.ZipFile(ARCHIVE)as archive:
            raw_curve=archive.read(source.member);raw_parameters=archive.read('parameterspace.csv')
        if (hashlib.sha256(raw_curve).hexdigest()!=source.hashes['curve_sha256']
                or hashlib.sha256(raw_parameters).hexdigest()!=source.hashes['parameters_sha256']):
            raise ValueError('Retained raw published members differ from the acquired provider record')
        curve=folder/'published-curve.csv';curve.write_bytes(raw_curve)
        table=folder/'published-parameters.csv';table.write_bytes(raw_parameters)
        result=dict(schema_version=RESULT_SCHEMA,measurement_kind=MEASUREMENT_KIND,source_kind='recorded_data',
            specimen_id=job['specimen_id'],world=job['world'],epoch=job['epoch'],job_id=job['native_job_id'],
            author_reported_energy_J=record['author_reported_toughness_J'],provider=record['provider'],source=record['source'],doi=record['doi'],
            source_record=record['record'],source_result_artifact=source_artifact,
            curve_artifact=dict(**relative_artifact(curve,artifact_root),raw_columns=['time_s','machine_displacement_mm','force_kN'],
                si_columns=['time_s','machine_displacement_m','force_N'],raw_units=['s','mm','kN']),
            source_parameters_artifact=relative_artifact(table,artifact_root),source_sha256=deepcopy(source.hashes),
            archive_sha256=ARCHIVE_SHA256,curve_rows=record['curve_rows'],recorded_curve_diagnostics=deepcopy(source.diagnostics),
            recorded_mass_kg=source.mass_kg,private_source_parameters=deepcopy(source.parameters),
            validity='Published author-reported energy and actual recorded curve, retrieved after physical native loading. No new material measurement or native constitutive simulation.',
            geometry_role='rigid_handling_proxy',native_elastic_assay_qualified=False,
            acquisition_parameters=deepcopy(job))
        write_json(folder/'observation.json',result);results.append(result)
    write_json(out/'batch.json',dict(schema_version='native-recorded-compression-batch-1',measurement_kind=MEASUREMENT_KIND,
        source_kind='recorded_data',inputs=parameters,results=results,new_physical_material_measurements=0,
        native_elastic_assay_qualified=False,scope=__doc__))
    return results


def verify_observation(observation,*,specimen,world,epoch,job_id,output):
    """Read-only typed source/lineage check, separate from physical validity.

    This private check never certifies acquired balance accuracy, native motion,
    custody, safety or a simulated constitutive material response.
    """
    if (not isinstance(observation,dict)or observation.get('schema_version')!=RESULT_SCHEMA
            or observation.get('measurement_kind')!=MEASUREMENT_KIND or observation.get('source_kind')!='recorded_data'
            or any(key in observation for key in('elastic_strain_energy_J','within_declared_domain'))
            or type(world)is not int or not 0<=world<16 or type(epoch)is not int or epoch<0
            or not isinstance(job_id,str)or re.fullmatch(f'world-{world}-epoch-{epoch}-job-[1-9][0-9]*',job_id)is None):
        raise ValueError('Typed source-backed own-world observation required')
    contract=source_specimen_contract(dict(schema_version='native-specimens-1',specimens=[specimen]));binding=contract['bindings'][0]
    job=observation.get('acquisition_parameters',{})
    local_contract=dict(bindings=[binding for _ in range(world+1)])
    validate_parameters(job,local_contract)
    if (observation.get('world')!=world or observation.get('epoch')!=epoch or observation.get('job_id')!=job_id
            or observation.get('specimen_id')!=specimen['id']or job.get('world')!=world or job.get('epoch')!=epoch
            or job.get('native_job_id')!=job_id or observation.get('native_elastic_assay_qualified')is not False):
        raise ValueError('Recorded observation world/epoch/specimen/job lineage changed')
    source=RecordedCompression(**specimen['compression']);expected=source.result(specimen['id'],job_id)
    source_path=bound_artifact(observation['source_result_artifact'],output)
    actual=json.loads(source_path.read_bytes(),parse_constant=lambda value:(_ for _ in()).throw(ValueError('Nonfinite recorded JSON:'+value)))
    if actual!=json.loads(json.dumps(expected,allow_nan=False)):
        raise ValueError('Retained complete provider record differs from the pinned author data')
    curve=observation['curve_artifact'];curve_path=bound_artifact({k:curve[k]for k in('path','sha256')},output)
    table_path=bound_artifact(observation['source_parameters_artifact'],output)
    if (sha(curve_path)!=source.hashes['curve_sha256']or sha(table_path)!=source.hashes['parameters_sha256']
            or curve.get('raw_columns')!=['time_s','machine_displacement_mm','force_kN']
            or curve.get('si_columns')!=['time_s','machine_displacement_m','force_N']or curve.get('raw_units')!=['s','mm','kN']
            or observation.get('author_reported_energy_J')!=expected['author_reported_toughness_J']
            or observation.get('recorded_mass_kg')!=source.mass_kg or observation.get('private_source_parameters')!=source.parameters
            or observation.get('provider')!=expected['provider']or observation.get('source')!=expected['source']
            or observation.get('doi')!=expected['doi']or observation.get('source_record')!=source.member
            or observation.get('source_sha256')!=source.hashes or observation.get('archive_sha256')!=ARCHIVE_SHA256
            or observation.get('curve_rows')!=len(source.curve)or observation.get('geometry_role')!='rigid_handling_proxy'):
        raise ValueError('Recorded curve, energy, mass, units or source identity changed')
    return dict(source_binding_verified=True,measurement_kind=MEASUREMENT_KIND,source_kind='recorded_data',
        specimen_id=specimen['id'],world=world,epoch=epoch,job_id=job_id,
        source_result_artifact=deepcopy(observation['source_result_artifact']),curve_artifact=deepcopy(curve),
        source_parameters_artifact=deepcopy(observation['source_parameters_artifact']),
        scope='Pinned source/typed acquisition lineage only; does not certify actual balance accuracy, native motion/custody/safety or material simulation')


class RecordedCompressionFactory:
    def __init__(self,specimens):self.contract=source_specimen_contract(specimens)
    def __call__(self,**context):return NativeRecordedCompressionInstrument(contract=self.contract,**context)


class NativeRecordedCompressionInstrument(RoomSpatialInstrument):
    """Reuse only generic physical guard actuation and phase-display mechanics."""
    def __init__(self,*,contract,network,scene,sim,sample,origins,report,output,event):
        import torch
        self.torch=torch;self.contract=deepcopy(contract);self.network=network;self.scene=scene;self.sim=sim
        self.sample=sample;self.origins=origins;self.report=report;self.output=Path(output);self.event=event
        self.config=network['spatial_instrument'];self.guard_config=network['compression_guard'];self.device=sim.device
        self.crosshead=scene['compression_crosshead'];self.guard=scene['compression_guard'];self.display_states={}
        self.reset_poses={id(asset):asset.data.root_pose_w.torch.clone()for asset in(self.crosshead,self.guard)}
        self.render_requests=[];self.meshes={}
        if len(origins)!=len(self.contract['bindings']):raise ValueError('One exact source specimen per native world required')
        report['recorded_source_instrument_scope']=__doc__;report['recorded_specimen_contract']=deepcopy(contract)
        report['recorded_instrument_readbacks']=[]
        report['specimens']=deepcopy(contract['native_specimens'])
        self._verify_properties('construction')
        write_json(self.output/'recorded-source-contract.json',self.contract)
        for world in range(len(origins)):self.reset(world)

    def _verify_properties(self,stage):
        masses=self.sample.root_view.get_masses().numpy().reshape(len(self.origins)).tolist()
        inertias=self.sample.root_view.get_inertias().numpy().reshape(len(self.origins),9).tolist()
        verify_dynamics_readback(masses,inertias,self.contract['masses_kg'],self.contract['inertias_kg_m2'])
        self.report.setdefault('recorded_specimen_property_readbacks',[]).append(dict(stage=stage,step=self.report['steps'],
            actual_body_mass_kg=masses,actual_body_inertia_kg_m2=inertias,expected_body_mass_kg=self.contract['masses_kg'],
            expected_body_inertia_kg_m2=self.contract['inertias_kg_m2'],scope='Actual SDK values; physical contact weighing remains a separate observation'))
        return masses

    def _display(self,i,phase,frame=None):
        # Generic phase only: no published force/displacement is represented as
        # a native force, specimen strain or simulated deformed geometry.
        super()._display(i,phase,None)

    def reset(self,i):
        self._verify_properties(f'reset-world-{i}')
        for asset in(self.crosshead,self.guard):
            asset.write_root_pose_to_sim_index(root_pose=self.reset_poses[id(asset)][i:i+1,:7].clone(),env_ids=[i])
        self._display(i,'setup')

    def _readback(self,i,epoch,phase,job_id=None):
        def pose(asset):
            value=asset.data.root_pose_w.torch[i].clone();value[:3]-=self.origins[i];return value.cpu().tolist()
        row=dict(world=i,epoch=epoch,step=self.report['steps'],phase=phase,job_id=job_id,
            guard_pose_m_xyzw=pose(self.guard),crosshead_pose_m_xyzw=pose(self.crosshead),
            scope='Actual native PhysX kinematic actuator readback. No source curve is applied as native deformation.')
        path=self.output/'recorded-instrument-readbacks'/f'world-{i}-epoch-{epoch}-step-{self.report["steps"]}-{phase}.json'
        write_json(path,row);artifact=relative_artifact(path,self.output)
        self.report['recorded_instrument_readbacks'].append(dict(**row,artifact=artifact));return row

    def handle(self,i,state,command,*,sample_position,hand_position,contacts,jobs,epoch):
        if command!={'kind':'assay','recorded_compression':True}:return 'refused','recorded_compression_command_required'
        cfg=self.config;station=next(s for s in self.network['stations']if s['id']==cfg['station'])
        def loading():
            return dict(position_error_m=math.dist(sample_position.tolist(),station['sample_position_m']),
                finger_contact_N=float(self.torch.linalg.vector_norm(contacts[:2])),pad_contact_N=float(self.torch.linalg.vector_norm(contacts[5])),
                robot_clear=bool(float(hand_position[0])<station['sample_position_m'][0]-.2))
        def loaded(value):
            return state.get('loaded_station')==cfg['station']and value['position_error_m']<=.01 and value['finger_contact_N']<=.001 and value['pad_contact_N']>=.005 and value['robot_clear']
        if 'recorded_cycle'not in state:
            observed=loading()
            if not loaded(observed):
                self.event(i,outcome='recorded_loading_refused',**observed);return 'refused','released_loading_and_robot_clearance_required'
            masses=self._verify_properties('recorded-loading')
            scale=self.sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample').GetAttribute('xformOp:scale').Get()
            native_job=f'world-{i}-epoch-{epoch}-job-{jobs.sequence[i]+1}'
            parameters=dict(specimen_id=self.contract['bindings'][i]['id'],world=i,epoch=epoch,native_job_id=native_job,
                compression_source=deepcopy(self.contract['bindings'][i]['compression_source']),actual_body_mass_kg=masses[i],handling_dimensions_m=[float(v)for v in scale])
            validate_parameters(parameters,self.contract)
            if jobs.epochs[i]!=epoch:raise RuntimeError('Source retrieval epoch differs from actual native job manager')
            state['assay']=None;state['recorded_cycle']=dict(phase='close_guard',parameters=parameters)
            self._display(i,'setup');self.event(i,outcome='recorded_loading_observation',station=cfg['station'],sample_position_m=sample_position.tolist(),**observed)
        cycle=state['recorded_cycle'];phase=cycle['phase']
        if phase=='close_guard':
            if self._actuate(cycle,'close_guard',self.guard,i,self.guard_config['closed_z_m'],480):cycle['phase']='verify_guard'
        elif phase=='verify_guard':
            readback=self._readback(i,epoch,'guard_closed')
            if abs(readback['guard_pose_m_xyzw'][2]-self.guard_config['closed_z_m'])>.001:raise RuntimeError('Source retrieval requires actually closed guard')
            if abs(readback['crosshead_pose_m_xyzw'][2]-cfg['open_crosshead_z_m'])>.001:
                raise RuntimeError('Recorded-source retrieval must keep the native compression crosshead safely retracted')
            if not loaded(loading()):raise RuntimeError('Released physical loading lost before source retrieval')
            job=jobs.submit(i,cycle['parameters'],self.report['steps'])
            if job!=cycle['parameters']['native_job_id']:raise RuntimeError('Source retrieval actual own-world job identity changed')
            cycle.update(phase='wait',job_id=job);state['assay_job_id']=job
            self.report['worlds'][i].setdefault('instrument_job_ids',[]).append(job)
            self.event(i,outcome='recorded_guard_closed',**{k:v for k,v in readback.items()if k not in('world','epoch','step')})
            self.event(i,outcome='assay_submitted',job_id=job,parameters=cycle['parameters'],measurement_kind=MEASUREMENT_KIND,source_kind='recorded_data')
            self._display(i,'testing')
        elif phase=='wait':
            result=jobs.result(i,cycle['job_id'])
            if result is not None:
                if (result.get('schema_version')!=RESULT_SCHEMA or result.get('acquisition_parameters')!=cycle['parameters']
                        or result.get('job_id')!=cycle['job_id']or result.get('world')!=i or result.get('epoch')!=epoch
                        or result.get('source_kind')!='recorded_data'or result.get('measurement_kind')!=MEASUREMENT_KIND):
                    raise RuntimeError('Own-world source retrieval result binding failed')
                verify_observation(result,specimen=self.contract['native_specimens']['specimens'][i],
                    world=i,epoch=epoch,job_id=cycle['job_id'],output=self.output)
                if not loaded(loading()):raise RuntimeError('Physical source-cassette custody lost during retrieval')
                cycle.update(phase='open_guard',result=result)
                self.event(i,outcome='recorded_source_result_observed',job_id=cycle['job_id'],source_result_artifact=result['source_result_artifact'],
                    source_kind='recorded_data',native_deformation_simulated=False)
        elif phase=='open_guard':
            if self._actuate(cycle,'open_guard',self.guard,i,self.guard_config['open_z_m'],480):cycle['phase']='verify_open'
        elif phase=='verify_open':
            readback=self._readback(i,epoch,'guard_open',cycle['job_id'])
            if abs(readback['guard_pose_m_xyzw'][2]-self.guard_config['open_z_m'])>.001:raise RuntimeError('Source retrieval guard did not actually reopen')
            if not loaded(loading()):raise RuntimeError('Physical source-cassette custody lost while reopening the guard')
            state['assay']=deepcopy(cycle['result']);self._display(i,'complete')
            self.event(i,outcome='recorded_guard_opened',**{k:v for k,v in readback.items()if k not in('world','epoch','step')})
            self.event(i,outcome='assay',job_id=cycle['job_id'],result=state['assay'])
            del state['recorded_cycle'];return 'completed',None
        return 'pending',None

    def solve(self,parameters,batch_index):
        return retrieve_recorded_batch(parameters,self.contract,self.output/'recorded-batches'/f'batch-{batch_index:03d}',artifact_root=self.output)
