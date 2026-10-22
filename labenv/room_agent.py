"""Independent public-context command selection for furnished material labs.

The model chooses every released device/transfer command after the initial
automatic balance delivery; reference skills execute motion.
All menu entries stay available, including premature acceptance, wrong-port
transfers and an out-of-domain strain. No recovery mask or fallback is inserted.
"""
from copy import deepcopy
import json
from .native_agent import NativeScientificAgent
from .native_control_audit import contains_private_fields
from .room_planning import public_task
from .room_decision_workspace import PRESENTATIONS,actor_messages


def room_task(network):
    task=public_task(network)
    task['scope']='Independent per-step scientific commands in one furnished native world and epoch. Motion uses reference odometry/IK. Not learned control, empirical material calibration or demonstrated rehearsal benefit.'
    task['commands']['withdraw_support']='Command the separate fixture to its absolute parked position. Actual support movement invalidates earlier mass/assay observations. An observed already-parked no_effect leaves their freshness unchanged; it does not invent missing measurements.'
    task['commands']['accept_result']='Accept the current mass and assay, then physically archive. Premature acceptance is selectable and refused; no automatic recovery is inserted. Acceptance alone does not establish scientific validity or the requested target strain.'
    task['uncertainty']='True mass, support configuration, other rooms and evaluator outcomes are hidden. This live episode has no rehearsal credit. Device refusals are public observations; no replacement policy repairs your commands.'
    if contains_private_fields(task):raise ValueError('Only public device capabilities may reach the room agent')
    return task


def command_menu(task,world,revision):
    commands=[dict(action='accept_result'),dict(action='weigh'),dict(action='inspect_support'),dict(action='withdraw_support'),
        *[dict(action='move_sample',destination=port) for port in task['ports']],
        *[dict(action='spatial_compression',strain=strain) for strain in (.05,.08,.25)]]
    offset=(world+revision)%len(commands)
    return commands[offset:]+commands[:offset]


def public_messages(observation,task,menu,history,*,presentation='structured-json-1'):
    if presentation not in PRESENTATIONS:raise ValueError('Unknown public presentation')
    if presentation in ('evidence-ledger-2','evidence-ledger-3','evidence-ledger-4','evidence-ledger-5','evidence-ledger-6'):return actor_messages(observation,task,menu)
    episode=next(o for o in observation['observations'] if o['type']=='episode')
    if contains_private_fields(observation):raise ValueError('Private evaluator fields are not public observations')
    packet=dict(task=deepcopy(task),observation=deepcopy(observation),previous_public_decisions=deepcopy(history[-8:]),
        command_budget_remaining=episode['command_budget']-len(observation['commands']),
        budget_contract='Every attempted device or transfer command consumes one unit, including refusals. Exhaustion ends the episode unscored. Every menu choice remains available; no acceptance or recovery is added automatically.',
        grammar_assistance='Numbered choices supply syntax only. Wrong device states and out-of-domain requests remain selectable and are evaluated by the instrument. Numbering rotates independently of the measurements.',
        choices={i:c for i,c in enumerate(menu)})
    return [dict(role='system',content='Operate your own scientific laboratory using its released observations and public device capabilities. Protect the experimental conclusion. Do not claim access to hidden mass, evaluator scores, other laboratories or unobserved facts.'),
        dict(role='user',content=json.dumps(packet))]


class NativeRoomScientificAgent(NativeScientificAgent):
    def __init__(self,*args,network,presentation='structured-json-1',**kwargs):
        if presentation not in PRESENTATIONS:raise ValueError('Unknown public presentation')
        self.presentation=presentation
        self.task=room_task(network)
        super().__init__(*args,**kwargs)

    def menu(self,observation):return command_menu(self.task,self.world,observation['revision'])

    def messages(self,observation,menu,history):return public_messages(observation,self.task,menu,history,presentation=self.presentation)

    def report_metadata(self):
        return dict(agent_interface='native-room-agent-1',public_task=deepcopy(self.task),public_presentation=self.presentation,
            syntax_assistance='All public room command choices selectable; rotating numbering; no scientific fallback, repair or retry')
