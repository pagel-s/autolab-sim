"""Bind recorded-instrument observer evidence without claiming live or scientific success."""
import hashlib
import json
from pathlib import Path

from .room_pose_records import owned


SOURCES=(
    'scripts/check_room_instrument_observer.py',
    'labenv/room_instrument_observer.py','labenv/room_instrument_assessment.py',
    'labenv/room_live_observer.py','labenv/room_pose_records.py',
    'labenv/room_procedure_evidence.py','labenv/research_catalog.py',
    'viewer/room.js','viewer/room-evidence.js','viewer/room.html','viewer/room.css',
)


def assessment_bound(root,folder,report):
    root=Path(root).resolve()
    try:
        folder=owned(folder,root/'reports')
        if (report.get('status')!='passed' or report.get('workflow_qualification_inferred')is not False
                or report.get('error')is not None or not report.get('checks')
                or not all(c.get('passed')is True for c in report['checks'])
                or set(report.get('source_sha256',{}))!=set(SOURCES)
                or not report.get('input_sha256')):
            return False
        manifest_path=owned(root/'reports'/report['bundle']/'manifest.json',root/'reports')
        manifest=json.loads(manifest_path.read_text())
        if (type(report.get('instrument_worlds_inspected'))is not int
                or report['instrument_worlds_inspected']!=manifest['num_worlds']
                or report['instrument_worlds_inspected']<=0):
            return False
        if str(manifest_path.relative_to(root))not in report['input_sha256']:
            return False
        for name,digest in report['source_sha256'].items():
            current=owned(root/name,root)
            captured=owned(folder/Path(name).name,folder)
            if hashlib.sha256(current.read_bytes()).hexdigest()!=digest or hashlib.sha256(captured.read_bytes()).hexdigest()!=digest:
                return False
        for name,digest in report['input_sha256'].items():
            path=owned(root/name,root)
            if hashlib.sha256(path.read_bytes()).hexdigest()!=digest:
                return False
        return True
    except (OSError,ValueError,KeyError,TypeError):
        return False
