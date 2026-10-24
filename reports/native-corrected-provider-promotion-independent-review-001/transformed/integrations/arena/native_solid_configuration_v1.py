"""REPORTS-ONLY deferred native Arena configuration for an async CPU instrument.

Importing this module does not load Isaac/Torch/Newton. Actual construction and
all setters are only inside make_configuration/provision_native_readbacks,
which require a future qualified native runner under its ordinary GPU lease.
This candidate has not run the SDK or physically qualified a laboratory.
"""
import hashlib
import json
from pathlib import Path
import re
import sys


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[2]))

from labenv.cpu_contact_contract_v1 import Artifact, DOMAIN, require
from labenv.stored_elastic_room_contract_v1 import solid_handling_intent, verify_native_properties
from integrations.arena.native_solid_port_v1 import NativeSolidPort, retain_json


ROOM_PHYSICS_DT_S = 1 / 120.
ROOM_DECIMATION = 8


def room_output_paths(root, output):
    """An existing native report directory and a distinct NEW CPU jobs child.

    The root runner owns creation/admission of the room report. Jobs requires a
    repository-relative fresh directory; native readbacks/reporting must never
    be handed to the jobs constructor as though that existing root were new.
    This helper does not create or change any directory.
    """
    root = Path(root).resolve()
    raw = Path(output)
    room = (raw if raw.is_absolute() else root / raw).resolve()
    boundary = root / 'reports'
    require(room != boundary and room.is_relative_to(boundary) and room.is_dir(),
            'Existing repository-confined native reports directory required')
    jobs = room / 'cpu-jobs'
    require(not jobs.exists() and not jobs.is_symlink(),
            'CPU jobs namespace already exists; never reuse or overwrite an attempt')
    return room, jobs.relative_to(root).as_posix()


def compose_native_room_configuration(cfg, base_configure, *, action, observations, rewards):
    """Explicitly compose the NEW room clock after the immutable legacy base.

    scene_v3 sets1/240. This separate room contract deliberately uses1/120 with
    decimation8 for512x saved-state display. Legacy controller success is not
    inherited across that changed physical timestep. CPU solver dt is unchanged.
    """
    cfg = base_configure(cfg)
    cfg.sim.dt = ROOM_PHYSICS_DT_S
    cfg.decimation = ROOM_DECIMATION
    cfg.actions.laboratory = action
    cfg.observations = observations
    cfg.rewards = rewards
    return cfg


def provision_native_readbacks(env, output):
    """Actual native zero-step property provision/readback; no fabricated geometry.

    This function is intentionally callable before a provider ProfileRegistry
    exists: its independently qualified output must precede profile assembly.
    There is no automatic invocation during module import or pure tests.
    """
    from pxr import UsdGeom
    from labenv.native_dynamics import provision
    from labenv.native_array_readback_v1 import tensor
    require(float(UsdGeom.GetStageMetersPerUnit(env.sim.stage))==1., 'Meter-authored native stage required')
    require(tuple(float(v) for v in env.cfg.sim.gravity)==(0.,0.,-9.81), 'Native gravity differs from declared handling')
    intent=solid_handling_intent();inertia=[v for row in intent['expected_float32_rigid_inertia_kg_m2'] for v in row]
    metadata=provision(env.scene['sample'],[intent['intended_mass_kg']]*env.num_envs,[inertia]*env.num_envs,env.device,output)
    sample=env.scene['sample'];masses=tensor(sample.root_view.get_masses()).reshape(env.num_envs).cpu().tolist()
    inertias=tensor(sample.root_view.get_inertias()).reshape(env.num_envs,9).cpu().tolist()
    coms=tensor(sample.root_view.get_coms()).reshape(env.num_envs,7).cpu().tolist()
    rows=[]
    for world in range(env.num_envs):
        prim=env.sim.stage.GetPrimAtPath(f'/World/envs/env_{world}/Cell/PickSample')
        require(prim.IsA(UsdGeom.Cube) and float(UsdGeom.Cube(prim).GetSizeAttr().Get())==1., 'Declared unit-cube proxy required')
        dimensions=[float(v) for v in prim.GetAttribute('xformOp:scale').Get()]
        row=verify_native_properties(masses[world],inertias[world],coms[world],dimensions)
        rows.append(dict(world=world,**row))
    return {'schema_version':'native-solid-zero-step-property-readbacks-candidate-1','worlds':rows,
        'physics_step_at_readback':int(env._sim_step_counter),'intended_properties':intent,
        'provisioning':metadata,'observed_SDK_root_view_properties':True,
        'no_assay_or_handling_execution_qualified':True,'native_room_qualified':False}


