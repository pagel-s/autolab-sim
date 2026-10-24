"""Run one local scientific actor in one physically handled source-data laboratory.

Requires the independently rederived terminal reference-source qualification.
Every scientific request is selected by the actual model. Historical compression
records remain distinct from native contact weighing and fresh material physics.
No model-selected recovery, empirical fidelity or benefit is presumed.
"""
import argparse
from copy import deepcopy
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
from labenv.native_boundary_lifecycle_v3 import SDK_MODULES, SDK_PATHS, close_application
from labenv.native_control_prerequisites_v1 import capture_control_prerequisites, verify_control_prerequisites
from labenv.native_recorded_compression_v1 import ARCHIVE, ARCHIVE_SHA256
from labenv.native_recorded_compression_v2 import RecordedCompressionFactory
from labenv.native_measurement_domain_v1 import RecordedCompressionDomain
from labenv.scientific_skill_actor_v2 import source_contract, rollout_failure_status
from integrations.arena.qualify_native_source_workflow_v1 import sha, write, TEMPLATE

ENTRY = 'integrations/arena/qualify_native_source_scientist_v1.py'
SCHEMA = 'native-source-model-admission-1'
POLICY = 'integrations/arena/native_source_scientist_policy_v1.py'
CONFIGURATION = 'integrations/arena/furnished_source_workflow_v1.py'
# Constructor compatibility only. InteractiveSourceWorkflow clears the compiled
# scientific queue; neither accept_result nor a delivery is inserted at runtime.
PLAN = dict(schema_version='native-source-scientific-plan-1', commands=[dict(action='accept_result')])
SERVICE_INPUTS = ('runtime.json', 'ready-proof.json', 'preparation.json')
MODEL_SDK = ('vendor/llama.cpp-cpu/tools/server/server-context.cpp',
             'vendor/llama.cpp-cpu/tools/server/README.md')


def select_specimen(specimens, specimen_id):
    """Explicit one-row subset, retaining each source field without normalization."""
    if not isinstance(specimen_id, str) or not specimen_id.strip():
        raise ValueError('Explicit full source specimen identity required')
    if not isinstance(specimens, dict) or not isinstance(specimens.get('specimens'), list):
        raise ValueError('Source specimen declaration required')
    rows = specimens['specimens']
    if (not rows or any(not isinstance(row, dict) or not isinstance(row.get('id'), str) for row in rows)
            or len({row['id'] for row in rows}) != len(rows)):
        raise ValueError('Unambiguous original source specimen rows required')
    selected = [row for row in rows if row['id'] == specimen_id]
    if len(selected) != 1:
        raise ValueError('Exactly one declared source specimen must match')
    result = deepcopy(specimens)
    result['specimens'] = deepcopy(selected)
    return result


def worker_command(output, service):
    return [str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'), '-X', 'faulthandler', '-u',
            str(ROOT/ENTRY), '--worker', '--output', str(Path(output).resolve()),
            '--model-service', str(Path(service).resolve())]


def verify_reference_selection(selected, reference):
    """A valid different BEAR record cannot borrow this reference qualification."""
    if (not isinstance(selected, dict) or not isinstance(selected.get('specimens'), list)
            or len(selected['specimens']) != 1 or not isinstance(selected['specimens'][0], dict)):
        raise ValueError('Exactly one selected source specimen required')
    row = selected['specimens'][0]
    expected = select_specimen(reference, row.get('id'))
    if selected.get('schema_version') != expected.get('schema_version') or selected['specimens'] != expected['specimens']:
        raise ValueError('Selected source identity/mass/parameters were not qualified by the exact reference')


