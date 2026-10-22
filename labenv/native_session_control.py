"""Independent native laboratory episodes, public refusals and terminal rewards.

Reset requests are legal only at episode boundaries. The simulator alone applies
them to physics. Observations keep the five-field public envelope; terminal
evaluation is a separate post-episode interface, never a sensor observation.
"""
from copy import deepcopy
import time
import math

from .native_control import NativeScientificControl
from .native_scientific_plan import compile_plan, public_rehearsal_evidence

TERMINAL = frozenset(('archived', 'science_completed', 'budget_exhausted', 'aborted'))


class NativeSessionControl(NativeScientificControl):
    protocol_version = 2
    scope = __doc__

    def __init__(self, count, max_commands=20, max_episodes=1, session_id=None,*,compiler=None,evidence=None):
        if type(max_commands) is not int or not 1 <= max_commands <= 20:
            raise ValueError('Command budget must be 1..20')
        if type(max_episodes) is not int or not 1 <= max_episodes <= 64:
            raise ValueError('Episode cap must be 1..64')
        super().__init__(count, max_commands)
        self.max_episodes = max_episodes
        self.session_id = session_id
        self.results = {}
        self.compiler=compiler or compile_plan
        self.evidence=evidence or public_rehearsal_evidence
        for w in self.worlds:
            w.update(epoch=0, pending_reset=False, pending_abort=None,
                     terminal_ack=False, terminal_since=None)

    def project(self, world, events):
        return self.evidence(dict(control_protocol_version=2,
            worlds=[dict(id=world, events=events)]))['worlds'][0]['observations']

    def ready(self, world, events, cameras=None):
        public = self.project(world, events)
        with self.lock:
            w = self._world(world)
            if w['status'] not in ('transporting', 'executing'):
                raise ValueError('Cannot publish a second action boundary')
            exhausted = len(w['commands']) >= self.max_commands
            w.update(status='executing' if exhausted else 'awaiting_action',
                     revision=w['revision'] + 1, observations=public,
                     cameras=deepcopy(cameras or {}))
            return not exhausted

    def submit(self, world, revision, command):
        # Per-operation syntax assistance does not prescribe a complete plan.
        # All attempts consume budget, including refusals and early acceptance.
        compiled = self.compiler(dict(schema_version='native-scientific-plan-1', commands=
            [command] if command.get('action') == 'accept_result' else [command, dict(action='accept_result')]))[0]
        with self.lock:
            w = self._world(world)
            if type(revision) is not int or revision != w['revision']:
                raise ValueError('Stale observation revision')
            if w['status'] != 'awaiting_action' or w['pending'] is not None:
                raise ValueError('World is not ready for an action')
            if len(w['commands']) >= self.max_commands:
                raise ValueError('Scientific command budget exhausted')
            w['commands'].append(deepcopy(command))
            compiled['attempt_id'] = f'world-{world}-epoch-{w["epoch"]}-command-{len(w["commands"])}'
            w.update(pending=compiled, status='executing')
            return dict(world=world, epoch=w['epoch'], accepted_revision=revision,
                        command_number=len(w['commands']), attempt_id=compiled['attempt_id'])

    def abort(self, world, revision, reason):
        if reason not in ('policy_error', 'operator_abort', 'agent_timeout'):
            raise ValueError('Unknown bounded abort reason')
        with self.lock:
            w = self._world(world)
            if type(revision) is not int or revision != w['revision'] or w['status'] != 'awaiting_action':
                raise ValueError('Abort requires the current released scientific action boundary')
            w.update(status='executing', pending_abort=reason)
            return dict(world=world, epoch=w['epoch'], accepted_revision=revision)

    def take_abort(self, world):
        with self.lock:
            w = self._world(world)
            reason, w['pending_abort'] = w['pending_abort'], None
            return reason

    def finish(self, world, events, *, stage, operational_success, scientifically_valid,
               status=None, reason=None, monitored_contact_N=0.):
        public = self.project(world, events)
        if status is None:
            status = 'archived' if stage == 'workflow' else 'science_completed'
        if status not in TERMINAL:
            raise ValueError('Explicit terminal status required')
        if type(operational_success) is not bool or (scientifically_valid is not None and type(scientifically_valid) is not bool):
            raise ValueError('Explicit operational/scientific outcomes required')
        if type(monitored_contact_N) not in (int,float) or not math.isfinite(monitored_contact_N) or monitored_contact_N<0:
            raise ValueError('Finite nonnegative monitored contact required')
        with self.lock:
            w = self._world(world)
            key = (world, w['epoch'])
            if key in self.results:
                raise ValueError('Episode already finalized')
            terminal = status in ('archived', 'science_completed')
            result = dict(world=world, epoch=w['epoch'], terminated=terminal, truncated=not terminal,
                operational_success=bool(operational_success), scientifically_valid=scientifically_valid,
                reward=float(operational_success and scientifically_valid is True and monitored_contact_N <= 1.),
                termination_reason=reason, status=status)
            self.results[key] = result
            w.update(status=status, revision=w['revision'] + 1, observations=public,
                     pending=None, terminal_ack=False, terminal_since=time.monotonic())
            return deepcopy(result)

    def evaluation(self, world, epoch):
        with self.lock:
            self._world(world)
            if type(epoch) is not int or (world, epoch) not in self.results:
                raise ValueError('Evaluation is available only after that episode has ended')
            return deepcopy(self.results[(world, epoch)])

    def acknowledge(self, world, revision):
        with self.lock:
            w = self._world(world)
            if type(revision) is not int or revision != w['revision'] or w['status'] not in TERMINAL:
                raise ValueError('Acknowledgement requires the current terminal revision')
            w['terminal_ack'] = True
            return dict(world=world, epoch=w['epoch'], acknowledged=True)

    def request_reset(self, world, revision):
        with self.lock:
            w = self._world(world)
            if type(revision) is not int or revision != w['revision'] or w['status'] not in TERMINAL:
                raise ValueError('Reset is legal only at the current episode boundary')
            if w['epoch'] + 1 >= self.max_episodes:
                raise ValueError('Session episode budget exhausted')
            w.update(pending_reset=True, status='resetting', terminal_ack=True)
            return dict(world=world, previous_epoch=w['epoch'], accepted_revision=revision)

    def take_reset(self, world):
        with self.lock:
            w = self._world(world)
            if not w['pending_reset']:
                return None
            w.update(pending_reset=False, epoch=w['epoch'] + 1, commands=[], observations=[],
                     pending=None, pending_abort=None, cameras={}, status='transporting',
                     revision=w['revision'] + 1, terminal_ack=False, terminal_since=None)
            return w['epoch']

    def all_finished(self):
        with self.lock:
            return all(w['epoch'] + 1 == self.max_episodes and w['status'] in TERMINAL for w in self.worlds)

    def terminals_acknowledged(self, grace_seconds=5.):
        with self.lock:
            return all(w['terminal_ack'] or (w['terminal_since'] is not None and
                time.monotonic() - w['terminal_since'] >= grace_seconds) for w in self.worlds)

    def public_snapshot(self):
        return dict(protocol_version=2, worlds=[self.observe(i) for i in range(len(self.worlds))])

    def close(self, error=None):
        # Preserve terminal outcomes; interruption cannot convert them to success.
        with self.lock:
            for w in self.worlds:
                if w['status'] not in TERMINAL:
                    w.update(status='closed', revision=w['revision'] + 1)
        if self.server:
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=5)
