"""Bind biology characterization evidence without promoting empirical fidelity."""
import hashlib
import json
from pathlib import Path

SOURCES=('scripts/qualify_biology_matched_audit.py','labenv/biology_matched_audit.py',
         'labenv/biology_repeat_validation.py','labenv/biology_matched_assessment.py')


def assessment_bound(root,folder,report):
    root=Path(root).resolve();folder=Path(folder).resolve()
    def owned(path,parent):
        path=path.resolve()
        if not path.is_relative_to(parent)or not path.is_file():raise ValueError('Missing or escaping matched biology evidence')
        return path
    def matches(path,digest):return hashlib.sha256(path.read_bytes()).hexdigest()==digest
    try:
        if (not folder.is_relative_to(root/'reports')or report.get('status')!='passed'
                or report.get('empirical_generalization_qualified')is not False or report.get('physical_execution_qualified')is not False
                or len(report.get('checks',[]))!=12 or not all(c.get('passed')is True for c in report['checks'])
                or set(report.get('source_sha256',{}))!=set(SOURCES)or not report.get('original_input_sha256')):return False
        for name,digest in report['source_sha256'].items():
            if not matches(owned(root/name,root),digest)or not matches(owned(folder/Path(name).name,folder),digest):return False
        study=(root/report['original_study']).resolve()
        if not study.is_relative_to(root/'reports'):return False
        for name,digest in report['original_input_sha256'].items():
            if not matches(owned(study/name,study),digest):return False
        baseline=owned(folder/'baseline-audit.json',folder)
        if not matches(baseline,report['baseline_audit_sha256']):return False
        audit=json.loads(baseline.read_text());config=json.loads(owned(study/'config.json',study).read_text())
        if (audit.get('status')!='characterization_verified_empirically_unqualified'or audit.get('error')is not None
                or audit.get('execution_integrity_passed')is not True or audit.get('empirical_generalization_qualified')is not False
                or audit.get('physical_execution_qualified')is not False or not audit.get('checks')
                or not all(c.get('passed')is True for c in audit['checks'])or not audit.get('input_sha256')
                or audit.get('audit_source_sha256')!=report['source_sha256']['labenv/biology_matched_audit.py']
                or not matches(owned(root/'configs/biology.matched-panels.json',root),hashlib.sha256((study/'config.json').read_bytes()).hexdigest())):return False
        required={'study.json','config.json','recorded-reader-acquisitions.json','recorded-reader-units.json'}
        for cohort in config['cohorts']:
            required.update(cohort['lysate']+'/'+name for name in ('matrix.json','simulated-readouts.jsonl.gz','parameters.json','rereads.json','predictive-panel.json'))
        if not required<=set(audit['input_sha256']):return False
        for name,digest in audit['input_sha256'].items():
            if report['original_input_sha256'].get(name)!=digest or not matches(owned(study/name,study),digest):return False
        producer=json.loads((study/'study.json').read_text())
        for name,digest in producer['source_sha256'].items():
            if not matches(owned(study/Path(name).name,study),digest):return False
            # The finished producer used its captured auditor. A fresh independent
            # assessment may strengthen that auditor without changing the study.
            if name!='labenv/biology_matched_audit.py'and not matches(owned(root/name,root),digest):return False
        return True
    except (OSError,ValueError,KeyError,TypeError):return False