def acknowledge_with_clock(policy, base, acknowledge):
    """Observe the real SDK counter around the unchanged consumption validator."""
    pending = policy.pending
    if pending is None:
        return acknowledge(base)
    decision = pending[0]
    row = policy.actor.record['decisions'][decision]
    actual = int(base._sim_step_counter); decimation = int(base.cfg.decimation)
    before = len(policy.actor.record['deliveries'])
    result = acknowledge(base)
    if (policy.pending is not None or len(policy.actor.record['deliveries']) != before+1
            or int(base._sim_step_counter) != actual):
        raise RuntimeError('Delivery clock evidence cannot insert a step or fabricate acknowledgment')
    delivery = policy.actor.record['deliveries'][-1]
    policy.delivery_clocks.append(dict(decision_index=decision, world=0, epoch=row['epoch'],
        actual_acknowledgment_step=actual, actual_decimation=decimation,
        consumed_step=delivery['receipt']['native_consumption']['step'], delivery_index=before))
    return result


def canonical_input(path, parent=ROOT):
    path = Path(path).resolve()
    path.relative_to(parent)
    if not path.is_file():
        raise ValueError('Existing owned input required: '+str(path))
    return path


def verify_admission(output, service):
    from labenv.native_source_prerequisite_v1 import verify_source_prerequisite
    output, service = Path(output).resolve(), Path(service).resolve()
    output.relative_to(ROOT/'reports'); service.relative_to(ROOT/'reports')
    admission = json.loads((output/'admission.json').read_bytes())
    if (admission.get('schema_version') != SCHEMA or admission.get('num_envs') != 1
            or admission.get('episodes_per_world') != 1
            or admission.get('control_mode') != 'actual_local_model'
            or admission.get('training_reward_enabled') is not False
            or admission.get('reference_scientific_sequence_used') is not False
            or admission.get('clock_policy') != 'decision_boundary_hold'
            or admission.get('max_decisions') != 14 or admission.get('max_tokens_per_decision') != 64
            or admission.get('model_actor') is not True
            or admission.get('measurement_domain') != RecordedCompressionDomain.descriptor
            or any(admission.get(flag) is not False for flag in (
                'native_source_model_workflow_qualified', 'native_elastic_assay_qualified',
                'new_material_response', 'empirical_fidelity', 'learned_control', 'model_selected_recovery'))
            or admission.get('model_service') != str(service.relative_to(ROOT))
            or admission.get('worker_entrypoint') != ENTRY
            or admission.get('policy_entrypoint') != POLICY
            or admission.get('configuration_entrypoint') != CONFIGURATION):
        raise ValueError('Exact one-world source-model admission required')
    required_sources = {ENTRY, POLICY, CONFIGURATION, 'labenv/native_source_prerequisite_v1.py',
        'labenv/native_measurement_domain_v1.py', 'labenv/native_recorded_compression_v2.py',
        'labenv/scientific_skill_actor_v2.py', 'integrations/arena/native_source_scientist_audit_v1.py'}
    if (not required_sources <= set(admission['source_sha256'])
            or set(admission['sdk_sha256']) != set(SDK_PATHS)):
        raise ValueError('Actual scientific source and SDK inventories required')
    for name, digest in {**admission['source_sha256'], **admission['sdk_sha256']}.items():
        original = canonical_input(ROOT/name)
        copied = canonical_input(output/('sdk' if name in admission['sdk_sha256'] else 'sources')/name, output)
        if sha(original) != digest or sha(copied) != digest:
            raise ValueError('Original or captured native/model source changed: '+name)
    for name, digest in admission['frozen_input_sha256'].items():
        if sha(canonical_input(output/name, output)) != digest:
            raise ValueError('Source-model input changed: '+name)
    for name, digest in admission['external_input_sha256'].items():
        if sha(canonical_input(ROOT/name)) != digest:
            raise ValueError('Original source-model input changed: '+name)
    if (verify_control_prerequisites(ROOT, output) != admission['control_prerequisites']
            or verify_source_prerequisite(ROOT, output) != admission['source_prerequisite']):
        raise ValueError('Admission summaries differ from independently reverified prerequisites')
    original = json.loads((output/'original-specimens.json').read_bytes())
    selected = json.loads((output/'specimens.json').read_bytes())
    selection = json.loads((output/'specimen-selection.json').read_bytes())
    if (selection != dict(schema_version='native-source-model-selection-1',
                          selected_specimen_id=admission['selected_specimen_id'],
                          original_sha256=sha(output/'original-specimens.json'),
                          selected_sha256=sha(output/'specimens.json'))
            or selected != select_specimen(original, admission['selected_specimen_id'])):
        raise ValueError('One-world specimen subset changed its original source identity')
    verify_reference_selection(selected, json.loads(
        (output/'source-prerequisites/report/specimens.json').read_bytes()))
    if (json.loads((output/'task.json').read_bytes()) != source_contract()
            or json.loads((output/'plan.json').read_bytes()) != PLAN):
        raise ValueError('Scientific model task or compatibility-only plan changed')
    return admission


