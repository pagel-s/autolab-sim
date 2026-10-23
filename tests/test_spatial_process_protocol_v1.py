import ast
from pathlib import Path
import unittest


ROOT=Path(__file__).resolve().parents[1]


class ProtocolProviderPhysicsContractTests(unittest.TestCase):
    def test_original_material_contact_solver_and_work_are_unchanged(self):
        old=ast.parse((ROOT/'labenv/spatial_process_refined_v2.py').read_text())
        new=ast.parse((ROOT/'labenv/spatial_process_protocol_v1.py').read_text())
        def function(tree,name):return next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name)
        self.assertEqual(ast.dump(function(old,'validate_job')),ast.dump(function(new,'validate_job')))
        def calls(tree,names):
            return [ast.dump(n) for n in ast.walk(tree) if isinstance(n,ast.Call) and
                    ((isinstance(n.func,ast.Attribute) and n.func.attr in names) or
                     (isinstance(n.func,ast.Name) and n.func.id in names))]
        for name in ('ModelBuilder','ShapeConfig','add_soft_grid','add_soft_mesh','add_body','add_shape_box','SolverVBD','CollisionPipeline','step'):
            with self.subTest(name=name):self.assertEqual(calls(old,{name}),calls(new,{name}))
        def work_calls(tree):
            return [ast.dump(n) for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)
                    and n.func.attr=='launch' and n.args and isinstance(n.args[0],ast.Name) and n.args[0].id in ('work','harvest')]
        self.assertEqual(work_calls(old),work_calls(new))
        # The retained ndarray dictionary must survive BOTH per-world result
        # iterations; this prevents the reviewed world1 trace-byte shadow bug.
        assigns=[n for n in ast.walk(new) if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='raw' for t in n.targets)]
        self.assertEqual(len(assigns),1);self.assertIsInstance(assigns[0].value,ast.Call)


if __name__=='__main__':unittest.main()
