"""Qualify physically handled published-source science in two native laboratories.

Native Arena owns robot stepping, custody, balance acquisition, guard actuation,
archive and resets. The acquired compression curve/absorbed energy are published
BEAR records. No new deformation, source-aware RL reward, model-selected recovery
or empirical handling fidelity is claimed by this engineering-reference run.
"""
import argparse
import hashlib
import importlib
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import run_owned, watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.gpu_lease import GpuLease
from labenv.adaptive_source_closure_v3 import application_dependencies, native_registry
from labenv.native_control_prerequisites_v1 import capture_control_prerequisites, verify_control_prerequisites
from labenv.native_boundary_lifecycle_v3 import SDK_MODULES, SDK_PATHS, close_application
from labenv.native_recorded_compression_v1 import ARCHIVE, ARCHIVE_SHA256
from labenv.native_recorded_compression_v2 import RecordedCompressionFactory
from labenv.native_measurement_domain_v1 import RecordedCompressionDomain


PLAN = dict(schema_version='native-source-scientific-plan-1', commands=[
    dict(action='weigh'), dict(action='inspect_support'), dict(action='withdraw_support'),
    dict(action='weigh'), dict(action='move_sample', destination='compression'),
    dict(action='retrieve_published_compression'), dict(action='accept_result')])
ENTRY = 'integrations/arena/qualify_native_source_workflow_v1.py'
TEMPLATE = 'reports/native-furnished-workflow-004/manager-room.usdc'


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def worker_command(output):
    return [str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'), '-X', 'faulthandler', '-u',
            str(ROOT/ENTRY), '--worker', '--output', str(Path(output).resolve())]


def verify_admission(output):
    output=Path(output).resolve()
    admission=json.loads((output/'admission.json').read_bytes())
    if (admission.get('schema_version') != 'native-source-workflow-admission-1'
            or admission.get('control_mode') != 'reference'
            or admission.get('num_envs') != 2 or admission.get('episodes_per_world') != 2
            or admission.get('training_reward_enabled') is not False):
        raise ValueError('Exact independently assessed source-workflow admission required')
    for name, digest in {**admission['source_sha256'], **admission['sdk_sha256']}.items():
        path=(ROOT/name).resolve();path.relative_to(ROOT)
        copied=output/('sdk' if name in admission['sdk_sha256'] else 'sources')/name
        if sha(path) != digest or sha(copied) != digest:
            raise ValueError('Original or copied native source/SDK changed: '+name)
    for name, digest in admission['frozen_input_sha256'].items():
        path=(output/name).resolve();path.relative_to(output)
        if sha(path) != digest:
            raise ValueError('Frozen source-workflow input changed: '+name)
    origins=json.loads((output/'input-origin-bindings.json').read_bytes())
    for row in origins['inputs']:
        original=(ROOT/row['original_path']).resolve();original.relative_to(ROOT)
        if sha(original) != row['sha256']:
            raise ValueError('Original source-workflow input changed: '+row['original_path'])
        if row.get('copied_path') and sha(output/row['copied_path']) != row['sha256']:
            raise ValueError('Retained original-input copy changed')
    if origins['archive']['original_path'] != str(ARCHIVE.relative_to(ROOT)) or sha(ARCHIVE) != ARCHIVE_SHA256:
        raise ValueError('Published BEAR archive differs from its declared source')
    verify_control_prerequisites(ROOT, output)
    return admission