def prepare(output, specimens_path, specimen_id, reference_report, reference_owner,
            service, required_qualifications, after_owner_record=None):
    from labenv.native_source_prerequisite_v1 import capture_source_prerequisite
    output = Path(output).resolve(); output.relative_to(ROOT/'reports')
    service = Path(service).resolve(); service.relative_to(ROOT/'reports')
    specimens_path = canonical_input(specimens_path)
    original = json.loads(specimens_path.read_bytes())
    selected = select_specimen(original, specimen_id)
    # Validate the source/body contract before creating an admission directory.
    factory = RecordedCompressionFactory(selected)
    domain = RecordedCompressionDomain(selected, output)
    domain.compile_plan(PLAN)
    for name in SERVICE_INPUTS:
        canonical_input(service/name, ROOT/'reports')
    if sha(ARCHIVE) != ARCHIVE_SHA256:
        raise ValueError('Pinned published author archive required')
    output.mkdir(parents=True, exist_ok=False)
    # A status-only receipt cannot qualify this prerequisite. This helper freshly
    # audits the real reference, including all consumed raw evidence and owners.
    prerequisite = capture_source_prerequisite(ROOT, reference_report, reference_owner, output)
    verify_reference_selection(selected, json.loads(
        (output/'source-prerequisites/report/specimens.json').read_bytes()))
    originals = {str(specimens_path.relative_to(ROOT)): sha(specimens_path),
                 str(ARCHIVE.relative_to(ROOT)): ARCHIVE_SHA256}
    for original_name, copied_name in (
        (TEMPLATE, 'source-room.usdc'),
        ('reports/native-furnished-workflow-004/network.json', 'source-network.json'),
        ('reports/native-furnished-workflow-004/scene-adjustments.json', 'source-scene-adjustments.json'),
        ('configs/facilities/native-mobile-backend.json', 'backend.json'),
        (str(specimens_path.relative_to(ROOT)), 'original-specimens.json')):
        path = canonical_input(ROOT/original_name)
        (output/copied_name).write_bytes(path.read_bytes()); originals[original_name] = sha(path)
    (output/'manager-room.usdc').write_bytes((output/'source-room.usdc').read_bytes())
    network = json.loads((output/'source-network.json').read_bytes())
    network.pop('spatial_architectures', None)
    network['room']['process_limits'] = (
        'One published BEAR specimen in a uniform35x30x40mm rigid handling envelope; '
        'native contact weighing/loading/guard/archive, actual model-selected skills. '
        'Compression curve/absorbed energy are historical records, not fresh deformation.')
    write(output/'network.json', network); write(output/'specimens.json', selected)
    write(output/'plan.json', PLAN); write(output/'task.json', source_contract())
    write(output/'source-contract-input.json', factory.contract)
    write(output/'specimen-selection.json', dict(schema_version='native-source-model-selection-1',
        selected_specimen_id=specimen_id, original_sha256=sha(output/'original-specimens.json'),
        selected_sha256=sha(output/'specimens.json')))
    (output/'model-service').mkdir()
    for name in SERVICE_INPUTS:
        path = service/name; (output/'model-service'/name).write_bytes(path.read_bytes())
        originals[str(path.relative_to(ROOT))] = sha(path)
    dependencies = []
    if after_owner_record is not None:
        path = canonical_input(after_owner_record, ROOT/'reports')
        (output/'owner-dependency-record.json').write_bytes(path.read_bytes())
        originals[str(path.relative_to(ROOT))] = sha(path)
        dependencies.append(dict(path=str(path.relative_to(ROOT)), sha256=sha(path),
                                 copied_path='owner-dependency-record.json'))
    members = []
    with zipfile.ZipFile(ARCHIVE) as archive:
        for name in ['parameterspace.csv', *[b['source_member'] for b in factory.contract['bindings']]]:
            target = output/'published-inputs'/name
            target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(archive.read(name))
            members.append(dict(archive_member=name, copied_path=str(target.relative_to(output)), sha256=sha(target)))
    write(output/'published-inputs.json', dict(archive_sha256=ARCHIVE_SHA256, members=members))
    controls = capture_control_prerequisites(ROOT, required_qualifications, output)
    sources = {}
    for path in [*application_dependencies(ROOT, [ENTRY, POLICY, CONFIGURATION]),
                 *[ROOT/name for name in MODEL_SDK]]:
        name = str(path.relative_to(ROOT)); target = output/'sources'/name
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(path.read_bytes()); sources[name] = sha(path)
    sdk = {}
    for name in SDK_PATHS:
        target = output/'sdk'/name; target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT/name).read_bytes()); sdk[name] = sha(ROOT/name)
    frozen = {str(path.relative_to(output)): sha(path) for path in output.rglob('*')
              if path.is_file() and not path.is_relative_to(output/'sources') and not path.is_relative_to(output/'sdk')}
    admission = dict(schema_version=SCHEMA, status='source_frozen_pending', scope=__doc__,
        num_envs=1, episodes_per_world=1, control_mode='actual_local_model',
        source_sha256=sources, sdk_sha256=sdk, frozen_input_sha256=frozen,
        external_input_sha256=originals, source_inventory_scope='Every existing owned application Python source; native/model SDK separately pinned',
        native_source_registry=[str(p.relative_to(ROOT)) for p in native_registry(ROOT)],
        worker_entrypoint=ENTRY, policy_entrypoint=POLICY, configuration_entrypoint=CONFIGURATION,
        measurement_domain=domain.descriptor, selected_specimen_id=specimen_id,
        control_prerequisites=controls, source_prerequisite=prerequisite,
        required_qualification_inputs=[dict(path=str(Path(p).resolve().relative_to(ROOT)), sha256=sha(p)) for p in required_qualifications],
        declared_owner_dependencies=dependencies, model_service=str(service.relative_to(ROOT)),
        clock_policy='decision_boundary_hold', max_decisions=14, max_tokens_per_decision=64,
        expected_decimation=8, expected_physics_dt_s=1/240, training_reward_enabled=False,
        model_actor=True, reference_scientific_sequence_used=False,
        native_source_model_workflow_qualified=False, native_elastic_assay_qualified=False,
        new_material_response=False, empirical_fidelity=False, learned_control=False,
        model_selected_recovery=False)
    write(output/'admission.json', admission)
    verify_admission(output, service)
    return admission


