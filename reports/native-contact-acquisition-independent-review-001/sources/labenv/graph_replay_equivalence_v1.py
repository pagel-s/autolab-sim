"""Predeclared numerical equivalence of graph grouping, not scientific validity."""
import numpy as np
from .spatial_fem import elastic_evidence

TOLERANCES = dict(node_abs_m=2e-7, energy_rtol=1e-4, energy_atol_J=1e-9,
    work_rtol=.005, work_atol_J=1e-7, force_rtol=.005, force_atol_N=.02)


def compare_trace_replay(original, current):
    checks = {}
    try:
        checks['exact_specimen_material_rest_topology'] = all(original[key] == current[key] for key in (
            'specimen_id', 'material', 'rest_positions_m', 'tetrahedra', 'surface_triangles'))
        a, b = original['frames'], current['frames']
        checks['all_sixty_one_frame_identities_and_times'] = len(a) == len(b) == 61 and all(
            x['frame'] == y['frame'] and x['time_s'] == y['time_s'] for x, y in zip(a, b))
        checks['exact_actual_kinematic_platen_trajectory'] = all(x['upper_platen_center_m'] == y['upper_platen_center_m'] for x, y in zip(a, b))
        checks['actual_nodes_within_predeclared_tolerance'] = np.allclose(
            [f['positions_m'] for f in a], [f['positions_m'] for f in b], rtol=0, atol=TOLERANCES['node_abs_m'])
        energies = []
        for trace in (original, current):
            values = [elastic_evidence(trace['rest_positions_m'], frame['positions_m'], trace['tetrahedra'],
                trace['material']['young_pa'], trace['material']['poisson'])['energy_J'] for frame in trace['frames']]
            checks['independently_recomputed_energy:' + str(len(energies))] = np.allclose(
                values, [f['energy_J'] for f in trace['frames']], rtol=1e-6, atol=1e-12)
            energies.append(values)
        checks['independent_elastic_energies_equivalent'] = np.allclose(energies[0], energies[1],
            rtol=TOLERANCES['energy_rtol'], atol=TOLERANCES['energy_atol_J'])
        checks['all_cumulative_work_including_first_contact_equivalent'] = np.allclose(
            [f['external_platen_work_J'] for f in a], [f['external_platen_work_J'] for f in b],
            rtol=TOLERANCES['work_rtol'], atol=TOLERANCES['work_atol_J'])
        checks['both_actual_platen_force_histories_equivalent'] = all(np.allclose(
            [f[key] for f in a], [f[key] for f in b], rtol=TOLERANCES['force_rtol'], atol=TOLERANCES['force_atol_N'])
            for key in ('upper_reaction_N', 'lower_reaction_N'))
        checks['unchanged_numerical_physics_except_graph_grouping'] = all(
            original['numerics'][key] == current['numerics'][key] for key in (
                'dt_s', 'iterations', 'substeps_per_frame', 'self_contact', 'per_vertex_contact_stiffness_N_per_m'))
        checks['bounded_graph_capture_declared'] = current['numerics'].get('graph_capture_substeps') == 2
    except (KeyError, TypeError, ValueError, IndexError):
        checks['well_formed_actual_replay_evidence'] = False
    return dict(status='passed' if checks and all(checks.values()) else 'failed_checks', checks=checks,
        tolerances=dict(TOLERANCES), scientific_validity_inferred=False)
