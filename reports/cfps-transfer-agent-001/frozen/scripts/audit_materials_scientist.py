"""Audit actual LLM acquisition, checkpoint calls and coupled physical campaign.

Run audit_adaptive_materials.py on RUN/campaign first. This audit does not score
the correctness of free-text explanations or establish an acquisition advantage.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.materials_campaign import MaterialsCampaign, RecordedMaterialsBackend
from labenv.materials_scientist_audit import audit_selections, calls_match_service
from labenv.native_control_audit import source_snapshots_intact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('run', type=Path)
    args = parser.parse_args()
    folder = args.run
    checks = []
    consumed = set()

    def read(name):
        consumed.add(name)
        return json.loads((folder / name).read_text())

    def check(name, value):
        checks.append(dict(name=name, passed=bool(value)))

    try:
        root = read('qualification.json')
        summary = read('campaign/qualification.json')
        scientist = read('campaign/scientist.json')
        physical_audit = read('campaign/campaign-audit.json')
        runtime = read('model/runtime.json')
        for name, data in (('.', root), ('campaign', summary)):
            check(name + '_sources_intact', source_snapshots_intact(folder / name, data['source_sha256']))
            consumed.update(str(Path(name) / f) for f in data['source_sha256'])
        check('completed_owned_physical_and_model_processes', root['status'] == summary['status'] == 'completed'
              and root['model_shutdown']['stopped'] and root['worker_shutdown']['stopped'])
        check('physical_source_measurement_and_score_audit', physical_audit['status'] == 'passed'
              and all(c['passed'] for c in physical_audit['checks']))
        for name, digest in physical_audit.get('input_sha256', {}).items():
            path = Path('campaign') / name
            consumed.add(str(path))
            check('physical_audit_binding_' + name, (folder / path).resolve().is_relative_to(folder.resolve())
                  and hashlib.sha256((folder / path).read_bytes()).hexdigest() == digest)
        consumed.add('campaign/campaign-evidence.json.gz')
        evidence = json.loads(gzip.decompress((folder / 'campaign/campaign-evidence.json.gz').read_bytes()))
        campaign = MaterialsCampaign(RecordedMaterialsBackend(), split=summary['split'], seed=summary['seed'],
                                    budget=summary['budget'], candidate_count=summary['candidate_count'])
        selected = [r['action']['candidate'] for r in evidence['trace'] if r['action']['action'] == 'select']
        checks.extend(audit_selections(summary, scientist, campaign.observe()['candidates'], selected))
        campaign.close()
        consumed.add('model/calls.jsonl')
        served = [json.loads(r) for r in (folder / 'model/calls.jsonl').read_text().splitlines() if r.strip()]
        check('pinned_actual_checkpoint_stopped', runtime['status'] == 'stopped'
              and runtime['model'] == root['model'] == summary['model']
              and runtime['revision'] == root['model_revision'] == summary['model_revision'] == scientist['model_revision'])
        hashes = {'source.py': runtime['source_sha256'], 'gpu_lease.py': runtime['gpu_lease_source_sha256'],
                  'choice_reasoning.py': runtime['reasoning_helper_sha256']}
        consumed.update('model/' + n for n in hashes)
        check('actual_model_service_sources_intact', source_snapshots_intact(folder / 'model', hashes))
        check('actual_model_responses_and_usage_match', calls_match_service(scientist, served)
              and runtime['calls'] == len(served))
        result = dict(status='passed' if all(c['passed'] for c in checks) else 'failed', checks=checks, scope=__doc__,
                      input_sha256={n: hashlib.sha256((folder / n).read_bytes()).hexdigest() for n in sorted(consumed)})
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        result = dict(status='failed', error=repr(exc), checks=checks + [dict(name='complete_readable_model_campaign', passed=False)])
    sources = [Path(__file__), *(ROOT / 'labenv' / n for n in ('materials_scientist_audit.py', 'materials_acquisition.py', 'materials_campaign.py', 'native_control_audit.py'))]
    out = folder / 'scientist-auditor'
    out.mkdir(exist_ok=True)
    result['audit_sources_sha256'] = {}
    for source in sources:
        raw = source.read_bytes()
        (out / source.name).write_bytes(raw)
        result['audit_sources_sha256'][source.name] = hashlib.sha256(raw).hexdigest()
    (folder / 'scientist-audit.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(dict(status=result['status'], checks=len(result['checks']),
        failed=[c['name'] for c in result['checks'] if not c['passed']], error=result.get('error'))))
    return 0 if result['status'] == 'passed' else 1


if __name__ == '__main__':
    sys.exit(main())
