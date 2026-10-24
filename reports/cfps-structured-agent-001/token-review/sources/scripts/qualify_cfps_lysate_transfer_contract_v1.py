"""CPU contract fixture on pinned historical data, not an actual-agent experiment."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.cfps_lysate_transfer_v1 import LysateTransferCampaign, TransferSources
from labenv.cfps_lysate_transfer_audit_v1 import assess_transcript


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT/'reports') or output.exists():
        raise ValueError('Fresh report output required')
    output.mkdir(parents=True)
    sources = TransferSources(ROOT/'.cache/active_learning_cell_free')
    campaign = LysateTransferCampaign(sources)
    initial = campaign.observe()
    for context in campaign.targets:
        campaign.apply(dict(action='acquire_controls', context=context))
    # Descriptor-order fixture, deliberately not a scientific policy or winner.
    for recipe in sorted(sources.recipes)[:3]:
        for context in campaign.targets:
            campaign.apply(dict(action='acquire_recipe', context=context, recipe_id=recipe))
    campaign.apply(dict(action='analyze'))
    campaign.apply(dict(action='abstain', reason='CPU protocol fixture; no actual scientific actor was run.'))
    transcript = dict(configuration=dict(acquisition_budget=campaign.budget, conditioning=campaign.conditioning,
        targets=list(campaign.targets)), initial_observation=initial, events=campaign.events, final_observation=campaign.observe())
    report = assess_transcript(sources, transcript)
    report.update(actual_agent_run=False, fixture_policy='descriptor_order_then_abstain',
                  source_candidate_recipes=len(sources.recipes), source_excluded_groups=sources.exclusions,
                  recorded_utc=datetime.now(timezone.utc).isoformat())
    bindings = {}
    originals = {}
    for relative in ['labenv/cfps_lysate_transfer_v1.py', 'labenv/cfps_lysate_transfer_audit_v1.py',
                     'scripts/qualify_cfps_lysate_transfer_contract_v1.py', 'labenv/biology_repeat_validation.py']:
        path = ROOT/relative; target = output/'sources'/relative
        target.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(path, target)
        copied = str(target.relative_to(output))
        bindings[copied] = hashlib.sha256(path.read_bytes()).hexdigest()
        originals[copied] = relative
    for context, spec in sources.provenance.items():
        target = output/'historical-sources'/spec['member']; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/'.cache/active_learning_cell_free'/spec['member'], target)
        copied = str(target.relative_to(output))
        bindings[copied] = spec['sha256']
        originals[copied] = '.cache/active_learning_cell_free/'+spec['member']
    report['input_sha256'] = bindings
    report['original_source_paths'] = originals
    report['input_path_base'] = 'this report directory'
    for name, data in [('transcript.json', transcript), ('qualification.json', report)]:
        (output/name).write_text(json.dumps(data, indent=2, allow_nan=False)+'\n')
    print(json.dumps(dict(status=report['status'], checks=len(report['checks']), actual_agent_run=False,
                         recipes=len(sources.recipes), spent=campaign.spent, output=str(output))))
    return 0 if report['execution_integrity_passed'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
