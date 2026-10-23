import ast
from copy import deepcopy
from pathlib import Path
import unittest


ROOT=Path(__file__).resolve().parents[1]


class RoomProtocolBridgeContractTests(unittest.TestCase):
    def test_loading_custody_guard_and_application_preserved_around_explicit_timing(self):
        def method(path,cls):
            tree=ast.parse(path.read_text());body=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==cls)
            return deepcopy(next(n for n in body.body if isinstance(n,ast.FunctionDef) and n.name=='handle'))
        old=method(ROOT/'labenv/room_instrument_runtime.py','RoomSpatialInstrument')
        new=method(ROOT/'labenv/room_contact_protocol_instrument_v1.py','ContactProtocolRoomInstrument')
        class Normalize(ast.NodeTransformer):
            def visit_Assign(self,node):
                if any(isinstance(t,ast.Name) and t.id=='protocol' for t in node.targets):return None
                if any(isinstance(t,ast.Subscript) and isinstance(t.value,ast.Name) and t.value.id=='c'
                       and isinstance(t.slice,ast.Constant) and t.slice.value=='capture_indices' for t in node.targets):return None
                if any(isinstance(t,ast.Name) and t.id=='hold' for t in node.targets):
                    node.value=ast.Name(id='EXPLICIT_QUALIFIED_HOLD',ctx=ast.Load())
                return self.generic_visit(node)
            def visit_If(self,node):
                if isinstance(node.test,ast.Compare) and isinstance(node.test.left,ast.Name) and node.test.left.id=='protocol':return None
                return self.generic_visit(node)
            def visit_Compare(self,node):
                if isinstance(node.left,ast.Name) and node.left.id=='frame_index' and isinstance(node.ops[0],ast.In):
                    node.comparators=[ast.Name(id='EXPLICIT_QUALIFIED_CAPTURE_FRAMES',ctx=ast.Load())]
                return self.generic_visit(node)
        self.assertEqual(ast.dump(Normalize().visit(old)),ast.dump(Normalize().visit(new)))


if __name__=='__main__':unittest.main()
