"""Actual-model program authorship with agent-selected public record inspection.

Inspection reopens released historical sensor records, not a fresh physical
rehearsal. The model selects every inspection and authors its program unchanged.
Syntax validation never repairs a program or supplies a diagnostic policy.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import time

from .model_choice import parse_model_choice
from .native_control_audit import contains_private_fields
from .scientific_program import program_contract,validate_program
from .scientific_program_format import program_json_schema
from .room_agent import room_task
from .room_device_contracts import operation_contracts


def program_task(network):
    task=room_task(network)
    task['balance_port']=network['transfer']['destination']
    task['operation_contracts']=operation_contracts(task)
    task['scope']='Author a bounded observation-dependent device program. Reference odometry/IK performs the explicitly selected motion skills. This does not establish learned control or scientific success.'
    return task


class ScientificProgramAuthor:
    def __init__(self,model,output,task,previous,public_evidence,*,max_decisions=8,presentation='workspace-1'):
        if presentation not in('workspace-1','workspace-2','workspace-3'):raise ValueError('Explicit author workspace version required')
        if type(max_decisions)is not int or not 1<=max_decisions<=16:raise ValueError('Explicit bounded authoring budget required')
        if contains_private_fields(task)or contains_private_fields(public_evidence):raise ValueError('Only public device contracts and released observations may reach authoring')
        worlds=public_evidence.get('worlds')
        if not isinstance(worlds,list)or not worlds or any(w.get('id')!=i for i,w in enumerate(worlds)):raise ValueError('Ordered public rehearsal records required')
        self.model=model;self.output=Path(output);self.task=deepcopy(task);self.previous=deepcopy(previous);self.evidence=deepcopy(public_evidence);self.limit=max_decisions;self.presentation=presentation
        if self.output.exists():raise ValueError('Fresh authoring journal required')
        self.report=dict(schema_version='scientific-program-author-1',status='authoring',scope=__doc__,max_decisions=max_decisions,
            decisions=[],inspection_receipts=[],physical_execution=False,scientific_validity_evaluated=False,comparative_rehearsal_benefit_established=False)
        if presentation!='workspace-1':self.report['public_presentation']=presentation
        self.view=None

    def save(self):
        temp=self.output.with_suffix('.tmp');temp.write_text(json.dumps(self.report,indent=2,allow_nan=False)+'\n');temp.replace(self.output)

    def infer(self,row,messages,**settings):
        call=dict(messages=deepcopy(messages),settings=settings,status='requesting');row['calls'].append(call);self.save();started=time.monotonic()
        try:
            result=self.model.infer(messages,**settings);call.update(status='completed',inference=result);return result
        except BaseException as exc:call.update(status='failed',error=repr(exc));raise
        finally:call['wall_seconds']=time.monotonic()-started;self.save()

    def run(self):
        self.output.parent.mkdir(parents=True,exist_ok=True);self.save()
        try:
            for revision in range(self.limit):
                archival_workspace=self.presentation in('workspace-2','workspace-3')
                read_tool='read_archived_record'if archival_workspace else'inspect_released_world'
                submit_tool='submit_complete_program'if archival_workspace else'propose_program'
                menu=[dict(tool=read_tool,world=i)for i in range(len(self.evidence['worlds']))]+[dict(tool=submit_tool)]
                offset=revision%len(menu);menu=menu[offset:]+menu[:offset]
                context=dict(task=self.task,program_contract=program_contract(),previous_executed_plan=self.previous,
                    evidence_role='Earlier revealed evaluation reused as developmental evidence; original split preserved.',
                    available_record_count=len(self.evidence['worlds']),last_requested_public_record=deepcopy(self.view),
                    history=[dict(selected=r['selected'],explanation=r.get('explanation'))for r in self.report['decisions']if 'selected'in r],
                    decisions_remaining=self.limit-revision,choices=dict(enumerate(menu)),
                    scope='Author a complete procedure from initial balance delivery in a fresh laboratory. No commands execute during authorship. Inspection supplies only the exact public record you select. True masses, support configurations, evaluation cases and scores are unavailable. A current observation is not automatically scientifically valid.')
                if archival_workspace:
                    device={key:deepcopy(self.task[key])for key in ('goal','apparatus','ports','routes','balance_port','compression_port','archive_port','target_strain','supported_strain','syntax','operation_contracts')if key in self.task}
                    read_counts={str(i):sum(r['world']==i for r in self.report['inspection_receipts'])for i in range(len(self.evidence['worlds']))}
                    last_receipt=self.report['inspection_receipts'][-1]if self.report['inspection_receipts']else None
                    if last_receipt is not None:last_receipt={k:deepcopy(v)for k,v in last_receipt.items()if k!='record'}
                    context=dict(workspace=dict(stage='AUTHORING_A_PROGRAM',required_artifact='Complete scientific-program-1 JSON for future execution',
                        program_submitted=False,lab_commands_executed_here=0,new_measurements_acquired_here=0,
                        read_archived_record='Return one immutable record of a finished earlier experiment. This does not operate a device. Reading the same world again returns identical old evidence.',
                        submit_complete_program='Write and submit the complete executable program. This does not run it. No program is inserted when the tool budget expires.'),
                        public_device_contract=device,program_contract=program_contract(),previous_executed_plan=self.previous,
                        evidence_role='Earlier revealed evaluation reused as developmental evidence; no new laboratory execution during this authoring stage.',
                        archived_record_read_counts=read_counts,last_read_receipt=deepcopy(last_receipt),last_requested_archived_record=deepcopy(self.view),
                        tool_history=context['history'],decisions_remaining=self.limit-revision,choices=dict(enumerate(menu)),
                        excluded_information='True masses, support configurations, evaluation cases and scientific scores are not supplied.')
                if self.presentation=='workspace-3':
                    context['output_json_schema']=program_json_schema()
                    context['json_structure']='nodes is an OBJECT keyed by named string IDs, never a list. entry, next, if_true and if_false are string IDs of existing nodes. command and condition are nested JSON OBJECTS, never quoted JSON strings. Comparisons include the exact declared unit; availability conditions omit value/unit. Choose the sequence, branches, thresholds and budgets yourself.'
                messages=[dict(role='system',content='Author a bounded scientific device program using public observations and device contracts. Choose your own diagnostics, conditions and operations. Inspect available evidence if useful. No action is inserted or repaired for you. Give only brief public explanations when requested.'),dict(role='user',content=json.dumps(context))]
                row=dict(context=deepcopy(context),choices=deepcopy(menu),calls=[],status='requesting');self.report['decisions'].append(row);self.save()
                explanation_prompt=('In one or two sentences, explain whether you need to read an OLD archived record or submit the PROGRAM you are writing. You are not operating a robot or acquiring a new sensor reading now.'if archival_workspace else'In one or two sentences, explain your next tool choice and the public evidence you need. This is a public explanation, not a device command.')
                explanation=self.infer(row,messages+[dict(role='user',content=explanation_prompt)],max_tokens=128)
                row['explanation']=explanation['text'];self.save()
                selected=self.infer(row,messages+[dict(role='assistant',content=explanation['text']),dict(role='user',content='Choose one numbered tool. Return only {"choice": <integer>}. Your choice is used unchanged.')],
                    max_tokens=64,allowed_outputs=[json.dumps(dict(choice=i))for i in range(len(menu))])
                raw=parse_model_choice(selected['text'],range(len(menu)))
                if set(raw)!={'choice'}:raise ValueError('Exact tool-choice object required')
                choice=deepcopy(menu[raw['choice']]);row.update(status='selected',selected=choice);self.save()
                if choice['tool']==read_tool:
                    self.view=deepcopy(self.evidence['worlds'][choice['world']]);receipt=dict(decision=revision,world=choice['world'],record=deepcopy(self.view))
                    if archival_workspace:receipt.update(record_sha256=hashlib.sha256(json.dumps(self.view,sort_keys=True,separators=(',',':')).encode()).hexdigest(),immutable_archived_record=True,new_lab_measurement=False,previous_reads=sum(r['world']==choice['world']for r in self.report['inspection_receipts']))
                    self.report['inspection_receipts'].append(receipt);self.save();continue
                format_reminder=' Follow output_json_schema: named nodes OBJECT, string references, nested command/condition OBJECTS and exact units. Write compact JSON.'if self.presentation=='workspace-3'else''
                proposal=self.infer(row,messages+[dict(role='assistant',content=explanation['text']),dict(role='user',content='You selected '+submit_tool+'. Return exactly one JSON scientific-program-1 object with entry, max_steps, max_commands and nodes as specified in program_contract. Use the public device-command syntax and choose your own branching procedure. No markdown, additional fields, Python, fallback, repair or second proposal. This entire program replaces the previous procedure for a fresh laboratory.'+format_reminder)],max_tokens=2048)
                program=json.loads(proposal['text']);validate_program(program)
                self.report.update(status='authored',program=deepcopy(program),has_observation_branches=any(n['kind']=='branch'for n in program['nodes'].values()));self.save();return program
            raise ValueError('Author exhausted its tool-choice budget; no program was inserted')
        except BaseException as exc:self.report.update(status='failed',error=repr(exc));self.save();raise
