"""Run actual local-agent independent-preparation decisions and physical jobs.

Initial evidence is an archived physical source-plate observation, labelled as
existing evidence. Only an actual model request can spend the fresh preparation
budget. A fresh job uses Isaac handling and the unchanged unvalidated endpoint
sampler. It is not robot liquid preparation or empirical biological replication.
"""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'scripts'))
from labenv.biology_agent_campaign import RepeatCampaign, public_plate
from labenv.biology_agent_audit import (assess_physical_episode, assess_initial_evidence, audit_campaign, decision_messages,
                                       preparation_identity, public_receipt, physical_command)
from labenv.owned_command import watch_parent, run_owned
from labenv.owned_job_dependency import wait_for_owner
from labenv.quantized_cpu_inference import NativeCPUModel


def save(path, value):
    path = Path(path)
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n')
    temp.replace(path)


def guard(out, run):
    for name, sha in {**run['source_sha256'], **run['input_sha256']}.items():
        if any(hashlib.sha256(p.read_bytes()).hexdigest() != sha for p in (ROOT/name, out/'frozen'/name)):
            raise RuntimeError('Frozen biology campaign source/input changed: '+name)
    for name, key in [('configuration.json', 'configuration_sha256'), ('design.json', 'design_sha256'), ('initial-public.json', 'initial_public_sha256')]:
        if hashlib.sha256((out/name).read_bytes()).hexdigest() != run[key]:
            raise RuntimeError('Frozen biology campaign record changed: '+name)


