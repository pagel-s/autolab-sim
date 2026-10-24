"""Actual bounded local-model decisions on blinded historical CFPS acquisitions.

No physical device job, new reaction or calibrated scientific prediction is
claimed. All choices, refusals, attempted calls and failures remain recorded.
"""
import argparse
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
from labenv.cfps_lysate_transfer_v1 import LysateTransferCampaign, TransferSources
from labenv.cfps_transfer_agent_v1 import ContextBoundedModel, project_public, selected_action, decision_messages, choice_messages
from labenv.cfps_transfer_agent_audit_v1 import MODEL, REVISION, audit_campaign, token_command
from labenv.owned_command import watch_parent, run_owned


def save(path, value):
    temp = path.with_suffix('.tmp'); temp.write_text(json.dumps(value, indent=2, allow_nan=False)+'\n'); temp.replace(path)


def main():
    watch_parent()
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', type=Path, required=True)
    p.add_argument('--service', type=Path, required=True)
    args = p.parse_args()
    out, service = args.output.resolve(), args.service.resolve()
    if not out.is_relative_to(ROOT/'reports') or not service.is_relative_to(ROOT/'reports'):
        p.error('Fresh recorded report/service paths required')
    out.mkdir(parents=True, exist_ok=False)
    sources = TransferSources(ROOT/'.cache/active_learning_cell_free')
    campaign = LysateTransferCampaign(sources, acquisition_budget=8)
    initial = campaign.observe()
    design = dict(schema_version='cfps-local-agent-design-1', acquisition_budget=8, decision_budget=14,
                  conditioning='AB', targets=['PS','DH5'], model_service=str(service), source_manifest_sha256=sources.manifest_sha256,
                  actual_actor=True, new_empirical_experiments=0, fresh_simulated_preparations=0, physical_execution=False)
    save(out/'design.json', design); save(out/'initial-public.json', initial)
    entries = ['scripts/run_cfps_transfer_agent_v1.py', 'scripts/review_cfps_transfer_agent_v1.py',
               'labenv/cfps_transfer_agent_v1.py', 'labenv/cfps_transfer_agent_audit_v1.py']
    paths = application_dependencies(ROOT, entries)
    paths += [ROOT/'vendor/llama.cpp-cpu/tools/server/server-context.cpp', ROOT/'vendor/llama.cpp-cpu/tools/server/README.md']
    def snapshot(path):
        name = str(path.relative_to(ROOT)); raw = path.read_bytes(); target = out/'frozen'/name
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
        return name, hashlib.sha256(raw).hexdigest()
    run = dict(status='frozen', coordinator_pid=os.getpid(), started_utc=datetime.now(timezone.utc).isoformat(),
        source_sha256=dict(snapshot(path) for path in paths),
        input_sha256=dict(snapshot(ROOT/'.cache/active_learning_cell_free'/v['member']) for v in sources.provenance.values()),
        design_sha256=hashlib.sha256((out/'design.json').read_bytes()).hexdigest(),
        initial_public_sha256=hashlib.sha256((out/'initial-public.json').read_bytes()).hexdigest(),
        physical_execution=False, new_empirical_experiments=0, fresh_simulated_preparations=0, scope=__doc__)
    save(out/'run.json', run)
    def guard():
        for name, sha in {**run['source_sha256'], **run['input_sha256']}.items():
            for path in (ROOT/name, out/'frozen'/name):
                if hashlib.sha256(path.read_bytes()).hexdigest() != sha: raise ValueError('Admitted source/input changed: '+name)
    model = None
    agent = dict(status='starting', model=MODEL, revision=REVISION, decisions=[], calls=[], final=None)
    def update():
        if model is not None: agent['calls'] = model.records
        agent['attempted_native_calls'] = len(list((out/'inference').glob('call-*/record.json')))
        save(out/'agent.json', agent)
    try:
        guard()
        model = ContextBoundedModel(service, out/'inference', root=ROOT, guard=guard, timeout=1800)
        if model.model_id != MODEL or model.revision != REVISION: raise ValueError('Pinned actual local30B required')
        run['status'] = 'running_actual_local_model'; save(out/'run.json', run)
        agent['status'] = 'running'; update()
        for index in range(14):
            guard(); before = campaign.observe(); projection = project_public(before)
            decision = dict(index=index, status='requesting', observation=before, projection=projection)
            agent['decisions'].append(decision); update()
            messages = decision_messages(projection, index, 14)
            rationale = model.infer(messages, max_tokens=192); update()
            choice = model.infer(choice_messages(messages, rationale['text']), max_tokens=64,
                                 allowed_outputs=[json.dumps(dict(choice=n)) for n in range(337)]); update()
            selected = json.loads(choice['text'])['choice']
            action = selected_action(before, selected, rationale['text'])
            response = campaign.apply(action)
            decision.update(status='completed', choice=selected, rationale=rationale['text'], action=action, response=response)
            update()
            if campaign.final is not None: break
        agent.update(status='completed', final=campaign.final, final_observation=campaign.observe(),
                     stopped_for='agent_finalized' if campaign.final is not None else 'decision_budget_exhausted')
        update()
        save(out/'transcript.json', dict(configuration=dict(acquisition_budget=8, conditioning='AB', targets=['PS','DH5']),
             initial_observation=initial, events=campaign.events, final_observation=campaign.observe()))
        token_owner = run_owned(token_command(out, service), out/'token-command', cwd=ROOT)
        if token_owner['returncode'] != 0 or token_owner['stopped'] is not True: raise RuntimeError('Actual all-call tokenizer review failed')
        guard(); run.update(status='completed_unassessed', finished_utc=datetime.now(timezone.utc).isoformat()); save(out/'run.json', run)
        assessment = audit_campaign(out); save(out/'qualification.json', assessment)
        return 0 if assessment['execution_integrity_passed'] else 1
    except BaseException as exc:
        update(); agent.update(status='failed', error=repr(exc)); update()
        run.update(status='failed', error=repr(exc), traceback=traceback.format_exc(), finished_utc=datetime.now(timezone.utc).isoformat())
        save(out/'run.json', run)
        save(out/'qualification.json', dict(status='failed', execution_integrity_passed=False, error=repr(exc),
             attempted_native_calls=agent['attempted_native_calls'], physical_execution_qualified=False,
             new_biological_discovery_qualified=False, empirical_prediction_qualified=False, causal_agent_benefit_qualified=False))
        raise


if __name__ == '__main__': raise SystemExit(main())
