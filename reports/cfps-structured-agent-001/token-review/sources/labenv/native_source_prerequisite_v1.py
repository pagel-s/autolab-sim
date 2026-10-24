"""Freeze and freshly reassess the completed native source reference prerequisite.

No status-only JSON can substitute for the original two-world physical run.
All report files actually read by the independent reference auditor are retained;
external source/archive identities remain pinned originals, not duplicated labs.
"""
import hashlib
import json
from pathlib import Path

from integrations.arena.native_source_workflow_audit_v1 import audit as reference_audit


def _require(value, message):
    if not value: raise ValueError(message)


def _sha(path):
    with Path(path).open('rb') as stream: return hashlib.file_digest(stream, 'sha256').hexdigest()


def _bytes(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def _relative(value):
    _require(isinstance(value, str) and value and '\\' not in value and '\x00' not in value, 'Canonical relative evidence identity required')
    path = Path(value)
    _require(not path.is_absolute() and '..' not in path.parts and str(path) == value, 'Evidence path may not escape or normalize its boundary')
    return path


def _inside(root, name):
    path = (root/_relative(name)).resolve()
    _require(path.is_relative_to(root) and path.is_file(), 'Original evidence escaped its project boundary or is missing')
    return path


def _derive(root, report, owner_record):
    report, owner_record = Path(report).resolve(), Path(owner_record).resolve()
    _require(report.is_relative_to(root/'reports') and owner_record.is_relative_to(root/'reports')
             and owner_record.name == 'launch.json' and report != owner_record.parent,
             'Exact distinct retained source report and owner launch required')
    qualification = report/'qualification.json'
    saved = json.loads(qualification.read_bytes())
    needed = ('native_source_retrieval_workflow_qualified', 'physical_source_execution_integrity_qualified', 'published_source_lineage_qualified')
    _require(saved.get('status') == 'passed' and all(saved.get(k) is True for k in needed),
             'A completed qualified source reference is required before any model run')
    assessment = reference_audit(report, root, owner_record=owner_record)
    _require(assessment.get('status') == 'passed' and assessment.get('terminal_supervisor_qualified') is True
             and all(assessment.get(k) is True for k in needed)
             and assessment.get('native_elastic_assay_qualified') is False and assessment.get('new_material_response') is False,
             'Fresh independent physical/source/terminal-owner reference assessment failed')
    originals = {}
    report_relative = str(report.relative_to(root))
    for name, expected in assessment['input_sha256'].items():
        path = (report/_relative(name)).resolve()
        _require(path.is_relative_to(report) and path.is_file() and _sha(path) == expected, 'Audited report bytes changed or escaped')
        originals[str(path.relative_to(root))] = expected
    for name, expected in assessment['external_input_sha256'].items():
        path = _inside(root, name)
        _require(_sha(path) == expected, 'Audited external input changed')
        originals[str(path.relative_to(root))] = expected
    originals[str(qualification.relative_to(root))] = _sha(qualification)
    copied = {}
    for original, expected in originals.items():
        path = _inside(root, original)
        if path.is_relative_to(report):
            copied['source-prerequisites/report/'+str(path.relative_to(report))] = (original, expected)
    for path in (owner_record, owner_record.parent/'preterminal-live-generations.json', owner_record.parent/'command/owner.json'):
        relative = str(path.relative_to(root))
        _require(relative in originals and _sha(path) == originals[relative], 'Exact actual owner proof was not part of the independent readset')
        copied['source-prerequisites/owner/'+str(path.relative_to(owner_record.parent))] = (relative, originals[relative])
    _require(bool(originals) and bool(copied), 'Nonempty raw source/reference evidence closure required')
    return assessment, originals, copied


def capture_source_prerequisite(root, report, owner_record, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    report, owner_record = Path(report).resolve(), Path(owner_record).resolve()
    _require(output.is_relative_to(root/'reports') and not output.is_relative_to(report)
             and not report.is_relative_to(output) and not output.is_relative_to(owner_record.parent)
             and not owner_record.parent.is_relative_to(output),
             'Fresh model output must be separate from its source and owner evidence')
    _require(not (output/'source-prerequisite.json').exists() and not (output/'source-prerequisites').exists(),
             'Source prerequisite evidence must never replace an older attempt')
    assessment, originals, copies = _derive(root, report, owner_record)
    base = output/'source-prerequisites'; base.mkdir(parents=True, exist_ok=False)
    copied_hashes = {}
    for name, (original, expected) in copies.items():
        target = output/_relative(name); target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(_inside(root, original).read_bytes())
        _require(_sha(target) == expected, 'Retained source prerequisite copy changed while writing')
        copied_hashes[name] = expected
    rederived = 'source-prerequisites/rederived-audit.json'
    raw = _bytes(assessment); (output/rederived).write_bytes(raw)
    copied_hashes[rederived] = hashlib.sha256(raw).hexdigest()
    record = dict(schema_version='native-source-model-prerequisite-1', report=str(report.relative_to(root)),
        owner_record=str(owner_record.relative_to(root)), qualification_sha256=_sha(report/'qualification.json'),
        rederived_assessment_sha256=copied_hashes[rederived], original_sha256=originals, copied_sha256=copied_hashes)
    (output/'source-prerequisite.json').write_bytes(_bytes(record))
    _require(verify_source_prerequisite(root, output) == record, 'Source evidence changed during capture')
    return record


def verify_source_prerequisite(root, output):
    root, output = Path(root).resolve(), Path(output).resolve()
    _require(output.is_relative_to(root/'reports'), 'Owned source model output required')
    path = output/'source-prerequisite.json'; record = json.loads(path.read_bytes())
    _require(set(record) == {'schema_version', 'report', 'owner_record', 'qualification_sha256',
        'rederived_assessment_sha256', 'original_sha256', 'copied_sha256'}
        and record['schema_version'] == 'native-source-model-prerequisite-1', 'Exact typed source prerequisite manifest required')
    report = (root/_relative(record['report'])).resolve()
    owner = _inside(root, record['owner_record'])
    assessment, originals, copies = _derive(root, report, owner)
    _require(record['original_sha256'] == originals and record['qualification_sha256'] == originals[str((report/'qualification.json').relative_to(root))],
             'Every actual original source readset alias must remain bound')
    rederived = 'source-prerequisites/rederived-audit.json'
    expected_copies = {name: expected for name, (_, expected) in copies.items()}
    raw = _bytes(assessment); expected_copies[rederived] = hashlib.sha256(raw).hexdigest()
    _require(record['copied_sha256'] == expected_copies and record['rederived_assessment_sha256'] == expected_copies[rederived],
             'Copied evidence inventory or freshly rederived reference assessment changed')
    base = output/'source-prerequisites'
    _require(base.resolve() == base and base.is_dir(), 'Retained source directory cannot be a replacement symlink')
    for name, expected in expected_copies.items():
        relative = _relative(name); copied = (output/relative).resolve()
        _require(copied.is_relative_to(base) and copied.is_file()
                 and _sha(copied) == expected, 'Required retained source copy changed or escaped its own boundary')
    _require((output/rederived).read_bytes() == raw, 'Retained assessment differs from fresh independent raw evaluation')
    return record
