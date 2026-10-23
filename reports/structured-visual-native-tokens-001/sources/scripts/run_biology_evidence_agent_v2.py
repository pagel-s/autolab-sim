"""Fresh actual local-agent campaign with an explicit evidence-unit contract.

All source observations and the endpoint sampler are unchanged. The complete
five-tool menu remains. Only a fresh model choice requests a new physical
prepared-plate transaction. Repeated analysis is explicitly cached and adds no
measurement. No empirical biology or causal agent-improvement claim is made.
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
from labenv.biology_evidence_contract_v2 import EvidenceRepeatCampaign as RepeatCampaign, decision_messages
from labenv.biology_evidence_audit_v2 import audit_campaign, token_command
from labenv.biology_agent_campaign import public_plate
from labenv.biology_agent_audit import assess_initial_evidence, assess_physical_episode, preparation_identity, public_receipt, physical_command
from labenv.owned_command import watch_parent, run_owned
from labenv.owned_job_dependency import wait_for_owner
from labenv.quantized_cpu_inference import NativeCPUModel
from run_biology_repeat_agent import save, guard, execute_preparation
from labenv.adaptive_source_closure_v3 import application_dependencies


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--service', type=Path, default=ROOT/'reports/local-cpu-quant-agent-002')
    parser.add_argument('--after-owner-record', type=Path, action='append', default=[])
    parser.add_argument('--preparation-budget', type=int, default=2)
    parser.add_argument('--action-budget', type=int, default=8)
    parser.add_argument('--seed', type=int, default=1703)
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
    design = dict(schema_version='biology-evidence-contract-design-2', source_contrast=campaign.target,
                  model_service=str(args.service.resolve()), declared_owner_dependencies=[str(p.resolve()) for p in args.after_owner_record],
                  campaign_id=out.name, seed=args.seed,
                  preparation_budget=args.preparation_budget, action_budget=args.action_budget,
                  source_lysate='AB', batch_cv=.08, noise_floor_cv=.02,
                  initial_evidence='reports/biology-fresh-repeats-002/episode-0.json.gz',
                  independent_unit='simulated prepared plate', empirical_prediction_qualified=False,
                  physical_support_qualification=config['physical_support_qualification'],
                  new_empirical_experiments=0, assessment='Execution, public observation/action lineage and physical job accounting; no calibrated biological efficacy or agent-comparison claim.')
    save(out/'configuration.json', config)
    save(out/'design.json', design)
    save(out/'initial-public.json', initial)
    entries = ['scripts/run_biology_evidence_agent_v2.py', 'labenv/biology_evidence_contract_v2.py',
               'labenv/biology_evidence_audit_v2.py', 'scripts/run_biology_repeat_agent.py',
               'scripts/qualify_native_token_integrity.py']
    names = [str(p.relative_to(ROOT)) for p in application_dependencies(ROOT, entries)]
    names += ['vendor/llama.cpp-cpu/tools/server/server-context.cpp', 'vendor/llama.cpp-cpu/tools/server/README.md']
    inputs = [ROOT/'configs/biology.agent-repeat.environment.json', ROOT/'configs/biology.layout.json',
              ROOT/'configs/biology.motion.json', ROOT/'configs/devices.json',
              ROOT/'reports/biology-matched-panels-001/qualification.json',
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
    run = dict(status='frozen', scope=__doc__, coordinator_pid=os.getpid(), started_utc=datetime.now(timezone.utc).isoformat(),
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
        if model.model_id != 'qwen3-30b-a3b-cpu-q4km-native' or model.revision != 'e4d4bafdfb96a411a163846265362aceb0b9c63a':
            raise ValueError('This campaign is pinned to the actual native local30B deployment')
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
                    for dep in args.after_owner_record:
                        wait_for_owner(dep, on_observation=dependency)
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
        run['status'] = 'reviewing_actual_native_tokens_without_inference'
        save(out/'run.json', run)
        guard(out, run)
        token_owner = run_owned(token_command(out, args.service), out/'token-command', cwd=ROOT)
        if not (token_owner['status'] == 'exited' and token_owner['returncode'] == 0 and token_owner['stopped'] is True
                and token_owner.get('termination_signal') is None and not token_owner.get('interruption_signal')):
            raise RuntimeError('Actual native token consistency review failed; task qualification remains withheld')
        guard(out, run)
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
