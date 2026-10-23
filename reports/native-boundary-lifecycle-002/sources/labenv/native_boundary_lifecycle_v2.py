"""Versioned constructor-plan repair for the native boundary-only fixture.

The complete plan only satisfies the inherited controller constructor. No start,
assay or acceptance action occurs in the fixed lifecycle schedule.
"""
from labenv.native_boundary_lifecycle_v1 import DisabledUnusedAssay,SCHEDULE,SDK_MODULES,SDK_PATHS,snapshot

PLAN=dict(schema_version='native-scientific-plan-1',commands=[dict(action='weigh'),dict(action='inspect_support'),
    dict(action='withdraw_support'),dict(action='weigh'),dict(action='move_sample',destination='compression'),
    dict(action='spatial_compression',strain=.08),dict(action='accept_result')])


def validate_unused_plan():
    from labenv.room_scientific import compile_room_plan
    compiled=compile_room_plan(PLAN)
    if [c['kind']for c in compiled]!=['weigh','inspect','withdraw','weigh','move_sample','assay','accept']:
        raise ValueError('Exact syntactically complete UNUSED constructor plan required')
    if any(code not in(0,2,9)for actions in SCHEDULE for code in actions):
        raise ValueError('Boundary fixture must never start or acquire/accept science')
    return compiled


def close_application(app,execution):
    """A successful simulator shutdown cannot erase an earlier worker failure."""
    try:app.close()
    except SystemExit as exc:
        if execution.get('status')!='completed':
            raise RuntimeError('Native boundary worker failed before shutdown: '+str(execution.get('error')))from exc
        if exc.code not in(None,0):raise
