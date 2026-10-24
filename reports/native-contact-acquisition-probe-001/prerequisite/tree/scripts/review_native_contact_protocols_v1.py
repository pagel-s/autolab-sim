"""Read-only CPU review of the completed native contact diagnostic.

Raw acquisition integrity, attributed-force numerical gates, force-history
qualification and complete-laboratory qualification remain separate. No GPU,
model inference or physical experiment is started by this command.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.contact_protocol_assessment_v1 import assess_contact_probe, digest, SOURCES
from labenv.owned_command import watch_parent


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe', type=Path, required=True)
    parser.add_argument('--owner-record', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(); out = args.output.resolve()
    if not out.is_relative_to(ROOT / 'reports'):
        parser.error('Owned report output required')
    out.mkdir(parents=True, exist_ok=False)
    sources = {}
    for name in sorted(SOURCES | {'labenv/contact_protocol_assessment_v1.py',
                                  'scripts/review_native_contact_protocols_v1.py'}):
        source = ROOT / name; target = out / 'sources' / name
        target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(source.read_bytes())
        sources[name] = digest(source)
    assessment = assess_contact_probe(ROOT, args.probe, owner_record=args.owner_record)
    unchanged = all(digest(ROOT / name) == sha == digest(out / 'sources' / name)
                    for name, sha in sources.items())
    if not unchanged:
        assessment.update(status='failed_raw_integrity', raw_integrity_verified=False,
                          qualified_protocol_ids=[], error='Independent reviewer source bytes changed')
    (out / 'assessment.json').write_text(json.dumps(assessment, indent=2, allow_nan=False) + '\n')
    report = dict(schema_version='native-contact-protocol-independent-review-1',
        reviewed_utc=datetime.now(timezone.utc).isoformat(), scope=__doc__,
        assessment=assessment, reviewer_source_sha256=sources, reviewer_sources_unchanged=unchanged,
        source_assessment_sha256=digest(out / 'assessment.json'),
        gpu_started=False, model_inference_started=False, full_native_lab_qualified=False)
    (out / 'qualification.json').write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')
    print(json.dumps(dict(status=assessment['status'], raw_integrity_verified=assessment['raw_integrity_verified'],
        qualified_protocol_ids=assessment['qualified_protocol_ids'], error=assessment.get('error'))))
    return 0 if assessment['raw_integrity_verified'] and unchanged else 1


if __name__ == '__main__': raise SystemExit(main())
