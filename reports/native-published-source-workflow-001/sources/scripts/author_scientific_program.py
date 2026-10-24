"""Author a bounded public-observation program with the owned local CPU model.

Archived physical evidence may be inspected at the model's choice. Separate
cases are frozen before inference and never included in the authoring context.
This is authoring/inference evidence, not new physical rehearsal or execution.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import traceback
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.remote_model import RemoteTextModel
from labenv.room_agent import room_task
from labenv.room_device_contracts import operation_contracts
from labenv.room_revision_context import load_revision_context
from labenv.room_revision_split import validate_transfer
from labenv.scientific_program_author import ScientificProgramAuthor,program_task

MODEL='qwen3-4b-instruct-cpu-fp32';REVISION='cdbee75f17c01a7cc42f958dc650907174af0554'


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--endpoint',default='http://127.0.0.1:8796/v1');p.add_argument('--owner-record',type=Path,default=ROOT/'reports/development-owned-cpu-model-002/launch.json')
    p.add_argument('--revision-from',type=Path,default=ROOT/'reports/native-room-probe-transfer-003/execution')
    p.add_argument('--evaluation-cases',type=Path,default=ROOT/'configs/experiments/room-program-v1-evaluation.json')
    p.add_argument('--presentation',choices=('workspace-1','workspace-2','workspace-3'),default='workspace-1');a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),*(ROOT/'labenv'/name for name in ('scientific_program.py','scientific_program_author.py','scientific_program_format.py','remote_model.py','model_choice.py',
        'room_agent.py','room_device_contracts.py','room_planning.py','room_revision_context.py','room_revision_split.py','room_scientific.py','native_scientific_plan.py','native_control_audit.py','native_session_control.py','owned_command.py'))]
    hashes={}
    for path in sources:
        name=str(path.relative_to(ROOT));dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);raw=path.read_bytes();dest.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
    context=load_revision_context(a.revision_from,ROOT);physical=json.loads((a.revision_from/'session/physical/qualification.json').read_text())
    reserved_raw=a.evaluation_cases.read_bytes();reserved=json.loads(reserved_raw);lineage=validate_transfer(physical['physical_cases'],reserved,'revealed_evaluation')
    (out/'reserved-evaluation-cases.json').write_bytes(reserved_raw)
    task=program_task(context['network'])
    for name,value in [('task.json',task),('previous-plan.json',context['previous']),('public-evidence.json',context['rehearsal']),('case-lineage.json',lineage)]:
        (out/name).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
    owner_raw=a.owner_record.read_bytes();owner=json.loads(owner_raw)['jobs'][0]
    def verify_owner():
        proc=Path('/proc')/str(owner['pid']);stat=(proc/'stat').read_text().rsplit(')',1)[1].split();command=[v.decode()for v in(proc/'cmdline').read_bytes().split(b'\0')if v]
        if int(stat[19])!=owner['start_ticks']or command!=owner['command']or stat[0]=='Z':raise RuntimeError('Owned CPU model supervisor generation changed')
    verify_owner()
    with urlopen(a.endpoint.removesuffix('/v1')+'/health',timeout=10)as response:health=json.load(response)
    if health.get('status')!='ready'or health.get('model')!=MODEL or health.get('revision')!=REVISION or health.get('tensor_devices')!=['cpu']or health.get('cuda_initialized')is not False or health.get('parameter_dtypes')!=['torch.float32']:
        raise ValueError('Exact offline CPU deployment required')
    (out/'initial-model-health.json').write_text(json.dumps(health,indent=2)+'\n');(out/'model-owner-record.json').write_bytes(owner_raw)
    frozen={name:hashlib.sha256((out/name).read_bytes()).hexdigest()for name in ('reserved-evaluation-cases.json','task.json','previous-plan.json','public-evidence.json','case-lineage.json','initial-model-health.json','model-owner-record.json')}
    report=dict(status='frozen_before_inference',scope=__doc__,started_utc=datetime.now(timezone.utc).isoformat(),model=MODEL,model_revision=REVISION,
        deployment='CPU FP32; distinct from earlier CPU BF16 and NF4 GPU agents',public_presentation=a.presentation,source_sha256=hashes,input_sha256=context['input_sha256'],frozen_input_sha256=frozen,
        evaluation_cases_passed_to_model=False,physical_execution=False,new_physical_rehearsal=False,scientific_validity_evaluated=False,comparative_rehearsal_benefit_established=False)
    def save():
        temp=out/'run.tmp';temp.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');temp.replace(out/'run.json')
    def guard():
        verify_owner()
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in hashes.items()):raise RuntimeError('Authoring sources changed')
        if any(hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha for name,sha in frozen.items()):raise RuntimeError('Frozen author inputs changed')
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in context['input_sha256'].items()):raise RuntimeError('Original physical evidence changed')
    save()
    try:
        report['status']='authoring';save();guard()
        author=ScientificProgramAuthor(RemoteTextModel(a.endpoint,MODEL,key_environment='AUTOLAB_LOCAL_NO_KEY',timeout=1800),out/'author.json',task,context['previous'],context['rehearsal'],presentation=a.presentation)
        program=author.run();(out/'program.json').write_text(json.dumps(program,indent=2,allow_nan=False)+'\n');guard()
        report.update(status='authored',program_sha256=hashlib.sha256((out/'program.json').read_bytes()).hexdigest(),has_observation_branches=author.report['has_observation_branches'])
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save()


if __name__=='__main__':main()