def prepare(output, specimens_path, required_qualifications, after_owner_record=None):
    output.mkdir(parents=True, exist_ok=False)
    specimens_path=Path(specimens_path).resolve();specimens_path.relative_to(ROOT)
    specimens=json.loads(specimens_path.read_bytes())
    if len(specimens.get('specimens', [])) != 2:
        raise ValueError('This reference qualification declares exactly two source specimens/worlds')
    factory=RecordedCompressionFactory(specimens)
    domain=RecordedCompressionDomain(specimens, output)
    domain.compile_plan(PLAN)
    if sha(ARCHIVE) != ARCHIVE_SHA256:
        raise ValueError('Published source archive is not the pinned author archive')
    rows=[]
    for original_name, copied_name in (
        (TEMPLATE, 'source-room.usdc'),
        ('reports/native-furnished-workflow-004/network.json', 'source-network.json'),
        ('reports/native-furnished-workflow-004/scene-adjustments.json', 'source-scene-adjustments.json'),
        ('configs/facilities/native-mobile-backend.json', 'backend.json'),
        (str(specimens_path.relative_to(ROOT)), 'specimens.json')):
        original=ROOT/original_name
        (output/copied_name).write_bytes(original.read_bytes())
        rows.append(dict(original_path=original_name, copied_path=copied_name, sha256=sha(original)))
    dependencies=[]
    if after_owner_record is not None:
        original=Path(after_owner_record).resolve();original.relative_to(ROOT/'reports')
        copied='owner-dependency-record.json';(output/copied).write_bytes(original.read_bytes())
        dependencies.append(dict(path=str(original.relative_to(ROOT)),sha256=sha(original),copied_path=copied))
        rows.append(dict(original_path=str(original.relative_to(ROOT)),copied_path=copied,sha256=sha(original)))
    (output/'manager-room.usdc').write_bytes((output/'source-room.usdc').read_bytes())
    network=json.loads((output/'source-network.json').read_bytes())
    network.pop('spatial_architectures', None)
    network['room']['process_limits']=(
        'Two published BEAR specimens in uniform35x30x40mm rigid handling envelopes; '
        'actual mass/inertia/center-of-mass readbacks, native contact weighing/loading/guard/archive. '
        'Compression curve and absorbed energy are historical records, not fresh deformation.')
    write(output/'network.json', network)
    write(output/'plan.json', PLAN)
    write(output/'source-contract-input.json', factory.contract)
    # Retain the selected original author bytes before queue admission. The
    # 589MB archive remains an explicitly external, fully hash-pinned input.
    members=[]
    with zipfile.ZipFile(ARCHIVE) as archive:
        for name in ['parameterspace.csv', *[b['source_member'] for b in factory.contract['bindings']]]:
            raw=archive.read(name);relative=Path('published-inputs')/name
            target=output/relative;target.parent.mkdir(parents=True, exist_ok=True);target.write_bytes(raw)
            members.append(dict(archive_member=name, copied_path=str(relative), sha256=sha(target)))
    write(output/'input-origin-bindings.json', dict(schema_version='native-source-workflow-inputs-1', inputs=rows,
        archive=dict(original_path=str(ARCHIVE.relative_to(ROOT)), sha256=ARCHIVE_SHA256,
                     full_archive_copied=False, selected_original_members=members)))
    prerequisites=capture_control_prerequisites(ROOT, required_qualifications, output)
    hashes={}
    for path in application_dependencies(ROOT, [ENTRY, 'integrations/arena/furnished_source_workflow_v1.py',
        'integrations/arena/native_source_workflow_audit_v1.py', 'labenv/native_measurement_domain_v1.py',
        'labenv/native_recorded_compression_v1.py', 'labenv/balance_evidence_v1.py']):
        name=str(path.relative_to(ROOT));target=output/'sources'/name
        target.parent.mkdir(parents=True, exist_ok=True);target.write_bytes(path.read_bytes());hashes[name]=sha(path)
    sdk={}
    for name in SDK_PATHS:
        target=output/'sdk'/name;target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/name).read_bytes());sdk[name]=sha(ROOT/name)
    frozen={str(path.relative_to(output)):sha(path) for path in output.rglob('*')
        if path.is_file() and not path.is_relative_to(output/'sources') and not path.is_relative_to(output/'sdk')}
    admission=dict(schema_version='native-source-workflow-admission-1', status='source_frozen_pending',
        scope=__doc__, num_envs=2, episodes_per_world=2, control_mode='reference',
        source_sha256=hashes, sdk_sha256=sdk, frozen_input_sha256=frozen,
        source_inventory_scope='Every existing owned application Python source; actual native SDK entrypoints separately pinned',
        native_source_registry=[str(p.relative_to(ROOT)) for p in native_registry(ROOT)],
        configuration_entrypoint='integrations/arena/furnished_source_workflow_v1.py',
        measurement_domain=domain.descriptor, control_prerequisites=prerequisites,
        declared_owner_dependencies=dependencies,
        required_qualification_inputs=[dict(path=str(Path(p).resolve().relative_to(ROOT)),sha256=sha(p))
                                       for p in required_qualifications],
        training_reward_enabled=False, native_source_retrieval_workflow_qualified=False,
        native_elastic_assay_qualified=False, new_material_response=False,
        empirical_fidelity=False, learned_control=False, model_selected_recovery=False)
    write(output/'admission.json', admission)
    verify_admission(output)
    return admission


