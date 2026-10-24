"""Retain a complete old contact diagnostic as evidence, never qualification."""
import hashlib
import json
from pathlib import Path

from .contact_protocol_assessment_v1 import assess_contact_probe,SOURCES as OLD_PROBE_SOURCES


def sha(path):
    value=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):value.update(block)
    return value.hexdigest()


def inside(path,root):
    path=Path(path).resolve();path.relative_to(Path(root).resolve());return path


def observed_generation(observed,pid,start_ticks,command,root,*,parent_pid=None):
    if (not isinstance(observed,dict) or observed.get('pid')!=pid or observed.get('start_ticks')!=start_ticks
            or observed.get('command')!=command or observed.get('cwd')!=str(root) or observed.get('observed_live')is not True):
        raise ValueError('Independent reviewer generation lacks its actual preterminal host observation')
    for key in ('stat_before','stat_after'):
        raw=observed.get(key,'')
        if not isinstance(raw,str):raise ValueError('Raw independent reviewer host stat required')
        end=raw.rfind(')');fields=raw[end+2:].split()
        if (end<0 or len(fields)<20 or raw.split(' ',1)[0]!=str(pid) or fields[0]in('Z','X','x')
                or fields[19]!=str(start_ticks) or parent_pid is not None and fields[1]!=str(parent_pid)):
            raise ValueError('Independent reviewer raw host stat generation/parent binding changed')


