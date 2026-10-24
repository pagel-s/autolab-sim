"""Unary abstention command over the unchanged full337 CFPS Gym actions.

The authored Gym reason belongs to the actual execution receipt, not a command
parameter or a model explanation. No choice, outcome or policy is filtered.
"""
from .cfps_action_codec_v1 import CFPSActionCodecV1


class CFPSActionCodecV2:
    def __init__(self, public):
        self._gym = CFPSActionCodecV1(public)

    def decode(self, index):
        original = self._gym.decode(index)
        return {'action': 'abstain'} if index == 336 else original

    def encode(self, command):
        if type(command) is dict and command.get('action') == 'abstain':
            if set(command) != {'action'} or type(command['action']) is not str:
                raise ValueError('Unary abstain has no reason or other parameters')
            return 336
        return self._gym.encode(command)

    def commands(self):
        return tuple(self.decode(index) for index in range(337))

    def executed_command(self, command):
        """Exact existing Gym receipt command, never attributed to the model."""
        return self._gym.decode(self.encode(command))
