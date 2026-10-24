"""Freeze and assess an actual pre-physics biology preparation request.

This assesses only the completed local inference and request boundary. No
physical execution, useful experiment design or biological validity is implied.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT/'scripts'))
from labenv.biology_agent_audit import assess_initial_evidence, decision_messages
from labenv.quantized_cpu_inference import audit_wire


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--campaign', type=Path, required=True)
    parser.add_argument('--owner', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source, owner, out = args.campaign.resolve(), args.owner.resolve(), args.output.resolve()
    if not all(p.is_relative_to(ROOT/'reports') for p in (source, owner, out)):
        raise ValueError('Campaign, owner and review must remain under reports')
    out.mkdir(parents=True, exist_ok=False)
    checks, inputs = [], {}
    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))
    def identity():
        launch = json.loads((owner/'launch.json').read_text())
        if len(launch['jobs']) != 1:
            raise ValueError('Exact single owned supervisor required')
        job = launch['jobs'][0]
        proc = Path('/proc')/str(job['pid'])
        stat = (proc/'stat').read_text().rsplit(')', 1)[1].split()
        command = [s.decode() for s in (proc/'cmdline').read_bytes().split(b'\0') if s]
        if int(stat[19]) != job['start_ticks'] or command != job['command'] or stat[0] == 'Z':
            raise ValueError('Owned campaign process generation changed')
        return dict(pid=job['pid'], start_ticks=job['start_ticks'], command=command)
    before = identity()
    for name in ('run.json', 'agent.json', 'design.json', 'configuration.json', 'initial-public.json'):
        shutil.copy2(source/name, out/name)
    shutil.copytree(source/'inference', out/'inference')
    shutil.copytree(source/'frozen', out/'frozen')
    shutil.copy2(owner/'launch.json', out/'owner-launch.json')
    shutil.copy2(Path(__file__), out/'review-source.py')
    run = json.loads((out/'run.json').read_text())
    agent = json.loads((out/'agent.json').read_text())
    check('request_pending_before_any_new_observation', run['status'] == 'waiting_for_dependency_after_actual_agent_request'
          and run['new_simulated_preparations'] == run['new_empirical_experiments'] == 0
          and len(agent['decisions']) == 1 and len(agent['calls']) == 2
          and agent['decisions'][0]['status'] == 'selected' and agent['decisions'][0]['choice'] == 0
          and 'response' not in agent['decisions'][0] and agent['final'] is None)
    for name, sha in {**run['source_sha256'], **run['input_sha256']}.items():
        check('frozen_'+name, all(hashlib.sha256(p.read_bytes()).hexdigest() == sha for p in (ROOT/name, source/'frozen'/name, out/'frozen'/name)))
    for name, key in [('configuration.json', 'configuration_sha256'), ('design.json', 'design_sha256'), ('initial-public.json', 'initial_public_sha256')]:
        check('captured_'+name, hashlib.sha256((out/name).read_bytes()).hexdigest() == run[key])
    initial = json.loads((out/'initial-public.json').read_text())
    baseline = out/'frozen/reports/biology-fresh-repeats-002'
    with gzip.open(baseline/'episode-0.json.gz', 'rt') as stream:
        old_episode = json.load(stream)
    check('original_physical_source_plate_link', assess_initial_evidence(old_episode, json.loads((baseline/'measurement-0.json').read_text()), initial))
    decision = agent['decisions'][0]
    prompt = decision_messages(decision['observation'])
    first, second = agent['calls']
    check('exact_public_decision_and_actual_choice', first['messages'] == prompt and first['settings'] == dict(max_tokens=256)
          and second['messages'] == prompt+[dict(role='assistant', content=first['inference']['text']),
                                            dict(role='user', content='Choose one menu entry now. Return only {"choice": integer}.')]
          and second['settings'] == dict(max_tokens=64, allowed_outputs=[json.dumps(dict(choice=i)) for i in range(5)])
          and json.loads(second['inference']['text']) == dict(choice=0))
    wire = audit_wire(out/'inference', agent['calls'], model=agent['model'], revision=agent['revision'])
    (out/'wire-assessment.json').write_text(json.dumps(wire, indent=2)+'\n')
    check('actual_native_inference_wire', wire['execution_integrity_passed'])
    after = identity()
    check('exact_supervisor_stayed_live_during_capture', before == after)
    check('original_agent_and_phase_unchanged_during_capture', all((source/name).read_bytes() == (out/name).read_bytes() for name in ('run.json', 'agent.json')))
    for p in out.rglob('*'):
        if p.is_file():
            inputs[str(p.relative_to(out))] = hashlib.sha256(p.read_bytes()).hexdigest()
    passed = all(c['passed'] for c in checks)
    result = dict(status='request_integrity_verified' if passed else 'failed', execution_integrity_passed=passed,
                  actual_model_requested_independent_preparation=passed, completed_new_physical_preparations=0,
                  physical_repeat_execution_qualified=False, empirical_biology_qualified=False,
                  useful_experiment_design_qualified=False, checks=checks, input_sha256=inputs,
                  supervisor_before=before, supervisor_after=after, scope=__doc__)
    (out/'qualification.json').write_text(json.dumps(result, indent=2, allow_nan=False)+'\n')
    print(result['status'], len(checks), 'checks', flush=True)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
