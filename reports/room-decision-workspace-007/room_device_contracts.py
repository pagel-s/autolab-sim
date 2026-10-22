"""Public operational capabilities; no plan, case state or scientific verdict.

The descriptor distinguishes explicit specimen transfers from reference motion
inside a requested skill. It contains no current or predicted device state.
"""
from copy import deepcopy
import math

from .room_decision_workspace import private_fields


def operation_contracts(task):
    if private_fields(task):raise ValueError('Only public capabilities accepted')
    ports=task['ports'];balance=task['balance_port'];compression=task['compression_port'];archive=task['archive_port']
    if not all(isinstance(p,str)and p in ports for p in(balance,compression,archive)):
        raise ValueError('Explicit public instrument ports required')
    bounds=task['supported_strain']
    if not isinstance(bounds,list)or len(bounds)!=2 or not all(type(x)in(int,float)and math.isfinite(x)for x in bounds)or not 0<bounds[0]<=bounds[1]:
        raise ValueError('Finite public strain interval required')
    routes=deepcopy(task['routes'])
    if any(set(r)!={'source','destination'}or r['source']not in ports or r['destination']not in ports for r in routes):
        raise ValueError('Public named specimen routes required')
    return dict(schema_version='public-room-operation-contracts-1',
        interpretation='Operational requirements describe device calls. They are not observed state, predicted success, safety certification or measurement accuracy. Reference odometry/IK execute the motion inside an explicitly requested skill.',
        initial_delivery=dict(destination=balance,scope='Automatic initial delivery precedes this procedure; subsequent station changes use explicit move_sample requests, except the archive transfer inside successful accept_result.'),
        operations=dict(
            weigh=dict(required_specimen_port=balance,runtime_checks=['specimen_released','measurement_stable'],
                       on_success=['fresh_mass_observation'],on_refusal=['no_current_mass'],
                       sensing_scope='Balance pan load only; fresh/current does not establish unbiased specimen mass.'),
            inspect_support=dict(measurement='external_fixture_force',unit='N',scope='Public support-sensor observation only; no support movement or new mass acquisition.'),
            withdraw_support=dict(actuator='separate_external_fixture',command='absolute_parked_position',
                observed_outcomes=dict(moved='Existing mass and assay observations become stale.',no_effect='Already parked; existing freshness remains unchanged.'),
                scope='Does not acquire replacement mass or assay observations.'),
            move_sample=dict(allowed_direct_routes=routes,destination_parameter='named_connected_port',runtime_checks=['route_from_current_specimen_port_to_requested_destination'],
                on_success=['specimen_deposited_at_requested_destination','robot_loading_skill_retracted'],
                scope='Explicit pickup, transport and deposit by reference motion skills; no weighing or compression is requested by this operation.'),
            spatial_compression=dict(required_specimen_port=compression,strain_interval=deepcopy(bounds),
                runtime_checks=['specimen_loaded','robot_clear','guard_interlock'],
                on_success=['fresh_assay_observation_at_requested_strain'],
                scope='Requests the instrument process on its loaded specimen; does not request a specimen transfer from another port.'),
            accept_result=dict(required_observations=['current_mass','current_assay'],must_be_last=True,
                on_success=dict(specimen_port=archive,operation='accept_then_physical_archive'),
                scope='A refusal does not archive. Operational acceptance does not certify unbiased measurements or achievement of the requested scientific target.')))
