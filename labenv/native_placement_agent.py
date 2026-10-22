"""Native image-conditioned scientific control with physical loading recovery.

The same projection removes exact positions and low-level deposit events in
every case. Initial case-specific evidence is the actual camera imagery. Later
instrument measurements/refusals remain public. All nine commands stay available.
"""
from copy import deepcopy
import json

from .native_agent import command_menu
from .native_visual_agent import NativeVisualScientificAgent


def placement_command_menu(world,revision):
    commands=command_menu(0,0)+[dict(action='recenter_on_balance')]
    offset=(world+revision)%len(commands)
    return commands[offset:]+commands[:offset]


def placement_observation(public):
    projected=deepcopy(public)
    projected['observations']=[row for row in projected['observations'] if row['type']!='deposit']
    for row in projected['observations']:
        if row.get('quality') is not None:row['quality'].pop('sample_position_m',None)
    return projected


class NativePlacementVisualAgent(NativeVisualScientificAgent):
    def menu(self,observation):return placement_command_menu(self.world,observation['revision'])

    def report_metadata(self):
        return dict(agent_kind='native_placement_visual',
            syntax_assistance='All nine rotating entries available, including premature acceptance, unsafe loads and physical regrasp; no recovery mask.',
            observation_projection='Uniformly omit deposit events and exact sample positions. Raw API observations remain separately recorded; model uses the projected observations and actual own-world camera bytes.')

    def messages(self,observation,menu,history):
        projected=placement_observation(observation)
        messages=super().messages(projected,menu,history)
        apparatus=json.loads(messages[1]['content'])
        apparatus['actions']['recenter_on_balance']=('Physically regrasp and reseat the specimen at the instrument loading position. '
            'Requires a docked robot and specimen within its bounded capture volume. It invalidates previous mass and assay; '
            'it does not lower the separate fixture support or acquire a measurement.')
        apparatus['spatial_observation_contract']=('Use the actual views to assess placement relative to the balance pan. '
            'Exact positions and low-level handoff records are omitted uniformly from public model inputs. '
            'You do not receive case parameters, true mass or evaluation labels. Choose any listed operation; no recovery sequence is mandatory.')
        messages[1]['content']=json.dumps(apparatus)
        return messages
