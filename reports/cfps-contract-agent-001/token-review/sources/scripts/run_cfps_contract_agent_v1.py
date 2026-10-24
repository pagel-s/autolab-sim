"""Actual local commands under an explicit versioned CFPS actor contract.

No physical device acquisition, new biological reaction or harness benefit is
claimed. Syntax is constrained; all scientific choices and failures are real.
"""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.adaptive_source_closure_v3 import application_dependencies
from labenv.cfps_actor_contract_v1 import V1, V2, get_contract
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv, TransferConfig
from labenv.cfps_structured_actor_v1 import StructuredCPUModel, command_schema, parse_decision
from labenv.cfps_contract_audit_v1 import MODEL, MODEL_SHA256, REVISION, audit_campaign, token_command
from labenv.owned_command import run_owned, watch_parent


def save(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n'); temp.replace(path)


def main():
    watch_parent()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--service', type=Path, required=True)
    p.add_argument('--actor-contract', choices=[V1,V2], required=True)
    p.add_argument('--conditioning', choices=['AB', 'PS', 'DH5'], default='AB')
    p.add_argument('--targets', nargs=2, default=['PS', 'DH5'])
    p.add_argument('--acquisition-budget', type=int, default=8)
    p.add_argument('--decision-budget', type=int, default=14)
    p.add_argument('--acquisition-cost', type=float, default=.01)
    p.add_argument('--decision-cost', type=float, default=.001)
    p.add_argument('--output-tokens', type=int, default=512)
    args = p.parse_args()
    contract = get_contract(args.actor_contract)
    config = TransferConfig(conditioning=args.conditioning, targets=tuple(args.targets),
        acquisition_budget=args.acquisition_budget, decision_budget=args.decision_budget,
        acquisition_cost=args.acquisition_cost, decision_cost=args.decision_cost)
    if not 128 <= args.output_tokens <= 1024: p.error('Output token budget128..1024 required')
    out, service = args.output.resolve(), args.service.resolve()
    if not out.is_relative_to(ROOT/'reports') or not service.is_relative_to(ROOT/'reports'):
        p.error('Fresh recorded reports/service paths required')
    out.mkdir(parents=True, exist_ok=False)
    env = CFPSLysateTransferEnv(config=config)
    observation, _ = env.reset()
    initial = json.loads(observation['public_json'])
    design = dict(schema_version='cfps-contract-agent-design-1', actor_contract=contract.name, configuration=asdict(config),
        max_output_tokens=args.output_tokens, model_service=str(service),
        source_manifest_sha256=env._sources.manifest_sha256, actual_actor=True,
        physical_execution=False, new_empirical_experiments=0, fresh_simulated_preparations=0)
    save(out/'design.json', design); save(out/'initial-public.json', initial)
    entries = ['scripts/run_cfps_contract_agent_v1.py', 'scripts/review_cfps_contract_agent_v1.py',
               'labenv/cfps_contract_audit_v1.py', 'labenv/cfps_actor_contract_v1.py', 'labenv/cfps_action_codec_v2.py',
               'scripts/qualify_cfps_structured_tokens_v1.py', 'labenv/cfps_structured_actor_v1.py',
               'labenv/cfps_structured_audit_v1.py', 'labenv/cfps_structured_tokens_v1.py']
    paths = application_dependencies(ROOT, entries)
    paths += [ROOT/'vendor/llama.cpp-cpu'/member for member in
        ('tools/server/server-context.cpp', 'tools/server/README.md', 'common/json-schema-to-grammar.cpp')]
    def snapshot(path):
        name = str(path.relative_to(ROOT)); raw = path.read_bytes(); target = out/'frozen'/name
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        return name, hashlib.sha256(raw).hexdigest()
    run = dict(status='frozen', coordinator_pid=os.getpid(), started_utc=datetime.now(timezone.utc).isoformat(),
        source_sha256=dict(snapshot(path) for path in paths),
        input_sha256=dict(snapshot(ROOT/'.cache/active_learning_cell_free'/v['member']) for v in env._sources.provenance.values()),
        design_sha256=hashlib.sha256((out/'design.json').read_bytes()).hexdigest(),
        initial_public_sha256=hashlib.sha256((out/'initial-public.json').read_bytes()).hexdigest(),
        physical_execution=False, new_empirical_experiments=0, fresh_simulated_preparations=0, scope=__doc__)
    save(out/'run.json', run)
    def guard():
        for name, sha in {**run['source_sha256'], **run['input_sha256']}.items():
            if any(hashlib.sha256(path.read_bytes()).hexdigest() != sha for path in (ROOT/name, out/'frozen'/name)):
                raise ValueError('Admitted source/input changed: '+name)
    model = None
    agent = dict(status='starting', model=MODEL, revision=REVISION, decisions=[], calls=[], final=None)
    def update():
        if model is not None: agent['calls'] = model.records
        agent['attempted_native_calls'] = len(list((out/'inference').glob('call-*/record.json')))
        save(out/'agent.json', agent)
    try:
        guard()
        model = StructuredCPUModel(service, out/'inference', root=ROOT, guard=guard, timeout=1800)
        if model.model_id != MODEL or model.revision != REVISION or model.runtime['model_sha256'] != MODEL_SHA256:
            raise ValueError('Pinned actual local30B bytes required')
        run['status'] = 'running_actual_local_model'; save(out/'run.json', run)
        agent['status'] = 'running'; update()
        for index in range(config.decision_budget):
            guard()
            public = json.loads(observation['public_json'])
            codec = contract.codec(public); projection = contract.projection(public)
            messages = contract.messages(projection)
            decision = dict(index=index, status='requesting', observation=public, projection=projection,
                messages=messages, response_schema=command_schema(codec))
            agent['decisions'].append(decision); update()
            inference = model.infer_command(messages, codec, max_tokens=args.output_tokens); update()
            parsed = parse_decision(inference['text'], codec)
            action = codec.encode(parsed['command'])
            observation, reward, terminated, truncated, info = env.step(action)
            decision.update(status='completed', model_text=inference['text'], explanation=parsed['explanation'],
                command=parsed['command'], gym_index=action, step=dict(observation=observation, reward=reward,
                    terminated=terminated, truncated=truncated, info=info))
            update()
            if terminated or truncated: break
        final_public = json.loads(observation['public_json'])
        agent.update(status='completed', final=final_public['final'], final_observation=final_public,
            stopped_for='agent_finalized' if final_public['final'] is not None else 'decision_budget_exhausted')
        update()
        token_owner = run_owned(token_command(out, service), out/'token-command', cwd=ROOT)
        if token_owner['returncode'] != 0 or token_owner['stopped'] is not True:
            raise RuntimeError('Actual structured all-call token review failed')
        guard(); run.update(status='completed_unassessed', finished_utc=datetime.now(timezone.utc).isoformat())
        save(out/'run.json', run)
        assessment = audit_campaign(out); save(out/'qualification.json', assessment)
        return 0 if assessment['execution_integrity_passed'] else 1
    except BaseException as exc:
        agent.update(status='failed', error=repr(exc)); update()
        run.update(status='failed', error=repr(exc), traceback=traceback.format_exc(), finished_utc=datetime.now(timezone.utc).isoformat())
        save(out/'run.json', run)
        save(out/'qualification.json', dict(status='failed', execution_integrity_passed=False,
            error=repr(exc), attempted_native_calls=agent['attempted_native_calls'],
            physical_execution_qualified=False, new_biological_discovery_qualified=False,
            empirical_prediction_qualified=False, causal_agent_benefit_qualified=False))
        raise


if __name__ == '__main__': raise SystemExit(main())
