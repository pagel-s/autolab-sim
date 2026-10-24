"""Current-source readiness gates keep authorship, physics and science separate."""
import hashlib
import json
from pathlib import Path
from .scientific_program_author_audit import audit as audit_author
from .scientific_program_physical_audit import audit_run


def bound(root,path,digest):
    root=Path(root).resolve();path=Path(path).resolve()
    return path.is_relative_to(root)and path.is_file()and hashlib.sha256(path.read_bytes()).hexdigest()==digest


def author_bound(root,folder,data):
    root=Path(root).resolve();folder=Path(folder).resolve()
    try:
        if(not data.get('execution_integrity_passed')or data.get('program_authored')is not True
            or data.get('physical_execution_qualified')is not False or data.get('scientific_success_qualified')is not False
            or data.get('comparative_rehearsal_benefit_established')is not False or data.get('error')is not None):return False
        for name,sha in data['input_sha256'].items():
            if not bound(folder,folder/name,sha):return False
        for name,sha in data['reviewer_source_sha256'].items():
            if not bound(root,root/name,sha)or not bound(folder,folder/'reviewer-sources'/name,sha):return False
        if data['audit_source_sha256']!=hashlib.sha256((root/'labenv/scientific_program_author_audit.py').read_bytes()).hexdigest():return False
        observed=audit_author(folder)
        return all(data[k]==observed[k]for k in observed)
    except (OSError,ValueError,KeyError,TypeError):return False


def transfer_bound(root,folder,data):
    root=Path(root).resolve();folder=Path(folder).resolve()
    try:
        execution=folder/'execution';run=json.loads((folder/'run.json').read_text());session=json.loads((execution/'session/session.json').read_text())
        if(run['status']!='executed'or run['program_origin']!='model_authored'or run['physical_qualification']is not True
            or data.get('physical_execution_qualified')is not True or data.get('execution_integrity_passed')is not True
            or data.get('empirically_validated')is not False or data.get('comparative_rehearsal_benefit_established')is not False
            or session['status']!='completed'or session['returncode']!=0 or session['shutdown']['stopped']is not True):return False
        for name,sha in run['source_sha256'].items():
            if not bound(root,root/name,sha)or not bound(folder,folder/'sources'/name,sha):return False
        for name,sha in run['frozen_input_sha256'].items():
            if not bound(folder,folder/name,sha):return False
        review=folder/'frozen/author-review';review_data=json.loads((review/'audit.json').read_text())
        if not author_bound(root,review,review_data):return False
        program=json.loads((execution/'program.json').read_text())
        if program!=json.loads((review/'author/program.json').read_text()):return False
        if not any(n['kind']=='branch'for n in program['nodes'].values()):return False
        physical=json.loads((execution/'session/physical/qualification.json').read_text())
        if physical['num_envs']!=4 or physical['episodes_per_world']!=1:return False
        return audit_run(execution)==data
    except (OSError,ValueError,KeyError,TypeError):return False


def scientifically_valid_transfer(root,folder,data):
    return (transfer_bound(root,folder,data)and data.get('scientific_valid_episodes')==4
        and data.get('scientific_invalid_episodes')==data.get('scientific_unscored_episodes')==0
        and data.get('scientific_success_qualified')is True)
