import ast
from copy import deepcopy
from pathlib import Path
import unittest
from labenv.graph_replay_equivalence_v1 import compare_trace_replay
from labenv.spatial_fem import elastic_evidence


def traces():
    rest = [[0., 0., 0.], [.035, 0., 0.], [0., .03, 0.], [0., 0., .04]]
    points = [[x, y, z * .96] for x, y, z in rest]
    evidence = elastic_evidence(rest, points, [[0, 1, 2, 3]], 50000., .3)
    frame = dict(positions_m=points, energy_J=evidence['energy_J'], external_platen_work_J=evidence['energy_J'] * 1.6,
        upper_platen_center_m=[0., 0., .04], upper_reaction_N=[0., 0., 4.5], lower_reaction_N=[0., 0., -4.5])
    original = dict(specimen_id='baseline', material=dict(young_pa=50000., poisson=.3),
        rest_positions_m=rest, tetrahedra=[[0, 1, 2, 3]], surface_triangles=[[0, 1, 2]],
        numerics=dict(dt_s=1/480, iterations=12, substeps_per_frame=8, self_contact=False, per_vertex_contact_stiffness_N_per_m=1e6),
        frames=[dict(deepcopy(frame), frame=i, time_s=(i+1)/60) for i in list(range(0, 120, 2)) + [119]])
    current = deepcopy(original)
    current['numerics']['graph_capture_substeps'] = 2
    return original, current


class GraphGroupingTests(unittest.TestCase):
    def test_equivalent_failed_science_remains_failed_science(self):
        old, new = traces()
        result = compare_trace_replay(old, new)
        self.assertEqual(result['status'], 'passed')
        self.assertFalse(result['scientific_validity_inferred'])
        for mutation in ('nodes', 'work', 'force', 'platen', 'identity'):
            changed = deepcopy(new)
            if mutation == 'nodes': changed['frames'][0]['positions_m'][0][0] += 3e-7
            if mutation == 'work': changed['frames'][0]['external_platen_work_J'] *= 1.01
            if mutation == 'force': changed['frames'][0]['upper_reaction_N'][2] += 1.
            if mutation == 'platen': changed['frames'][0]['upper_platen_center_m'][2] += 1e-6
            if mutation == 'identity': changed['specimen_id'] = 'other'
            with self.subTest(mutation=mutation):
                self.assertEqual(compare_trace_replay(old, changed)['status'], 'failed_checks')

    def test_provider_changes_only_graph_grouping_and_declared_metadata(self):
        root = Path(__file__).resolve().parents[1]
        old = ast.parse((root / 'labenv/spatial_process_refined_v1.py').read_text())
        new = ast.parse((root / 'labenv/spatial_process_refined_v2.py').read_text())
        class Normalize(ast.NodeTransformer):
            def visit_Call(self, node):
                self.generic_visit(node)
                node.keywords = [k for k in node.keywords if k.arg != 'graph_capture_substeps']
                return node
            def visit_For(self, node):
                self.generic_visit(node)
                if isinstance(node.target, ast.Name) and node.target.id == '_' and isinstance(node.iter, ast.Call):
                    arg = node.iter.args[0]
                    if isinstance(arg, ast.BinOp) and isinstance(arg.op, ast.FloorDiv) and isinstance(arg.left, ast.Name) and arg.left.id == 'substeps':
                        return node.body[0]
                    if isinstance(arg, ast.Constant) and arg.value == 2:
                        node.iter.args[0] = ast.Name(id='substeps', ctx=ast.Load())
                return node
        new = Normalize().visit(new)
        before = {n.name: ast.dump(n, include_attributes=False) for n in old.body if isinstance(n, ast.FunctionDef)}
        after = {n.name: ast.dump(n, include_attributes=False) for n in new.body if isinstance(n, ast.FunctionDef)}
        self.assertEqual(before, after)


if __name__ == '__main__':
    unittest.main()
