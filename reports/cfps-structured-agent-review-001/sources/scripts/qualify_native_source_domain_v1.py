"""Exercise actual published data through the new scientific domain on CPU.

Assigned masses in these arithmetic checks are fixtures, not native sensor/body
readbacks. This preflight qualifies source-domain wiring only: no physical
execution, simulation fidelity, model decision or successful laboratory.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.native_recorded_compression_v1 import (
    source_specimen_contract,retrieve_recorded_batch,ARCHIVE,ARCHIVE_SHA256)
from labenv.native_measurement_domain_v1 import RecordedCompressionDomain


def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--specimens',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args();out=args.output.resolve();out.relative_to(ROOT/'reports')
    out.mkdir(parents=True,exist_ok=False)
    specimens_path=args.specimens.resolve();specimens_path.relative_to(ROOT)
    (out/'specimens.json').write_bytes(specimens_path.read_bytes())
    specimens=json.loads((out/'specimens.json').read_bytes())
    names=['scripts/qualify_native_source_domain_v1.py','scripts/recorded_materials.py',
           'labenv/native_recorded_compression_v1.py','labenv/native_measurement_domain_v1.py',
           'labenv/native_recorded_process.py','labenv/native_specimens.py','labenv/room_scientific.py',
           'labenv/native_source_skill_protocol_v1.py','labenv/native_skill_protocol.py']
    sources={}
    for name in names:
        target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes((ROOT/name).read_bytes());sources[name]=sha(target)
    contract=source_specimen_contract(specimens);domain=RecordedCompressionDomain(specimens,out)
    checks={'actual_archive_matches_author_pin':sha(ARCHIVE)==ARCHIVE_SHA256}
    results=[]
    for world,row in enumerate(specimens['specimens']):
        job=f'world-{world}-epoch-1-job-1'
        parameters=dict(specimen_id=row['id'],world=world,epoch=1,native_job_id=job,
            compression_source=row['compression'],actual_body_mass_kg=row['mass_kg'],
            handling_dimensions_m=contract['handling_dimensions_m'])
        assay=retrieve_recorded_batch([parameters],contract,out/f'batch-{world:03d}',artifact_root=out)[0]
        args_eval=dict(assay=assay,support_revision=1,body_mass_kg=row['mass_kg'],world=world,epoch=1,job_id=job)
        correct=domain.evaluate(mass_measurement=dict(kg=row['mass_kg'],revision=1),**args_eval)
        wrong=domain.evaluate(mass_measurement=dict(kg=.5*row['mass_kg'],revision=1),**args_eval)
        public=domain.public_projection(assay)
        prefix=f'world-{world}:'
        checks[prefix+'source_bound_arithmetic_valid']=correct['source_binding_verified'] and correct['scientifically_valid']
        checks[prefix+'biased_fixture_not_silently_repaired']=wrong['scientifically_valid'] is False and wrong['measured_mass_kg']==.5*row['mass_kg']
        checks[prefix+'historical_energy_preserved']=public['energy_J']==correct['author_reported_energy_J']==assay['author_reported_energy_J']
        checks[prefix+'specific_energy_uses_acquired_denominator']=wrong['accepted_score_J_per_kg']==2*correct['accepted_score_J_per_kg']
        wire=json.dumps(public)
        checks[prefix+'public_projection_excludes_private_source_and_mass']=not any(key in wire for key in (
            'recorded_mass_kg','private_source_parameters','source_result_artifact','source_parameters_artifact','accepted_score_J_per_kg','scientifically_valid'))
        for name,mutation in [('epoch',dict(epoch=2)),('wrong_body',dict(body_mass_kg=row['mass_kg']*1.1))]:
            try:domain.evaluate(mass_measurement=dict(kg=row['mass_kg'],revision=1),**{**args_eval,**mutation})
            except ValueError:checks[prefix+name+'_refused']=True
            else:checks[prefix+name+'_refused']=False
        changed=deepcopy(assay);changed['author_reported_energy_J']+=1.
        try:domain.evaluate(mass_measurement=dict(kg=row['mass_kg'],revision=1),**{**args_eval,'assay':changed})
        except ValueError:checks[prefix+'changed_source_energy_refused']=True
        else:checks[prefix+'changed_source_energy_refused']=False
        results.append(dict(world=world,public=public,fixture_correct=correct,fixture_biased=wrong,
            scope='Assumed masses for arithmetic/lineage checks only; no physics or sensor readback'))
    checks['original_and_copied_sources_unchanged']=all(sha(ROOT/name)==digest and sha(out/'sources'/name)==digest for name,digest in sources.items())
    checks['original_specimens_unchanged']=sha(specimens_path)==sha(out/'specimens.json')
    report=dict(schema_version='native-source-domain-preflight-1',status='passed'if all(checks.values())else'failed_checks',
        scope=__doc__,checks=checks,source_domain_wiring_qualified=all(checks.values()),
        source_sha256=sources,archive_sha256=ARCHIVE_SHA256,
        original_specimens=dict(path=str(specimens_path.relative_to(ROOT)),sha256=sha(specimens_path)),
        physical_execution_qualified=False,native_source_retrieval_workflow_qualified=False,
        native_elastic_assay_qualified=False,new_material_response=False,model_selected_recovery=False,results=results)
    (out/'qualification.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    print(report['status'],len(checks),'CPU source-domain checks')
    return 0 if all(checks.values())else 1


if __name__=='__main__':raise SystemExit(main())