def review_closure(root,probe,owner_record,review_folder,review_owner_record,assessment):
    """Bind completed independent112 code, exact command, inputs and receipt."""
    root=Path(root).resolve();probe=inside(probe,root/'reports');owner_record=inside(owner_record,root/'reports')
    review=inside(review_folder,root/'reports');record_path=inside(review_owner_record,root/'reports')
    assessment_path=inside(review/'assessment.json',review);qualification_path=inside(review/'qualification.json',review)
    saved=json.loads(assessment_path.read_bytes());envelope=json.loads(qualification_path.read_bytes())
    expected_sources=OLD_PROBE_SOURCES|{'labenv/contact_protocol_assessment_v1.py','scripts/review_native_contact_protocols_v1.py'}
    if (saved!=assessment or envelope.get('assessment')!=assessment
            or envelope.get('schema_version')!='native-contact-protocol-independent-review-1'
            or envelope.get('source_assessment_sha256')!=sha(assessment_path)
            or envelope.get('reviewer_sources_unchanged')is not True or envelope.get('gpu_started')is not False
            or envelope.get('model_inference_started')is not False or envelope.get('full_native_lab_qualified')is not False
            or set(envelope.get('reviewer_source_sha256',{}))!=expected_sources):
        raise ValueError('Exact completed independent review/assessment/source scope is absent')
    aliases={str(p.relative_to(root)):sha(p) for p in (assessment_path,qualification_path,record_path)}
    for name,expected in envelope['reviewer_source_sha256'].items():
        relative=Path(name)
        if relative.is_absolute() or '..'in relative.parts:raise ValueError('Canonical independent reviewer source path required')
        source=inside(root/relative,root);copied=inside(review/'sources'/relative,review/'sources')
        if sha(source)!=expected or sha(copied)!=expected:raise ValueError('Current or retained independent reviewer source changed')
        aliases[name]=expected;aliases[str(copied.relative_to(root))]=expected
    record=json.loads(record_path.read_bytes());jobs=record.get('jobs',[])
    if len(jobs)!=1:raise ValueError('One exact independent-review supervisor required')
    launch=jobs[0];command=launch.get('command',[])
    if (type(launch.get('pid'))is not int or launch['pid']<=0 or type(launch.get('start_ticks'))is not int or launch['start_ticks']<=0
            or not isinstance(command,list) or command.count('--')!=1):raise ValueError('Positive independent review supervisor generation required')
    child=[str(root/'vendor/IsaacLab/.venv/bin/python'),'-X','faulthandler','-u',str(root/'scripts/review_native_contact_protocols_v1.py'),
        '--probe',str(probe),'--owner-record',str(owner_record),'--output',str(review)]
    prefix=[str(root/'vendor/IsaacLab/.venv/bin/python'),'-X','faulthandler','-u',str(root/'scripts/run_owned_command.py'),
        '--output',str(record_path.parent/'command'),'--']
    if command!=prefix+child:raise ValueError('Independent review command/input/output binding changed')
    terminal_path=inside(record_path.parent/'command/owner.json',record_path.parent)
    terminal=json.loads(terminal_path.read_bytes())
    if (terminal.get('command')!=child or terminal.get('coordinator_pid')!=launch['pid']
            or terminal.get('status')!='exited' or terminal.get('returncode')!=0 or terminal.get('stopped')is not True
            or terminal.get('termination_signal') or terminal.get('interruption_signal')
            or type(terminal.get('owned_pid'))is not int or terminal['owned_pid']<=0
            or type(terminal.get('owned_start_ticks'))is not int or terminal['owned_start_ticks']<=0):
        raise ValueError('Independent review did not finish under its exact owned generation')
    aliases[str(terminal_path.relative_to(root))]=sha(terminal_path)
    proof_path=inside(record_path.parent/'preterminal-live-generations.json',record_path.parent)
    proof=json.loads(proof_path.read_bytes())
    observed_generation(proof.get('supervisor'),launch['pid'],launch['start_ticks'],command,root)
    observed_generation(proof.get('child'),terminal['owned_pid'],terminal['owned_start_ticks'],child,root,parent_pid=launch['pid'])
    snapshot=proof.get('child_owner_record',{})
    if (snapshot.get('status')!='running' or snapshot.get('coordinator_pid')!=launch['pid'] or snapshot.get('command')!=child
            or snapshot.get('owned_pid')!=terminal['owned_pid'] or snapshot.get('owned_start_ticks')!=terminal['owned_start_ticks']):
        raise ValueError('Independent review observed child-owner snapshot disagrees with its terminal generation')
    aliases[str(proof_path.relative_to(root))]=sha(proof_path)
    return dict(folder=str(review.relative_to(root)),owner_record=str(record_path.relative_to(root)),
        assessment_sha256=sha(assessment_path),qualification_sha256=sha(qualification_path),
        owner_record_sha256=sha(record_path),owner_terminal_sha256=sha(terminal_path),
        supervisor_pid=launch['pid'],supervisor_start_ticks=launch['start_ticks'],
        owned_pid=terminal['owned_pid'],owned_start_ticks=terminal['owned_start_ticks'],
        preterminal_host_observation_sha256=sha(proof_path),preterminal_generation_and_cwd_verified=True,
        reviewer_source_sha256=envelope['reviewer_source_sha256'],artifact_sha256=aliases,
        scope='Exact terminal CPU-only independent reviewer/input/source closure; no liveness or scientific force qualification inferred')