def run_worker(output):
    execution=dict(status='failed', scope=__doc__, num_envs=2, control_mode='reference',
        physics_started=False, new_material_response=False, native_elastic_assay_qualified=False,
        learned_policy=False, model_selected_recovery=False, empirical_fidelity=False)
    try:
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock') as lease:
            admission=verify_admission(output)
            execution['gpu_lease']=lease.metadata()
            from isaaclab.app import AppLauncher
            launcher=AppLauncher(headless=True);app=launcher.app;env=None
            try:
                from isaaclab_arena.scene.scene import Scene
                from isaaclab_arena.environments.isaaclab_arena_environment import IsaacLabArenaEnvironment
                from isaaclab_arena.environments.arena_env_builder import ArenaEnvBuilder
                from isaaclab_arena.environments.arena_env_builder_cfg import ArenaEnvBuilderCfg
                from isaaclab_arena.evaluation.policy_runner import rollout_policy
                from isaaclab_arena.metrics.metrics_logger import metrics_to_plain_python_types
                from integrations.arena.furnished_source_workflow_v1 import configuration
                from integrations.arena.furnished_workflow_scene_v3 import NativeWorkflowReferencePolicy
                from labenv.native_array_readback_v1 import tensor
                actual_sdk={}
                for name in SDK_MODULES:
                    path=Path(importlib.import_module(name).__file__).resolve();relative=str(path.relative_to(ROOT))
                    digest=sha(path)
                    if admission['sdk_sha256'].get(relative) != digest:
                        raise ValueError('Actual imported native SDK differs from its frozen source: '+name)
                    actual_sdk[name]=dict(path=relative, sha256=digest)
                if {row['path'] for row in actual_sdk.values()} != set(admission['sdk_sha256']):
                    raise ValueError('Actual native SDK inventory differs from admission')
                execution['actual_sdk_sources']=actual_sdk
                specimens=json.loads((output/'specimens.json').read_bytes())
                network=json.loads((output/'network.json').read_bytes())
                plan=json.loads((output/'plan.json').read_bytes())
                factory=RecordedCompressionFactory(specimens)
                if factory.contract != json.loads((output/'source-contract-input.json').read_bytes()):
                    raise ValueError('Source/body contract differs from its frozen input')
                domain=RecordedCompressionDomain(specimens, output)
                task, callback=configuration(output/'manager-room.usdc', network, output, plan,
                    instrument_factory=factory, measurement_domain=domain, interactive=False)
                definition=IsaacLabArenaEnvironment(name='autolab_native_source_workflow_v1',
                    scene=Scene(assets=[]), task=task, env_cfg_callback=callback)
                env=ArenaEnvBuilder(definition,ArenaEnvBuilderCfg(num_envs=2,env_spacing=16.,solve_relations=False)).make_registered()
                base=env.unwrapped;base.render_enabled=False
                def bodies():
                    sample=base.scene['sample']
                    return dict(step=int(base._sim_step_counter),
                        mass_kg=tensor(sample.root_view.get_masses()).reshape(2).cpu().tolist(),
                        inertia_kg_m2=tensor(sample.root_view.get_inertias()).reshape(2,9).cpu().tolist())
                execution.update(physics_started=True, physics_step_start=int(base._sim_step_counter),
                    body_readbacks=dict(before=bodies()), physics_dt_s=float(base.cfg.sim.dt),
                    decimation=int(base.cfg.decimation), reward_terms=list(base.reward_manager.active_terms))
                policy=NativeWorkflowReferencePolicy()
                metrics=metrics_to_plain_python_types(rollout_policy(env,policy,num_steps=None,num_episodes=4))
                base.furnished_workflow.monitor()
                execution['body_readbacks']['after']=bodies()
                execution.update(base.furnished_workflow.report)
                execution.update(status='completed', physics_step_end=int(base._sim_step_counter), num_envs=2,
                    metrics=metrics, environment_class=type(base).__name__, action_terms=base.action_manager.active_terms,
                    manager_room_sha256=sha(output/'manager-room.usdc'), policy_starts=policy.starts, policy_resets=policy.resets,
                    physics_stepper='upstream_ManagerBasedRLEnv.step_only', cached_result_replay_used=False,
                    source_kind='recorded_data', published_compression_retrieval=True,
                    new_physical_material_measurements=0, native_elastic_assay_qualified=False,
                    new_material_response=False, training_reward_enabled=False, learned_policy=False,
                    empirical_fidelity=False, model_selected_recovery=False)
            except BaseException as exc:
                if env is not None and hasattr(env.unwrapped,'furnished_workflow'):
                    execution.update(env.unwrapped.furnished_workflow.report)
                execution.update(status='failed', error=repr(exc))
                raise
            finally:
                if env is not None and hasattr(env.unwrapped,'furnished_workflow'):
                    write(output/'trajectories.json',env.unwrapped.furnished_workflow.frames)
                write(output/'execution.json',execution)
                if env is not None:env.close()
                close_application(app,execution)
    except BaseException as exc:
        if not (output/'execution.json').exists():
            execution.update(status='failed', error=repr(exc));write(output/'execution.json',execution)
        raise