def actual_geometry_contract(readback, *, world, cpu_model, cpu_model_artifact, native_readback_artifact):
    """Pure projection of ACTUAL readback; cannot certify its source/ownership.

    Required upstream independent native zero-step qualification is deliberately
    separate. Expected analytic box values are never relabelled actual here.
    """
    require(readback['schema_version']=='native-solid-zero-step-property-readbacks-candidate-1'
            and readback['observed_SDK_root_view_properties'] is True,'Actual typed root-view receipt required')
    matches=[row for row in readback['worlds'] if row['world']==world];require(len(matches)==1,'Actual native world required')
    row=matches[0]
    require(cpu_model_artifact.get('sha256')== '4e8207a5432c9707097ca07df7a39a9c8c1cf5ee663ef074d97419b93bbba4e1',
            'Exact independent144 model required')
    rest=cpu_model['rest_positions_m'];mass=cpu_model['particle_mass']
    require(len(rest)==len(mass)==216 and len(cpu_model['tetrahedra'])==625,'Exact CPU construction domain')
    total=sum(float(v) for v in mass)
    cpu_com=[sum(float(mass[k])*float(rest[k][j]) for k in range(216))/total for j in range(3)]
    result={name:row[name] for name in ('actual_body_mass_kg','actual_dimensions_m','actual_COM_m','actual_rigid_inertia_kg_m2','actual_principal_axes_pose_xyzw')}
    result.update(schema_version='native-solid-geometry-binding-candidate-1',dimensions_m=list(DOMAIN['dimensions_m']),
        particle_count=216,tetrahedron_count=625,CPU_fixture_COM_m=cpu_com,
        CPU_fixture_frame_to_rigid_body_translation_m=[-v for v in cpu_com],
        frame_scope='CPU fixture rest points have z approximately0.0003..0.0403; rigid box COM is body-local0; no equality of coordinate origins',
        actual_native_body_COM_frame='PhysX body-local COM and principal axes',
        CPU_constructor_model=cpu_model_artifact,actual_native_readback=native_readback_artifact,
        continuum_nodal_inertia_scope='distinct; no exact dynamic correspondence claim',
        dynamic_inertia_correspondence_qualified=False,CPU_gravity_m_s2=[0.,0.,0.],native_handling_gravity_m_s2=[0.,0.,-9.81],
        CPU_native_two_way_coupling=False,geometry_readback_source_independently_qualified=False,
        scope='Projection only; independent zero-step native ownership/SDK/source qualification required before profile assembly')
    return result



def verify_provider_package(registry, provider_package_binding):
    package=Artifact.parse(provider_package_binding);payload=package.json(registry.root)
    require(payload['schema_version']=='native-cpu-contact-provider-package-candidate-1'
            and type(payload['source_sha256']) is dict and payload['source_sha256'], 'Typed provider source package binding required')
    required={'labenv.cpu_contact_contract_v1','labenv.owned_cpu_contact_jobs_v1','labenv.room_cpu_contact_adapter_v1'}
    require(set(payload['public_modules'])==required,'Explicit public provider API dependency names required')
    for path,sha in payload['source_sha256'].items(): Artifact(path,sha).read(registry.root)
    for name in required:
        module=sys.modules.get(name)
        require(module is not None and getattr(module,'__file__',None),'Actual imported provider module required:'+name)
        actual=Path(module.__file__).resolve();relative=actual.relative_to(registry.root).as_posix()
        require(payload['source_sha256'].get(relative)==hashlib.sha256(actual.read_bytes()).hexdigest(),
                'Imported provider source is not the explicitly bound package:'+name)
    return package


