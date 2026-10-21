"""Fixed planning-stage controls that separate rehearsal design, interpretation and execution.

oracle_rehearsal: the harness runs an informative diagnostic plan; the model only interprets it.
oracle_brief: the execution agent receives the correct procedure; no planning model call.
placebo_brief: the execution agent is warned about support interference without data or procedure.
rehearsal_guard: as rehearsal, but the planner also writes guards the harness enforces (labenv/guards.py).
"""

PLANNING_CONDITIONS = ('direct', 'extra_reasoning', 'rehearsal', 'oracle_rehearsal', 'oracle_brief', 'placebo_brief',
                       'rehearsal_guard')
MODEL_PLANNING_CONDITIONS = ('extra_reasoning', 'rehearsal', 'oracle_rehearsal', 'rehearsal_guard')
REHEARSAL_CONDITIONS = ('rehearsal', 'oracle_rehearsal', 'rehearsal_guard')
AGENT_REHEARSAL_CONDITIONS = ('rehearsal', 'rehearsal_guard')

# Public planning records are read by the execution agent; never reveal a control arm's purpose.
PUBLIC_LABELS = {'oracle_rehearsal': 'rehearsal', 'oracle_brief': 'briefed', 'placebo_brief': 'briefed',
                 'rehearsal_guard': 'rehearsal'}

# Includes the corrective action the agent-designed rehearsals never tried.
ORACLE_REHEARSAL_PLAN = ['inspect_support', 'withdraw_support', 'reweigh', 'inspect_support']

FIXED_BRIEFS = {
    'oracle_brief': ('For every specimen, while it is on the balance and before compression: inspect_support. '
                     'If the external support force is nonzero, withdraw_support, then reweigh and use only the fresh reading. '
                     'Confirm with inspect_support that the support force is zero.'),
    'placebo_brief': ('Balance readings may be affected by contact with the separate positioning support. '
                      'Protect the validity of each mass measurement.'),
}
