"""Read-only postterminal review of corrected native contact-force acquisitions.

No GPU simulation, inference or experimental action is started. A complete raw
assessment can pass while every numerical profile remains rejected. Same-state
force-path verification does not establish that notifying the upstream solver
is a sensor-only change relative to a different earlier simulation.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.contact_acquisition_assessment_v1 import assess_acquisition_probe,SOURCES,digest,confined
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner

REVIEWER_SOURCES=SOURCES|{'labenv/contact_acquisition_assessment_v1.py',
    'labenv/contact_acquisition_law_assessment_v1.py','scripts/review_native_contact_acquisition_v1.py'}


def main():
    watch_parent();parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--probe',type=Path,required=True)
    parser.add_argument('--owner-record',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    a=parser.parse_args();out=confined(a.output,ROOT/'reports')
    probe=confined(a.probe,ROOT/'reports');owner=confined(a.owner_record,ROOT/'reports')
    out.mkdir(parents=True,exist_ok=False);sources={}
    def save(name,value):
        path=out/name;tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(value,indent=2,allow_nan=False)+'\n');tmp.replace(path)
    for name in sorted(REVIEWER_SOURCES):
        raw=(ROOT/name).read_bytes();dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
        sources[name]=digest(ROOT/name)
    def guard():
        return all(digest(ROOT/name)==sha==digest(out/'sources'/name)for name,sha in sources.items())
    save('run.json',dict(status='waiting_for_exact_probe_owner',probe=str(probe.relative_to(ROOT)),
        owner_record=str(owner.relative_to(ROOT)),reviewer_source_sha256=sources,
        gpu_started=False,model_inference_started=False,scope=__doc__))
    wait_for_owner(owner,on_observation=lambda value:save('dependency.json',value))
    if not guard():raise ValueError('Independent acquisition reviewer sources changed while waiting')
    assessment=assess_acquisition_probe(ROOT,probe,owner_record=owner)
    unchanged=guard()
    if not unchanged:
        assessment.update(status='failed_raw_integrity',raw_integrity_verified=False,
            force_history_acquisition_qualified=False,qualified_protocol_ids=[],error='Independent reviewer source changed')
    save('assessment.json',assessment)
    report=dict(schema_version='native-contact-acquisition-independent-review-1',scope=__doc__,
        reviewed_utc=datetime.now(timezone.utc).isoformat(),assessment=assessment,
        reviewer_source_sha256=sources,reviewer_sources_unchanged=unchanged,
        source_assessment_sha256=digest(out/'assessment.json'),gpu_started=False,model_inference_started=False,
        full_native_lab_qualified=False,material_empirically_validated=False)
    save('qualification.json',report)
    print(json.dumps(dict(status=assessment['status'],raw_integrity_verified=assessment['raw_integrity_verified'],
        force_history_acquisition_qualified=assessment['force_history_acquisition_qualified'],
        qualified_protocol_ids=assessment['qualified_protocol_ids'],error=assessment.get('error'))))
    return 0 if unchanged and assessment['raw_integrity_verified']else 1


if __name__=='__main__':raise SystemExit(main())
