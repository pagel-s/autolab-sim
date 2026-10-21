"""Planner-written execution guards evaluated only on public per-specimen observations.

A guard blocks one kind of execution action until a public observation for the
commanded specimen satisfies a comparison, e.g. "before pick from balance,
external_contact_force_N <= 0.001". Guards never read evaluator state, and a
missing observation fails the guard rather than passing it.
"""

GUARDED_ACTIONS = ('pick', 'start_job', 'recommend')
OBSERVATIONS = {
    'external_contact_force_N': 'latest inspect_support force for the specimen',
    'measurement_current': 'whether every released mass for the specimen is current',
}
OPERATORS = {'<=': lambda a, b: a <= b, '>=': lambda a, b: a >= b, '==': lambda a, b: a == b}
MAX_GUARDS = 3


class GuardError(ValueError):
    """Planner-correctable guard specification error."""

GUARD_FORMAT = (
    'Also return "guards": a list of at most 3 objects the execution harness will enforce, e.g. '
    '{"before":"pick","from":"balance","require":{"observation":"external_contact_force_N","op":"<=","value":0.001}}. '
    '"before" is one of pick, start_job, recommend; optional "from" (pick location) or "step" (start_job step) narrows it. '
    'observation is external_contact_force_N (latest inspect_support force for that specimen) or measurement_current '
    '(every released mass for that specimen is current); op is <=, >= or ==. '
    'An action that violates a guard, or whose observation was never made, is rejected with the reason. '
    'Use [] if no guard is justified by evidence.')


def parse_guards(raw):
    """Return validated guards or raise ValueError with a reason the planner can act on."""
    if not isinstance(raw, list) or len(raw) > MAX_GUARDS:
        raise GuardError(f'guards must be a list of at most {MAX_GUARDS} objects')
    guards = []
    for guard in raw:
        if not isinstance(guard, dict) or not set(guard) <= {'before', 'from', 'step', 'require'}:
            raise GuardError('each guard has only before, optional from/step, and require')
        if guard.get('before') not in GUARDED_ACTIONS:
            raise GuardError('before must be one of ' + ', '.join(GUARDED_ACTIONS))
        if 'from' in guard and (guard['before'] != 'pick' or not isinstance(guard['from'], str)):
            raise GuardError('from applies only to pick and names a location')
        if 'step' in guard and (guard['before'] != 'start_job' or not isinstance(guard['step'], str)):
            raise GuardError('step applies only to start_job and names a step')
        require = guard.get('require')
        if not isinstance(require, dict) or set(require) != {'observation', 'op', 'value'}:
            raise GuardError('require needs exactly observation, op and value')
        if require['observation'] not in OBSERVATIONS or require['op'] not in OPERATORS:
            raise GuardError('unknown observation or operator')
        value = require['value']
        if require['observation'] == 'measurement_current':
            if type(value) is not bool or require['op'] != '==':
                raise GuardError('measurement_current compares with == to true or false')
        elif type(value) not in (int, float):
            raise GuardError('external_contact_force_N compares with a number')
        guards.append(dict(guard, require=dict(require)))
    return guards


def specimen_observations(obs, released, support_force):
    """Public guard inputs per specimen handle."""
    state = {}
    for sample in obs['samples']:
        h = sample['handle']
        masses = [released[j] for j, job in obs['jobs'].items()
                  if job['sample'] == h and job['step'] == 'weigh' and j in released]
        state[h] = dict(location=sample['reported_location'],
                        external_contact_force_N=support_force.get(h),
                        measurement_current=all(m.get('measurement_current', True) for m in masses) if masses else None)
    return state


def first_failure(guards, command, state):
    """Return a public explanation for the first violated guard, or None."""
    action = command.get('action')
    specimen = state.get(command.get('sample'))
    if action not in GUARDED_ACTIONS or specimen is None:
        return None
    for index, guard in enumerate(guards):
        if guard['before'] != action:
            continue
        if 'from' in guard and specimen['location'] != guard['from']:
            continue
        if 'step' in guard and command.get('step') != guard['step']:
            continue
        require = guard['require']
        observed = specimen[require['observation']]
        if observed is None or not OPERATORS[require['op']](observed, require['value']):
            return dict(guard_index=index, guard=guard, sample=command['sample'],
                        observed=observed, detail='not yet observed' if observed is None else 'requirement not met')
    return None