def execute_preparation(out, rel):
    from labenv import LabEnvironment
    from labenv.biology_backend import BiologyBackend
    from labenv.biology_repeats import SimulatedRepeatPlate
    from labenv.gpu_lease import GpuLease
    from recorded_biology_controls import ControlledPlate
    from run_multi_episode import policy
    run = json.loads((out/'run.json').read_text())
    design = json.loads((out/'design.json').read_text())
    folder = (out/rel).resolve()
    if not folder.is_relative_to(out/'preparations') or folder.parent != out/'preparations':
        raise ValueError('Physical worker output must be one declared preparation')
    request = json.loads((folder/'request.json').read_text())
    index = request['index']
    if rel != f'preparations/preparation-{index:03d}' or not 0 <= index < design['preparation_budget']:
        raise ValueError('Physical worker index differs from its declared request')
    preparation_id = preparation_identity(design, index)
    config = json.loads((out/'configuration.json').read_text())
    receipt = dict(status='starting', preparation_id=preparation_id, request_sha256=hashlib.sha256((folder/'request.json').read_bytes()).hexdigest(),
                   empirical_biology_qualified=False, new_empirical_experiments=0)
    save(folder/'receipt.json', receipt)
    env = None
    try:
        guard(out, run)
        receipt['status'] = 'waiting_for_gpu'
        save(folder/'receipt.json', receipt)
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock') as lease:
            guard(out, run)
            receipt.update(status='running_physical', gpu_lease=lease.metadata(), worker_pid=os.getpid())
            save(folder/'receipt.json', receipt)
            preparation = SimulatedRepeatPlate(ControlledPlate('AB'), preparation_id=preparation_id, seed=design['seed'])
            class PreparedPlateBackend(BiologyBackend):
                def placement(self, sample_id, station, destination):
                    evidence = super().placement(sample_id, station, destination)
                    # Capture evaluator-only release and all support channels;
                    # no hidden state is added to the model observation.
                    from pxr import UsdPhysics
                    matrix = self.contacts.get_contact_force_matrix(dt=1/240)[0]
                    scene = UsdPhysics.Scene(self.world.stage.GetPrimAtPath('/World/Physics'))
                    gravity = float(scene.GetGravityMagnitudeAttr().Get())
                    body = self.world.stage.GetPrimAtPath(self.config['samples'][0]['rigid_body_prim'])
                    self.measurements[-1].update(
                        support_channels_z_N={name: float(matrix[i, 2]) for name, i in self.support_index.items()},
                        released_finger_forces_N=matrix[:2].tolist(),
                        released_finger_positions_m=self.robot.get_joint_positions()[-2:].tolist(),
                        linear_velocity_m_s=self.sample.get_linear_velocity().tolist(),
                        angular_velocity_rad_s=self.sample.get_angular_velocity().tolist(),
                        configured_mass_kg=self.config['samples'][0]['mass_kg'],
                        authored_body_mass_kg=float(UsdPhysics.MassAPI(body).GetMassAttr().Get()),
                        gravity_m_s2=gravity, gravity_direction=list(scene.GetGravityDirectionAttr().Get()))
                    return evidence
                def result(self, sample_id, step, job_id, device):
                    if step == 'read':
                        return preparation.result(sample_id, job_id)
                    return super().result(sample_id, step, job_id, device)
            env = LabEnvironment(config, PreparedPlateBackend(render_dir=folder/'frames'))
            env.reset(seed=design['seed']+index)
            policy(env)
            episode = env.evaluator_report()
            with gzip.open(folder/'episode.json.gz', 'wt') as stream:
                json.dump(episode, stream, allow_nan=False)
            if not episode['success']:
                raise RuntimeError('Independent prepared-plate physical workflow did not complete')
            guard(out, run)
            receipt.update(status='physical_completed_unassessed', finished_utc=datetime.now(timezone.utc).isoformat())
            save(folder/'receipt.json', receipt)  # Must precede SDK close's process exit.
    except BaseException as exc:
        receipt.update(status='failed', error=repr(exc), traceback=traceback.format_exc())
        if env is not None:
            try:
                with gzip.open(folder/'failed-episode.json.gz', 'wt') as stream:
                    json.dump(env.evaluator_report(), stream, allow_nan=False)
            except Exception as evidence_error:
                receipt['partial_evidence_error'] = repr(evidence_error)
        save(folder/'receipt.json', receipt)
        raise
    finally:
        if env is not None:
            env.close()


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--service', type=Path, default=ROOT/'reports/local-cpu-quant-agent-002')
    parser.add_argument('--after-owner-record', type=Path)
    parser.add_argument('--preparation-budget', type=int, default=2)
    parser.add_argument('--action-budget', type=int, default=8)
    parser.add_argument('--seed', type=int, default=1601)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--preparation', help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.output.resolve()
    if args.worker:
        execute_preparation(out, args.preparation)
        return 0
    if not out.is_relative_to(ROOT/'reports') or args.seed < 0:
        parser.error('Fresh output under reports and nonnegative seed required')
    baseline = ROOT/'reports/biology-fresh-repeats-002'
    original = json.loads((baseline/'measurement-0.json').read_text())
    initial = public_plate(original)
    campaign = RepeatCampaign(initial, preparation_budget=args.preparation_budget, action_budget=args.action_budget)
    out.mkdir(parents=True, exist_ok=False)
    (out/'preparations').mkdir()
    from labenv import load_scenario
    from recorded_biology_controls import ControlledPlate
    ControlledPlate('AB')  # Verify exact pinned source before the first model call.
    with gzip.open(baseline/'episode-0.json.gz', 'rt') as stream:
        initial_episode = json.load(stream)
    if not assess_initial_evidence(initial_episode, original, initial):
        raise RuntimeError('Archived initial observation failed independent source/physical linkage')
    config = load_scenario(ROOT/'configs/biology.agent-repeat.environment.json')
    design = dict(schema_version='biology-agent-repeat-design-2', campaign_id=out.name, seed=args.seed,
                  preparation_budget=args.preparation_budget, action_budget=args.action_budget,
                  source_lysate='AB', batch_cv=.08, noise_floor_cv=.02,
                  initial_evidence='reports/biology-fresh-repeats-002/episode-0.json.gz',
                  independent_unit='simulated prepared plate', empirical_prediction_qualified=False,
                  physical_support_qualification=config['physical_support_qualification'],
                  new_empirical_experiments=0, assessment='Execution, public observation/action lineage and physical job accounting; no calibrated biological efficacy or agent-comparison claim.')
    save(out/'configuration.json', config)
    save(out/'design.json', design)
    save(out/'initial-public.json', initial)
    names = ['scripts/run_biology_repeat_agent.py', 'labenv/biology_agent_campaign.py', 'labenv/biology_agent_audit.py',
             'labenv/biology_support_qualification.py',
             'labenv/biology_repeats.py', 'labenv/biology_backend.py', 'labenv/isaac_backend.py', 'labenv/environment.py',
             'labenv/scenario.py', 'labenv/quantized_cpu_inference.py', 'labenv/owned_command.py', 'labenv/owned_job_dependency.py',
             'labenv/gpu_lease.py', 'scripts/workflow_runtime.py', 'scripts/run_multi_episode.py',
             'scripts/recorded_biology.py', 'scripts/recorded_biology_controls.py', 'scripts/recorded_materials.py']
    inputs = [ROOT/'configs/biology.agent-repeat.environment.json', ROOT/'configs/biology.layout.json',
              ROOT/'configs/biology.motion.json', ROOT/'configs/devices.json',
              ROOT/'.cache/active_learning_cell_free/controls_analysis_plates/data_AB/raw_data/AB_everything.csv']
    inputs.extend((ROOT/'assets').glob('*.usda'))
    inputs.extend(baseline/name for name in ('episode-0.json.gz', 'measurement-0.json', 'qualification.json', 'configuration.json'))
    def snapshot(path):
        name = str(path.relative_to(ROOT))
        dest = out/'frozen'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        raw = path.read_bytes()
        dest.write_bytes(raw)
        return name, hashlib.sha256(raw).hexdigest()
    run = dict(status='frozen', scope=__doc__, started_utc=datetime.now(timezone.utc).isoformat(),
               source_sha256=dict(snapshot(ROOT/name) for name in names), input_sha256=dict(snapshot(p) for p in inputs),
               configuration_sha256=hashlib.sha256((out/'configuration.json').read_bytes()).hexdigest(),
               design_sha256=hashlib.sha256((out/'design.json').read_bytes()).hexdigest(),
               initial_public_sha256=hashlib.sha256((out/'initial-public.json').read_bytes()).hexdigest(),
               new_simulated_preparations=0, new_empirical_experiments=0, empirical_biology_qualified=False)
    save(out/'run.json', run)
    agent = dict(status='starting', model=None, revision=None, decisions=[], calls=[], final=None)
    def update_calls(model):
        agent['calls'] = model.records
        save(out/'agent.json', agent)
    try:
        guard(out, run)
        model = NativeCPUModel(args.service, out/'inference', root=ROOT, guard=lambda: guard(out, run))
        agent.update(model=model.model_id, revision=model.revision, status='running')
        save(out/'agent.json', agent)
        waited = False
        for index in range(args.action_budget):
            before = campaign.observe()
            prompt = decision_messages(before)
            run.update(status='awaiting_agent_decision', decision_index=index)
            save(out/'run.json', run)
            explanation = model.infer(prompt, max_tokens=256)
            update_calls(model)
            choice_prompt = prompt+[dict(role='assistant', content=explanation['text']),
                                    dict(role='user', content='Choose one menu entry now. Return only {"choice": integer}.')]
            choice_result = model.infer(choice_prompt, max_tokens=64,
                                        allowed_outputs=[json.dumps(dict(choice=i)) for i in range(5)])
            update_calls(model)
            choice = json.loads(choice_result['text'])['choice']
            decision = dict(index=index, observation=before, choice=choice, status='selected')
            agent['decisions'].append(decision)
            save(out/'agent.json', agent)
            acquired = receipt = None
            if choice == 0 and before['menu'][0]['available']:
                if args.after_owner_record and not waited:
                    run['status'] = 'waiting_for_dependency_after_actual_agent_request'
                    save(out/'run.json', run)
                    def dependency(value):
                        run['dependency'] = value
                        save(out/'run.json', run)
                    wait_for_owner(args.after_owner_record, on_observation=dependency)
                    waited = True
                guard(out, run)
                count = len(campaign.preparations)
                rel = f'preparations/preparation-{count:03d}'
                folder = out/rel
                folder.mkdir(exist_ok=False)
                save(folder/'request.json', dict(index=count, decision_index=index, selected_choice=choice,
                                                observation_sha256=hashlib.sha256(json.dumps(before, sort_keys=True).encode()).hexdigest()))
                command = physical_command(out, rel)
                run.update(status='running_owned_physical_preparation', preparation_index=count)
                save(out/'run.json', run)
                owner = run_owned(command, folder/'command', cwd=ROOT)
                worker = json.loads((folder/'receipt.json').read_text())
                if not (owner['status'] == 'exited' and owner['returncode'] == 0 and owner['stopped'] is True
                        and owner.get('termination_signal') is None and not owner.get('interruption_signal')
                        and worker['status'] == 'physical_completed_unassessed'):
                    raise RuntimeError('Owned physical preparation did not leave a completed pre-shutdown receipt')
                guard(out, run)
                with gzip.open(folder/'episode.json.gz', 'rt') as stream:
                    episode = json.load(stream)
                assessment = assess_physical_episode(episode, config, preparation_id=preparation_identity(design, count),
                                                      seed=args.seed+count, sampler_source_sha256=run['source_sha256']['labenv/biology_repeats.py'])
                save(folder/'assessment.json', assessment)
                if not assessment['physical_device_jobs_qualified']:
                    raise RuntimeError('Independent physical preparation assessment failed')
                acquired, receipt = assessment['measurement'], public_receipt(assessment)
            decision.update(response=campaign.apply(choice, acquired=acquired, physical_receipt=receipt), status='completed')
            agent.update(final_observation=campaign.observe(), final=campaign.final)
            save(out/'agent.json', agent)
            run['new_simulated_preparations'] = len(campaign.preparations)
            save(out/'run.json', run)
            if campaign.final is not None:
                break
        guard(out, run)
        agent['status'] = 'completed'
        save(out/'agent.json', agent)
        run.update(status='completed_unassessed', stopped_for='agent_finalized' if campaign.final is not None else 'action_budget_exhausted',
                   finished_utc=datetime.now(timezone.utc).isoformat())
        save(out/'run.json', run)
        qualification = audit_campaign(out)
        save(out/'qualification.json', qualification)
        print('BIOLOGY AGENT CAMPAIGN', qualification['status'], qualification['units'], flush=True)
        return 0 if qualification['execution_integrity_passed'] else 1
    except BaseException as exc:
        run.update(status='failed', error=repr(exc), traceback=traceback.format_exc(), finished_utc=datetime.now(timezone.utc).isoformat())
        save(out/'run.json', run)
        agent.update(status='failed', error=repr(exc), final_observation=campaign.observe(), final=campaign.final)
        save(out/'agent.json', agent)
        raise


if __name__ == '__main__':
    raise SystemExit(main())