def run_worker(output, service):
    execution = dict(status='failed', scope=__doc__, num_envs=1, control_mode='actual_local_model',
        physics_started=False, clock_policy='decision_boundary_hold', new_material_response=False,
        native_elastic_assay_qualified=False, learned_policy=False, model_selected_recovery=False,
        empirical_fidelity=False, training_reward_enabled=False)
    try:
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock') as lease:
            admission = verify_admission(output, service); execution['gpu_lease'] = lease.metadata()
            from isaaclab.app import AppLauncher
            launcher = AppLauncher(headless=True); app = launcher.app; env = None; policy = None
            try:
                from isaaclab_arena.scene.scene import Scene
                from isaaclab_arena.environments.isaaclab_arena_environment import IsaacLabArenaEnvironment
                from isaaclab_arena.environments.arena_env_builder import ArenaEnvBuilder
                from isaaclab_arena.environments.arena_env_builder_cfg import ArenaEnvBuilderCfg
                from isaaclab_arena.evaluation.policy_runner import rollout_policy
                from isaaclab_arena.metrics.metrics_logger import metrics_to_plain_python_types
                from integrations.arena.native_source_scientist_policy_v1 import configuration, NativeSourceScientistPolicy
                from labenv.native_array_readback_v1 import tensor
                actual_sdk = {}
                for name in SDK_MODULES:
                    path = Path(importlib.import_module(name).__file__).resolve(); relative = str(path.relative_to(ROOT))
                    digest = sha(path)
                    if admission['sdk_sha256'].get(relative) != digest:
                        raise ValueError('Actual native SDK differs from frozen source: '+name)
                    actual_sdk[name] = dict(path=relative, sha256=digest)
                if {row['path'] for row in actual_sdk.values()} != set(admission['sdk_sha256']):
                    raise ValueError('Actual native SDK inventory differs from admission')
                execution['actual_sdk_sources'] = actual_sdk
                specimens = json.loads((output/'specimens.json').read_bytes())
                factory = RecordedCompressionFactory(specimens)
                if factory.contract != json.loads((output/'source-contract-input.json').read_bytes()):
                    raise ValueError('Source/body contract differs from frozen input')
                domain = RecordedCompressionDomain(specimens, output)
                network = json.loads((output/'network.json').read_bytes())
                task, callback = configuration(output/'manager-room.usdc', network, output, PLAN,
                    instrument_factory=factory, measurement_domain=domain, interactive=True)
                definition = IsaacLabArenaEnvironment(name='autolab_native_source_scientist_v1',
                    scene=Scene(assets=[]), task=task, env_cfg_callback=callback)
                env = ArenaEnvBuilder(definition, ArenaEnvBuilderCfg(num_envs=1, env_spacing=16., solve_relations=False)).make_registered()
                base = env.unwrapped; base.render_enabled = False
                def bodies():
                    sample = base.scene['sample']
                    return dict(step=int(base._sim_step_counter),
                        mass_kg=tensor(sample.root_view.get_masses()).reshape(1).cpu().tolist(),
                        inertia_kg_m2=tensor(sample.root_view.get_inertias()).reshape(1,9).cpu().tolist())
                execution.update(physics_started=True, physics_step_start=int(base._sim_step_counter),
                    body_readbacks=dict(before=bodies()), physics_dt_s=float(base.cfg.sim.dt),
                    decimation=int(base.cfg.decimation), reward_terms=list(base.reward_manager.active_terms))
                if execution['reward_terms'] or execution['decimation'] != 8 or execution['physics_dt_s'] != 1/240:
                    raise ValueError('Exact source-only timestep and empty reward terms required')
                class SourceClockEvidencePolicy(NativeSourceScientistPolicy):
                    def __init__(self, *args, **kwargs):
                        self.delivery_clocks = []
                        super().__init__(*args, **kwargs)

                    def acknowledge(self, current):
                        return acknowledge_with_clock(self, current, super().acknowledge)

                policy = SourceClockEvidencePolicy(ROOT, output, service, lambda: verify_admission(output, service))
                status = 'completed'; metrics = {}
                try:
                    metrics = metrics_to_plain_python_types(rollout_policy(env, policy, num_steps=None, num_episodes=1))
                except Exception as exc:
                    classified = rollout_failure_status(exc, policy.actor.record['status'])
                    if classified is None:
                        raise
                    status = classified
                policy.finish(base, status); base.furnished_workflow.monitor()
                execution['body_readbacks']['after'] = bodies()
                execution.update(base.furnished_workflow.report)
                execution.update(status=status, physics_step_end=int(base._sim_step_counter), num_envs=1,
                    metrics=metrics, environment_class=type(base).__name__, action_terms=base.action_manager.active_terms,
                    manager_room_sha256=sha(output/'manager-room.usdc'), policy_starts=policy.starts, policy_resets=policy.resets,
                    physics_stepper='upstream_ManagerBasedRLEnv.step_only', cached_result_replay_used=False,
                    source_kind='recorded_data', published_compression_retrieval=True,
                    new_physical_material_measurements=0, native_elastic_assay_qualified=False,
                    new_material_response=False, training_reward_enabled=False, learned_policy=False,
                    empirical_fidelity=False, model_selected_recovery=False)
            except BaseException as exc:
                if env is not None and hasattr(env.unwrapped, 'furnished_workflow'):
                    execution.update(env.unwrapped.furnished_workflow.report)
                execution.update(status='failed', error=repr(exc)); raise
            finally:
                if policy is not None:
                    execution['model_delivery_clocks'] = policy.delivery_clocks
                if env is not None and hasattr(env.unwrapped, 'furnished_workflow'):
                    write(output/'trajectories.json', env.unwrapped.furnished_workflow.frames)
                write(output/'execution.json', execution)
                if env is not None:
                    env.close()
                close_application(app, execution)
    except BaseException as exc:
        if not (output/'execution.json').exists():
            execution.update(status='failed', error=repr(exc)); write(output/'execution.json', execution)
        raise


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--specimens', type=Path); parser.add_argument('--specimen-id')
    parser.add_argument('--reference-report', type=Path); parser.add_argument('--reference-owner', type=Path)
    parser.add_argument('--model-service', type=Path, default=ROOT/'reports/local-cpu-quant-agent-002')
    parser.add_argument('--required-qualification', type=Path, action='append', default=[])
    parser.add_argument('--after-owner-record', type=Path)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(); output = args.output.resolve(); output.relative_to(ROOT/'reports')
    service = args.model_service.resolve(); service.relative_to(ROOT/'reports')
    if args.worker:
        run_worker(output, service); return 0
    if any(value is None for value in (args.specimens, args.specimen_id, args.reference_report, args.reference_owner)):
        parser.error('--specimens, --specimen-id, --reference-report and --reference-owner are required')
    prepare(output, args.specimens, args.specimen_id, args.reference_report, args.reference_owner,
            service, args.required_qualification, args.after_owner_record)
    qualification = dict(status='failed', execution_integrity_passed=False,
        native_source_model_workflow_qualified=False, model_selected_recovery=False,
        native_elastic_assay_qualified=False, new_material_response=False, scope=__doc__)
    try:
        if args.after_owner_record:
            wait_for_owner(args.after_owner_record, on_observation=lambda row: write(output/'dependency.json', row))
        verify_admission(output, service)
        worker = run_owned(worker_command(output, service), output/'worker', cwd=ROOT)
        if (worker.get('status') != 'exited' or worker.get('returncode') != 0
                or worker.get('termination_signal') or worker.get('interruption_signal')):
            raise RuntimeError('Native source-model worker did not exit cleanly')
        verify_admission(output, service)
        actual = json.loads((output/'actor.json').read_bytes())
        if not actual.get('decisions') or not actual.get('calls'):
            raise RuntimeError('No actual local-model inference to qualify')
        token_owner = run_owned([str(ROOT/'vendor/IsaacLab/.venv/bin/python'), '-u',
            str(ROOT/'scripts/qualify_native_token_integrity.py'), '--output', str(output/'token-review'),
            '--service', str(service), '--wire', str(output/'model-wire')], output/'token-command', cwd=ROOT)
        if token_owner.get('returncode') != 0 or token_owner.get('termination_signal') or token_owner.get('interruption_signal'):
            raise RuntimeError('Actual source-model token review failed')
        from integrations.arena.native_source_scientist_audit_v1 import audit
        qualification = audit(output, ROOT, token_folder=output/'token-review')
    except BaseException as exc:
        qualification.update(error=repr(exc)); raise
    finally:
        write(output/'qualification.json', qualification)
    print(qualification['status'], len(qualification.get('checks', [])))
    return 0 if qualification.get('execution_integrity_passed') is True else 1


if __name__ == '__main__':
    raise SystemExit(main())