def main():
    watch_parent()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--specimens',type=Path)
    parser.add_argument('--after-owner-record',type=Path)
    parser.add_argument('--required-qualification',type=Path,action='append',default=[])
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    args=parser.parse_args();output=args.output.resolve();output.relative_to(ROOT/'reports')
    if args.worker:
        run_worker(output);return 0
    if args.specimens is None:
        parser.error('--specimens is required for a new qualification')
    prepare(output,args.specimens,args.required_qualification,args.after_owner_record)
    qualification=dict(status='failed',native_source_retrieval_workflow_qualified=False,
        native_elastic_assay_qualified=False,new_material_response=False,scope=__doc__)
    try:
        if args.after_owner_record:
            wait_for_owner(args.after_owner_record,on_observation=lambda row:write(output/'dependency.json',row))
        verify_admission(output)
        worker=run_owned(worker_command(output),output/'worker',cwd=ROOT)
        if (worker.get('status')!='exited' or worker.get('returncode')!=0
                or worker.get('termination_signal') or worker.get('interruption_signal')):
            raise RuntimeError('Native source-workflow worker did not exit cleanly')
        verify_admission(output)
        from integrations.arena.native_source_workflow_audit_v1 import audit
        qualification=audit(output,ROOT)
    except BaseException as exc:
        qualification.update(error=repr(exc));raise
    finally:
        write(output/'qualification.json',qualification)
    print(qualification['status'],len(qualification.get('checks',[])))
    return 0 if qualification.get('native_source_retrieval_workflow_qualified') is True else 1


if __name__=='__main__':raise SystemExit(main())
