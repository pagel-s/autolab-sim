"""Construct fresh native instruments only from independently reopened protocols.

No current diagnostic is presumed to pass. A frozen independent assessment and
the exact outer owned-process receipt are mandatory. The fresh assessment must
reconstruct every declared protocol/profile before one is eligible for use.
"""
from copy import deepcopy
from dataclasses import dataclass
import hashlib
import importlib.metadata
import json
from pathlib import Path

from .contact_protocol_v1 import protocol_spec

PARAMETERS=('dimensions_m','mass_kg','young_pa','poisson','max_strain','cells')
RUNTIME={'newton':'1.5.2','warp-lang':'1.16.0'}


def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _bounded(root,path):
    value=Path(path).resolve();value.relative_to(root/'reports');return value


def load_qualified_contact_profile(root,probe,assessment_file,owner_record,protocol_id,*,
                                   expected_qualification_sha256=None,expected_assessment_sha256=None,runtime=None):
    root=Path(root).resolve();probe=_bounded(root,probe)
    assessment_file=_bounded(root,assessment_file);owner_record=_bounded(root,owner_record)
    qualification_path=probe/'qualification.json';admission_path=probe/'admission.json'
    qualification_sha=_sha(qualification_path);assessment_sha=_sha(assessment_file)
    if expected_qualification_sha256 is not None and qualification_sha!=expected_qualification_sha256:
        raise ValueError('Contact-protocol qualification changed after configuration')
    if expected_assessment_sha256 is not None and assessment_sha!=expected_assessment_sha256:
        raise ValueError('Independent contact-protocol assessment changed after configuration')
    qualification=json.loads(qualification_path.read_bytes());admission=json.loads(admission_path.read_bytes())
    spec=protocol_spec(protocol_id)
    if qualification.get('status')!='passed' or protocol_id not in qualification.get('qualified_protocol_ids',[]):
        raise ValueError('A failed or ineligible contact protocol cannot construct an instrument')
    if qualification.get('full_native_lab_qualified')is not False:
        raise ValueError('A numerical protocol receipt cannot qualify the whole laboratory')
    document=json.loads(assessment_file.read_bytes());stored=document.get('assessment',document)
    from .contact_protocol_assessment_v1 import assess_contact_probe
    fresh=assess_contact_probe(root,probe,owner_record=owner_record)
    if fresh!=stored:
        raise ValueError('Independent assessment differs from freshly reconstructed raw evidence')
    if (fresh.get('schema_version')!='contact-protocol-independent-assessment-1'
            or fresh.get('status')!='passed' or fresh.get('raw_integrity_verified')is not True
            or protocol_id not in fresh.get('qualified_protocol_ids',[])):
        raise ValueError('Actual independent raw/owned/numerical protocol qualification is absent')
    actual_runtime=runtime or {name:importlib.metadata.version(name) for name in RUNTIME}
    if actual_runtime!=RUNTIME or admission.get('runtime')!=RUNTIME:raise ValueError('Exact qualified native runtime required')
    inputs_path=probe/'loaded-inputs.json'
    if _sha(inputs_path)!=admission.get('input_batch_sha256'):raise ValueError('Actual loaded diagnostic inputs changed')
    jobs=json.loads(inputs_path.read_bytes())['inputs']
    from .spatial_process_protocol_v1 import validate_job
    for job in jobs:validate_job(job)
    if len(jobs)!=2 or len({j['specimen_id'] for j in jobs})!=2:
        raise ValueError('Two distinct actual loaded reference jobs required')
    physical={name:deepcopy(jobs[0][name]) for name in PARAMETERS}
    if any({name:j[name] for name in PARAMETERS}!=physical for j in jobs):raise ValueError('Reference jobs used different physics')
    aliases=dict(fresh['raw_artifact_sha256'])
    for path in (qualification_path,admission_path,inputs_path,assessment_file,owner_record):
        aliases[str(path.relative_to(root))]=_sha(path)
    if not aliases:raise ValueError('Independent raw-evidence closure required')
    for name,expected in aliases.items():
        relative=Path(name)
        if relative.is_absolute() or '..'in relative.parts:raise ValueError('Canonical raw-evidence path required')
        actual=(root/relative).resolve();actual.relative_to(root)
        if _sha(actual)!=expected:raise ValueError('Independent original raw artifact changed')
    return dict(schema_version='native-qualified-contact-profile-1',probe=str(probe.relative_to(root)),
        assessment_file=str(assessment_file.relative_to(root)),assessment_sha256=assessment_sha,
        owner_record=str(owner_record.relative_to(root)),owner_record_sha256=_sha(owner_record),
        qualification_sha256=qualification_sha,admission_sha256=_sha(admission_path),
        input_batch_sha256=admission['input_batch_sha256'],loading_protocol=spec,physical_parameters=physical,
        runtime=deepcopy(RUNTIME),substeps=64,solver_iterations=96,contact_penalty=1e6,
        numerical_contact_protocol_qualified=True,full_native_lab_qualified=False,raw_artifact_sha256=aliases,
        scope='Independently reopened bounded synthetic contact-control profile; fresh loaded solve required for every assay; no empirical fidelity')


def require_qualified_contact_jobs(profile,jobs):
    from .spatial_process_protocol_v1 import validate_job
    if (profile.get('schema_version')!='native-qualified-contact-profile-1'
            or profile.get('numerical_contact_protocol_qualified')is not True
            or profile.get('full_native_lab_qualified')is not False
            or profile.get('runtime')!=RUNTIME or profile.get('substeps')!=64
            or profile.get('solver_iterations')!=96 or profile.get('contact_penalty')!=1e6):
        raise ValueError('Explicit bounded independent contact profile required')
    if profile['loading_protocol']!=protocol_spec(profile['loading_protocol']['protocol_id']):
        raise ValueError('Fresh assay machine protocol changed')
    if not isinstance(jobs,list) or not 1<=len(jobs)<=2:raise ValueError('Bounded one/two-world fresh instrument jobs required')
    for job in jobs:
        validate_job(job)
        if {name:job[name] for name in PARAMETERS}!=profile['physical_parameters']:
            raise ValueError('Fresh loaded mass/geometry/material/strain differs from qualified physics')
    if len({j['specimen_id'] for j in jobs})!=len(jobs):raise ValueError('Independent fresh specimen IDs required')
    return deepcopy(jobs)


@dataclass(frozen=True)
class QualifiedContactInstrumentFactory:
    root:Path
    probe:Path
    assessment_file:Path
    owner_record:Path
    protocol_id:str
    qualification_sha256:str
    assessment_sha256:str

    def __call__(self,**kwargs):
        profile=load_qualified_contact_profile(self.root,self.probe,self.assessment_file,self.owner_record,self.protocol_id,
            expected_qualification_sha256=self.qualification_sha256,expected_assessment_sha256=self.assessment_sha256)
        from .room_contact_protocol_instrument_v1 import ContactProtocolRoomInstrument
        return ContactProtocolRoomInstrument(contact_profile=profile,**kwargs)
