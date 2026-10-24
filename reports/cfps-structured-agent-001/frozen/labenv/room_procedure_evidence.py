"""Human observer bindings for recorded model procedures and client boundaries.

No model is called and no command is executed, repaired or scored here. A client
request, completed RPC, device result and scientific conclusion stay distinct.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

from .room_pose_records import owned


def evidence_input(root,name):
    """Reports and public experiment JSON only; no arbitrary repository reads."""
    root=Path(root).resolve();relative=Path(name)
    if relative.is_absolute()or '..'in relative.parts:raise ValueError('Evidence input escaped declared roots')
    if relative.parts[:1]==('reports',):return owned(root/relative,root/'reports')
    if relative.parts[:2]==('configs','experiments')and relative.suffix=='.json':
        return owned(root/relative,root/'configs/experiments')
    raise ValueError('Evidence input must be a report or public experiment JSON')


def observer_assessment_bound(root,data):
    """Current-source observer gate, including its public experiment bindings."""
    root=Path(root).resolve()
    if (data.get('status')!='passed'or data.get('workflow_qualification_inferred')is not False
            or not data.get('checks')or not all(c.get('passed')is True for c in data['checks'])):return False
    if not data.get('source_sha256')or not data.get('input_sha256'):return False
    for name,digest in data['source_sha256'].items():
        path=(root/name).resolve()
        if not path.is_relative_to(root)or hashlib.sha256(path.read_bytes()).hexdigest()!=digest:return False
    return all(hashlib.sha256(evidence_input(root,name).read_bytes()).hexdigest()==digest for name,digest in data['input_sha256'].items())


def export_procedure(root,physical):
    root=Path(root).resolve();physical=owned(physical,root/'reports')
    execution=physical.parent.parent;transfer=execution.parent
    if execution.name!='execution' or not(transfer/'authorship-audit.json').is_file():return None,{}
    from .room_probe_transfer import load_probed_plan,assert_bound_inputs
    report=json.loads((transfer/'qualification.json').read_text())
    probe=owned(root/report['source_probe'],root/'reports');context=load_probed_plan(probe,root)
    if (report['model']!=context['model']or report['model_revision']!=context['model_revision']
            or report['original_inputs_sha256']!=context['input_sha256']or report['new_inference_calls']!=0
            or report['reference_motion']is not True or report['rehearsal_benefit_established']is not False):
        raise ValueError('Recorded procedure identity or declared execution scope changed')
    bindings=dict(context['input_sha256']);assert_bound_inputs(root,bindings)
    for name in bindings:evidence_input(root,name)
    def read(path,expected=None):
        path=owned(path,root/'reports');raw=path.read_bytes();digest=hashlib.sha256(raw).hexdigest()
        if expected is not None and digest!=expected:raise ValueError('Changed frozen procedure input')
        bindings[str(path.relative_to(root))]=digest;return json.loads(raw)
    frozen=report['frozen_inputs_sha256']
    plan=read(transfer/'plan.json',frozen['plan.json'])
    execution_report=json.loads((execution/'qualification.json').read_text())
    delivered_plan=read(execution/'plan.json',execution_report['plan_sha256'])
    assessment=read(transfer/'authorship-audit.json',frozen['authorship-audit.json'])
    if (plan!=context['plan']or delivered_plan!=plan or assessment.get('status')!='passed'
            or not assessment.get('checks')or not all(c.get('passed')is True for c in assessment['checks'])
            or assessment.get('input_sha256')!=context['assessment']['input_sha256']):
        raise ValueError('Procedure no longer matches independently audited actual model authorship')
    evidence=dict(schema_version='audited-room-procedure-1',scope=__doc__,
        model=context['model'],model_revision=context['model_revision'],source_probe=context['probe'],
        procedure=deepcopy(plan),provenance_checks=len(context['assessment']['checks']),
        captured_provenance_checks=len(assessment['checks']),
        inference_stage='Recorded before this physical execution; no live model inference is implied',
        revision_input_includes_public_rehearsal=context['revision_from']is not None,
        new_inference_during_execution=False,shared_procedure_across_worlds=True,reference_motion=True,
        scientific_success_inferred=False,rehearsal_benefit_established=False,
        exact_delivery_requires_separate_physical_audit=True,input_sha256=bindings)
    return evidence,bindings


def client_boundaries(trace,procedure,world,epoch):
    """Project exact same-world plan prefixes; never infer a completed command."""
    if type(trace.get('world'))is not int or trace['world']!=world or trace.get('protocol_version')!=2:raise ValueError('Own-world client journal required')
    plan=procedure['procedure']['commands'];actions=[r for r in trace['events']if r.get('kind')=='action'and r.get('epoch')==epoch]
    if len(actions)>len(plan):raise ValueError('Client command count exceeds the bound procedure')
    result=[]
    for i,row in enumerate(actions):
        before=row['observation']
        if row['command']!=plan[i]or before['id']!=world or before['commands']!=plan[:i]or before['status']!='awaiting_action':
            raise ValueError('Client observation/command differs from exact model procedure prefix')
        episode=[e for e in before['observations']if e['type']=='episode']
        if len(episode)!=1 or episode[0]['epoch']!=epoch:raise ValueError('Client observation belongs to another epoch')
        entry=dict(index=i,command=deepcopy(row['command']),status='request_recorded',
            before_revision=before['revision'],after_revision=None,device_result=None,
            scientific_validity_inferred=False)
        if row['status']=='completed':
            after=row['next_observation'];results=[e for e in after['observations']if e['type']=='command_result']
            after_epoch=[e for e in after['observations']if e['type']=='episode']
            if (after['id']!=world or after['commands']!=plan[:i+1]or after['revision']<=before['revision']
                    or len(after_epoch)!=1 or after_epoch[0]['epoch']!=epoch or not results
                    or results[-1]['attempt_id']!=f'world-{world}-epoch-{epoch}-command-{i+1}'
                    or results[-1]['status']not in ('completed','refused')):
                raise ValueError('Fresh own-world native result boundary required')
            entry.update(status='native_result_recorded',after_revision=after['revision'],device_result=deepcopy(results[-1]))
        elif row['status']=='failed':entry.update(status='client_error',client_error=row.get('error'))
        elif row['status']!='requesting':raise ValueError('Unknown client boundary state')
        if row['status']!='completed'and i!=len(actions)-1:raise ValueError('Unfinished client request cannot precede another action')
        result.append(entry)
    return dict(world=world,epoch=epoch,commands=result,
        scope='Recorded client requests and fresh native command-result boundaries. Requesting does not establish delivery. Completed RPC may contain a refused device result. Physical audit and scientific scoring remain separate.')