def freeze_protocol_baseline(root,probe,owner_record,out,*,review_folder,review_owner_record):
    root=Path(root).resolve();probe=inside(probe,root/'reports');out=inside(out,root/'reports')
    owner_record=inside(owner_record,root/'reports')
    if (out/'baseline-prerequisite.json').exists() or (out/'prerequisite').exists():raise ValueError('Refusing to overwrite actual prerequisite evidence')
    assessment=assess_contact_probe(root,probe,owner_record=owner_record)
    if (assessment.get('status')!='passed' or assessment.get('raw_integrity_verified')is not True
            or assessment.get('outer_ownership_verified')is not True
            or assessment.get('force_history_acquisition_qualified')is not False
            or assessment.get('qualified_protocol_ids')!=[]):
        raise ValueError('The exact complete old unqualified-force diagnostic must be independently reopened')
    review=review_closure(root,probe,owner_record,review_folder,review_owner_record,assessment)
    assessment_path=out/'baseline-independent-assessment.json'
    assessment_path.write_text(json.dumps(assessment,indent=2)+'\n')
    artifacts=[]
    aliases=dict(assessment['raw_artifact_sha256'])
    for name,expected in review['artifact_sha256'].items():
        if name in aliases and aliases[name]!=expected:raise ValueError('Independent review and raw evidence source identities disagree')
        aliases[name]=expected
    for name,expected in sorted(aliases.items()):
        relative=Path(name)
        if relative.is_absolute() or '..'in relative.parts:raise ValueError('Canonical actual diagnostic artifact path required')
        source=inside(root/relative,root);target=out/'prerequisite'/'tree'/relative
        if sha(source)!=expected:raise ValueError('Actual baseline changed before retention')
        target.parent.mkdir(parents=True,exist_ok=True)
        with source.open('rb') as incoming,target.open('xb') as outgoing:
            for block in iter(lambda:incoming.read(1024*1024),b''):outgoing.write(block)
        if sha(target)!=expected:raise ValueError('Retained actual diagnostic bytes changed')
        artifacts.append(dict(original_path=name,copied_path=str(target.relative_to(out)),sha256=expected))
    if not artifacts:raise ValueError('Complete actual baseline raw closure required')
    receipt=dict(schema_version='native-contact-acquisition-baseline-1',baseline=str(probe.relative_to(root)),
        owner_record=str(owner_record.relative_to(root)),owner_record_sha256=sha(owner_record),
        assessment_path='baseline-independent-assessment.json',assessment_sha256=sha(assessment_path),
        raw_integrity_verified=True,inherited_force_history_acquisition_qualified=False,
        inherited_numerical_profile_qualified=False,full_native_lab_qualified=False,artifacts=artifacts,independent_review=review,
        scope='Complete old runtime/control raw evidence only. Its force/work channel is unqualified. Public notify may change effective solve history; no sensor-only cross-run causal inference.')
    (out/'baseline-prerequisite.json').write_text(json.dumps(receipt,indent=2)+'\n')
    return receipt


def verify_protocol_baseline(root,out,expected_receipt_sha256):
    root=Path(root).resolve();out=inside(out,root/'reports');path=out/'baseline-prerequisite.json'
    if sha(path)!=expected_receipt_sha256:raise ValueError('Typed acquisition baseline receipt changed')
    receipt=json.loads(path.read_bytes())
    if (receipt.get('schema_version')!='native-contact-acquisition-baseline-1' or receipt.get('raw_integrity_verified')is not True
            or receipt.get('inherited_force_history_acquisition_qualified')is not False
            or receipt.get('inherited_numerical_profile_qualified')is not False or receipt.get('full_native_lab_qualified')is not False
            or not receipt.get('artifacts') or receipt.get('assessment_path')!='baseline-independent-assessment.json'):
        raise ValueError('Runtime-only typed prerequisite scope is absent')
    assessment_path=inside(out/receipt['assessment_path'],out)
    if sha(assessment_path)!=receipt['assessment_sha256']:raise ValueError('Independently reconstructed baseline assessment changed')
    assessment=json.loads(assessment_path.read_bytes());expected=dict(assessment['raw_artifact_sha256'])
    review=receipt.get('independent_review')
    if not isinstance(review,dict):raise ValueError('Independent completed112 review binding is absent')
    current_review=review_closure(root,root/receipt['baseline'],root/receipt['owner_record'],root/review['folder'],root/review['owner_record'],assessment)
    if current_review!=review:raise ValueError('Independent112 review/input/source binding changed')
    expected.update(review['artifact_sha256'])
    if len(receipt['artifacts'])!=len(expected):raise ValueError('A baseline raw artifact was omitted')
    seen=set()
    for item in receipt['artifacts']:
        name=item['original_path'];relative=Path(name)
        if name in seen or relative.is_absolute() or '..'in relative.parts:raise ValueError('Canonical unique retained artifact paths required')
        seen.add(name);copied=Path('prerequisite')/'tree'/relative
        if item['copied_path']!=str(copied) or expected.get(name)!=item['sha256']:raise ValueError('Baseline artifact identity changed')
        if sha(inside(root/relative,root))!=item['sha256'] or sha(inside(out/copied,out/'prerequisite'/'tree'))!=item['sha256']:
            raise ValueError('Original or retained baseline artifact bytes changed')
    return receipt