def make_configuration(template, network, output, plan, *, registry, specimen_ids,
                       native_session_id, backend, provider_package_binding):
    """Build native Task/configuration; no run, step, service or worker launch.

    Native runtime imports happen here, so even this call belongs inside the
    reviewed future native entrypoint. Actual fresh CPU work starts only when
    the physically loaded assay reaches jobs.submit/dispatch.
    """
    room_output, jobs_output = room_output_paths(registry.root, output)
    output = str(room_output)
    import torch
    from isaaclab.managers import ActionTerm, ActionTermCfg, ObservationTermCfg, ObservationGroupCfg, TerminationTermCfg
    from isaaclab.utils import configclass
    from isaaclab_arena.tasks.task_base import TaskBase
    from isaaclab_arena.tasks.task_termination_cfg import TaskTerminationCfg
    from isaaclab_arena.progress_tracking.completion_criteria import CompletionCriteria
    from integrations.arena.furnished_workflow_scene_v3 import configuration as geometry_configuration, validate_native_scene
    from labenv.native_array_readback_v1 import tensor
    from labenv.owned_cpu_contact_jobs_v1 import FreshOwnedContactJobs
    from labenv.room_cpu_contact_adapter_v1 import CPUContactInstrumentFactory
    from integrations.arena.native_async_scientific_core_v1 import make_native_workflow_type
    from labenv.stored_elastic_room_contract_v1 import StoredElasticEnergyDomain
    require(re.fullmatch(r'[a-f0-9]{32}',native_session_id) is not None,'Admission-bound UUID session required')
    require(not registry.fixture,'Actual native configuration refuses fixture registry')
    # Explicit package source manifest, including provider002 rather than
    # silently substituting frozen001 after review. No unknown dependency path.
    package=verify_provider_package(registry,provider_package_binding)
    domain=StoredElasticEnergyDomain(registry,specimen_ids,output);domain.compile_plan(plan)
    base_task,base_configure=geometry_configuration(template,network,output,plan)
    Workflow=make_native_workflow_type()

    class SolidAction(ActionTerm):
        def __init__(self,cfg,env):
            super().__init__(cfg,env)
            require(len(specimen_ids)==env.num_envs and tuple(env.cfg.sim.gravity)==(0.,0.,-9.81)
                    and env.cfg.decimation==ROOM_DECIMATION and abs(float(env.cfg.sim.dt)-ROOM_PHYSICS_DT_S)<1e-15,'Native world/gravity/clock mismatch')
            self._raw=torch.zeros((env.num_envs,1),device=env.device);self._processed=self._raw.clone();self.pending=False
            registration=validate_native_scene(env,network)
            properties=provision_native_readbacks(env,output)
            for row in properties['worlds']:
                require(row['actual_COM_m']==registry.geometry_payload['actual_COM_m']
                        and row['actual_rigid_inertia_kg_m2']==registry.geometry_payload['actual_rigid_inertia_kg_m2'],
                        'Actual native dynamics differ from independently frozen zero-step profile geometry')
            jobs=FreshOwnedContactJobs(env.num_envs,registry,backend,jobs_output,native_session_id=native_session_id)
            def port_factory(**kwargs): return NativeSolidPort(registry=registry,specimen_ids=specimen_ids,**kwargs)
            ordinary_factory=CPUContactInstrumentFactory(registry,jobs,port_factory)
            def factory(**kwargs):
                adapter=ordinary_factory(**kwargs);adapter.meshes=adapter.port.meshes
                return adapter
            def jobs_factory(n,session):
                require(n==env.num_envs and session==native_session_id,'Native jobs/session mismatch')
                return jobs
            env.furnished_workflow=Workflow(env,network,output,plan,instrument_factory=factory,measurement_domain=domain,
                jobs_factory=jobs_factory,native_session_id=native_session_id)
            env.furnished_workflow.report.update(native_scene_registration=registration,native_solid_properties=properties,
                provider_package_binding=package.as_dict(),training_reward_enabled=False,
                scientific_control='Predeclared engineering-reference plan, not a model/RL-selected recovery',
                actual_native_execution_qualified=False)
        @property
        def action_dim(self): return 1
        @property
        def raw_actions(self): return self._raw
        @property
        def processed_actions(self): return self._processed
        def process_actions(self,actions):
            require(actions.shape==self._raw.shape and bool(torch.isfinite(actions).all())
                    and bool(((actions==0)|(actions==1)).all()),'Reference action0idle/1start only')
            self._raw[:]=actions;self._processed[:]=actions;self.pending=True
        def apply_actions(self):
            if self.pending:
                for world,row in enumerate(self._processed.cpu().tolist()):
                    if row[0]==1: self._env.furnished_workflow.start(world)
                self.pending=False
            self._env.furnished_workflow.apply()
        def reset(self,env_ids=None):
            ids=slice(None) if env_ids is None else env_ids
            self._raw[ids]=0;self._processed[ids]=0

    @configclass
    class SolidActionCfg(ActionTermCfg):
        class_type:type=SolidAction
        asset_name:str='robot'
    def observations(env):
        # Acquired J + acquired balance kg only. True8g and raw artifact paths
        # remain evaluator-private even though this first driver is reference.
        rows=[]
        for s in env.furnished_workflow.states:
            a=domain.public_projection(s.get('assay')) if s.get('assay') is not None else None
            rows.append([float(s['ready']),float(s['running']),float(s['done']),
                float((s.get('mass') or {}).get('kg',0.)),float(a['energy_J'] if a else 0.)])
        return torch.tensor(rows,device=env.device,dtype=torch.float32)
    @configclass
    class Group(ObservationGroupCfg):
        workflow=ObservationTermCfg(func=observations)
        concatenate_terms:bool=False
        enable_corruption:bool=False
    @configclass
    class Observations:
        policy:Group=Group()
    @configclass
    class NoRewards: pass
    def success(env): return torch.tensor([s.get('done',False) and s.get('scientific_valid',False) for s in env.furnished_workflow.states],device=env.device)
    def failure(env): return torch.tensor([s.get('done',False) and not s.get('scientific_valid',False) for s in env.furnished_workflow.states],device=env.device)
    class SolidTask(TaskBase):
        def __init__(self): super().__init__(episode_length_s=1800.,task_description='Physically deliver, diagnose and weigh a solid coupon; acquire a fresh synthetic CPU stored-elastic measurement; archive it. Split instrument/world clocks and no empirical material claim.')
        def get_scene_cfg(self): return base_task.get_scene_cfg()
        def get_events_cfg(self): return base_task.get_events_cfg()
        def get_termination_cfg(self): return TaskTerminationCfg(timeout_s=1800.,success=[CompletionCriteria(name='archived_consistent_synthetic_measurement',predicate_sequence=[success])],failures={'invalid_science':TerminationTermCfg(func=failure)})
        def get_metrics(self): return base_task.get_metrics()
        def get_mimic_env_cfg(self,arm_mode): return None
    def configure(cfg):
        return compose_native_room_configuration(cfg, base_configure, action=SolidActionCfg(),
            observations=Observations(), rewards=NoRewards())
    return SolidTask(),configure


def request_provider_shutdown(env):
    """Invalidate/drain ownership; runner must poll, never discard live workers."""
    env.furnished_workflow.jobs.request_shutdown()


def poll_provider_shutdown(env):
    """No physics step, no solver callback and no wait/signal in this function."""
    jobs=env.furnished_workflow.jobs;jobs.dispatch(int(env.furnished_workflow.report['steps']))
    if jobs.active_owned_work: return False
    jobs.close_after_drain();return True
