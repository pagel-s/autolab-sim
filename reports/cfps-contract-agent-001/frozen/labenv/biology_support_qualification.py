"""Mass-scaled static support and robot-release qualification for one plate.

These declared numerical tolerances are not empirically calibrated. The support
must carry the plate's weight with no other measured station/finger custody.
"""
import math


def supported_placement(placement, config, station):
    contract = config.get('physical_support_qualification')
    if contract is None:
        return False
    sample = config['samples'][0]
    if (contract['schema_version'] != 'static-plate-support-1' or contract['gravity_m_s2'] != 9.81
        or contract['minimum_weight_ratio'] != .9 or contract['maximum_weight_ratio'] != 1.1
        or contract['maximum_other_support_ratio'] != .01 or contract['maximum_finger_force_ratio'] != .01
        or contract['maximum_linear_speed_m_s'] != .002 or contract['maximum_angular_speed_rad_s'] != .01
        or contract['minimum_open_finger_position_m'] != .035):
        raise ValueError('Original predeclared support/release tolerances required')
    mass = sample['mass_kg']
    if type(mass) not in (int, float) or not math.isfinite(mass) or mass <= 0:
        raise ValueError('Finite positive configured plate mass required')
    weight = mass * contract['gravity_m_s2']
    if placement.get('station') != station or placement.get('sample') != sample['id']:
        return False
    needed = ('support_channels_z_N', 'released_finger_forces_N', 'released_finger_positions_m',
              'linear_velocity_m_s', 'angular_velocity_rad_s', 'configured_mass_kg', 'authored_body_mass_kg',
              'gravity_m_s2', 'gravity_direction')
    if any(k not in placement for k in needed):
        return False
    channels = placement['support_channels_z_N']
    if set(channels) != set(config['motion']['stations']) or any(type(v) not in (int, float) or not math.isfinite(v) for v in channels.values()):
        return False
    fingers = placement['released_finger_forces_N']
    positions = placement['released_finger_positions_m']
    vectors = [*fingers, placement['linear_velocity_m_s'], placement['angular_velocity_rad_s']]
    if len(fingers) != 2 or len(positions) != 2 or any(not isinstance(v, list) or len(v) != 3 for v in vectors):
        return False
    if any(type(v) not in (int, float) or not math.isfinite(v) for vec in vectors for v in vec):
        return False
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in positions):
        return False
    norm = lambda v: math.sqrt(sum(x*x for x in v))
    return (placement['configured_mass_kg'] == mass and math.isclose(placement['authored_body_mass_kg'], mass, rel_tol=1e-6, abs_tol=1e-9)
            and math.isclose(placement['gravity_m_s2'], contract['gravity_m_s2'], rel_tol=1e-6, abs_tol=1e-6)
            and placement['gravity_direction'] == [0., 0., -1.]
            and placement['orientation_ok'] is True and placement['robot_clear'] is True
            and 0 <= placement['position_error_m'] <= .002 and 0 <= placement['drift_m'] < .001
            and .9*weight <= placement['support_force_N'] <= 1.1*weight
            and .9*weight <= channels[station] <= 1.1*weight
            and .9*weight <= sum(channels.values()) <= 1.1*weight
            and all(abs(v) <= .01*weight for name, v in channels.items() if name != station)
            and all(norm(v) <= .01*weight for v in fingers)
            and all(.035 <= v <= .05 for v in positions)
            and norm(placement['linear_velocity_m_s']) <= .002
            and norm(placement['angular_velocity_rad_s']) <= .01)
