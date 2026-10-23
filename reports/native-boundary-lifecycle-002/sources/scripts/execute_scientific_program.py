"""Freeze and execute a declared reference or model-authored native program.

Source, case and scene admission precede GPU acquisition. A failed model program
is never replaced by the engineering reference. Independent qualification remains
separate from a clean execution or archived specimen.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.room_worlds import load_bundle
from labenv.scientific_program import validate_program
from labenv.scientific_program_session import execute
from labenv.scientific_program_author_audit import audit as audit_author
from labenv.scientific_program_physical_audit import audit_run


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    source=p.add_mutually_exclusive_group(required=True);source.add_argument('--reference-program',type=Path);source.add_argument('--author',type=Path)
    p.add_argument('--reference-cases',type=Path);p.add_argument('--author-review',type=Path);p.add_argument('--world-bundle',type=Path,required=True);p.add_argument('--after-owner-record',type=Path);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);frozen=out/'frozen';frozen.mkdir();author_input={}
    if a.author:
        if a.author_review is None:p.error('Model execution requires an independent author wire review')
        reviewed=audit_author(a.author_review)
        if reviewed.get('program_authored')is not True:raise ValueError('Independent actual-model program authorship must pass')
        owner=json.loads((a.author/'run.json').read_text())
        if owner['status']!='authored'or hashlib.sha256((a.author/'program.json').read_bytes()).hexdigest()!=owner['program_sha256']:
            raise ValueError('Completed exact model-authored program required')
        program_raw=(a.author/'program.json').read_bytes();cases_raw=(a.author/'reserved-evaluation-cases.json').read_bytes();origin='model_authored'
        authored=json.loads((a.author/'author.json').read_text())
        if authored.get('status')!='authored'or authored.get('program')!=json.loads(program_raw):raise ValueError('Program differs from the authoring journal')
        for name in ['run.json','author.json','program.json','reserved-evaluation-cases.json']:
            if(a.author/name).read_bytes()!=(a.author_review/'author'/name).read_bytes():raise ValueError('Review belongs to a different author/program/reservation')
        shutil.copytree(a.author_review,frozen/'author-review')
        for name in ['run.json','author.json','case-lineage.json']:
            raw=(a.author/name).read_bytes();(frozen/name).write_bytes(raw);author_input[str((a.author/name).resolve().relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
    else:
        if a.reference_cases is None:p.error('Reference execution needs its own declared cases')
        program_raw=a.reference_program.read_bytes();cases_raw=a.reference_cases.read_bytes();origin='reference'
        if json.loads(cases_raw)['split']!='development':raise ValueError('Engineering reference must use declared development cases')
    program=json.loads(program_raw);validate_program(program);(frozen/'program.json').write_bytes(program_raw);(frozen/'cases.json').write_bytes(cases_raw)
    bundle=load_bundle(a.world_bundle,len(json.loads(cases_raw)['cases']));target=frozen/'worlds';shutil.copytree(a.world_bundle.resolve().parent,target)
    names=('scientific_program.py','scientific_program_session.py','scientific_program_client.py','scientific_program_audit.py','scientific_program_physical_audit.py',
        'scientific_program_author_audit.py','scientific_program_author.py','scientific_program_format.py','room_revision_context.py','room_revision_split.py','room_agent.py','room_device_contracts.py','room_planning.py','remote_model.py','model_choice.py',
        'room_plan_audit.py','native_support_audit.py','spatial_fem.py','architected_geometry.py','room_architectures.py',
        'native_session_client.py','room_worlds.py','room_scientific.py','native_scientific_plan.py','native_session_control.py','native_control_audit.py','gpu_lease.py','owned_job_dependency.py','owned_command.py')
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in names)];hashes={}
    for path in sources:
        name=str(path.relative_to(ROOT));dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);raw=path.read_bytes();dest.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
    files={str(path.relative_to(out)):hashlib.sha256(path.read_bytes()).hexdigest()for path in frozen.rglob('*')if path.is_file()}
    report=dict(status='frozen',started_utc=datetime.now(timezone.utc).isoformat(),program_origin=origin,source_sha256=hashes,frozen_input_sha256=files,
        author_input_sha256=author_input,physical_qualification=False,scientific_validity_claimed=False,comparative_rehearsal_benefit_established=False,scope=__doc__)
    def save():
        temp=out/'run.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(out/'run.json')
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in hashes.items()):raise RuntimeError('Queued/executing program sources changed')
        if any(hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha for name,sha in files.items()):raise RuntimeError('Frozen program/cases/room bytes changed')
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in author_input.items()):raise RuntimeError('Original authoring evidence changed')
    save()
    try:
        if a.after_owner_record:
            report['status']='waiting_for_dependency';save()
            def observe(value):report['dependency']=value;save()
            wait_for_owner(a.after_owner_record,on_observation=observe)
        guard();report['status']='running';save()
        result=execute(out/'execution',program,frozen/'cases.json',target/a.world_bundle.name,origin=origin,cameras=True)
        guard();assessment=audit_run(out/'execution')
        (out/'execution/program-audit.json').write_text(json.dumps(assessment,indent=2)+'\n')
        report.update(status='executed',execution_status=result['status'],physical_qualification=assessment['physical_execution_qualified'],
            independent_audit_status=assessment['status'],scientific_valid_episodes=assessment.get('scientific_valid_episodes'),
            scientific_invalid_episodes=assessment.get('scientific_invalid_episodes'),scientific_unscored_episodes=assessment.get('scientific_unscored_episodes'))
        if not assessment['execution_integrity_passed']:raise RuntimeError('Independent native program qualification failed; retain original execution evidence')
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save()


if __name__=='__main__':main()
