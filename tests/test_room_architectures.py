from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
import numpy as np
from pxr import Usd,UsdGeom,UsdShade,Sdf,Gf
from labenv.room_architectures import prepare,attach_handling_meshes,validate_architectures


class RoomArchitecturesTests(unittest.TestCase):
    def rows(self):
        return [dict(id=k,geometry=dict(type=k,unit_cells=1,resolution=12,cap_layers=1,**p),solid_density_kg_m3=500.)
            for k,p in [('bcc',dict(relative_radius=.16)),('schwarz_p',dict(level_band=.65))]]

    def test_explicit_geometry_drives_mass_and_full_inertia(self):
        result=prepare(dict(spatial_architectures=self.rows()),2,[.035,.03,.04])
        for row,mesh,inertia in zip(result['specimens']['specimens'],result['meshes'],result['inertias']):
            self.assertAlmostEqual(row['mass_kg'],mesh['volume_m3']*500.)
            self.assertTrue(np.allclose(np.asarray(inertia).reshape(3,3),np.array(mesh['inertia_per_kg_m2'])*row['mass_kg']))
        self.assertIsNone(prepare({},2,[.035,.03,.04]))

    def test_visual_mask_preserves_physical_binding_and_local_mesh_transform(self):
        result=prepare(dict(spatial_architectures=self.rows()),2,[.035,.03,.04]);stage=Usd.Stage.CreateInMemory()
        for i in range(2):
            cube=UsdGeom.Cube.Define(stage,f'/World/envs/env_{i}/Cell/PickSample');cube.CreateSizeAttr(1.)
            cube.AddScaleOp().Set(Gf.Vec3f(.035,.03,.04));cube.GetPrim().CreateRelationship('material:binding:physics').SetTargets(['/World/PhysicalMaterial'])
        report={}
        with tempfile.TemporaryDirectory() as folder:attach_handling_meshes(SimpleNamespace(stage=stage),result['meshes'],Path(folder),report)
        for i,mesh in enumerate(result['meshes']):
            root=stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample')
            self.assertEqual(root.GetRelationship('material:binding:physics').GetTargets(),[Sdf.Path('/World/PhysicalMaterial')])
            child=UsdGeom.Mesh(stage.GetPrimAtPath(str(root.GetPath())+'/ArchitectureVisual'))
            actual=np.asarray(child.GetPointsAttr().Get())*np.array([.035,.03,.04])+[0,0,.02]
            self.assertTrue(np.allclose(actual,mesh['vertices_m'],atol=1e-8))
            material,_=UsdShade.MaterialBindingAPI(root).ComputeBoundMaterial()
            self.assertEqual(stage.GetPrimAtPath(str(material.GetPath())+'/Shader').GetAttribute('inputs:opacity').Get(),0.)
        self.assertEqual(len(report['architected_specimens']),2)

    def test_duplicate_or_unprovisionable_specimens_refused(self):
        rows=self.rows();rows[1]['id']=rows[0]['id']
        with self.assertRaises(ValueError):validate_architectures(rows,2)
        with self.assertRaises(ValueError):validate_architectures(self.rows(),1)

    def test_outside_architecture_strain_domain_refuses_without_touching_physics(self):
        from labenv.room_instrument_runtime import RoomSpatialInstrument
        runtime=object.__new__(RoomSpatialInstrument);runtime.config=dict(station='compression')
        runtime.network=dict(stations=[dict(id='compression')],spatial_architectures=self.rows(),spatial_instrument=runtime.config)
        runtime.networks=[runtime.network]*2
        events=[];runtime.event=lambda i,**data:events.append((i,data));state={}
        result=runtime.handle(1,state,dict(spatial_compression=True,strain=.3,attempt_id='test'),sample_position=None,hand_position=None,contacts=None,jobs=None,epoch=0)
        self.assertEqual(result,('refused','architected_strain_limit_0_10'));self.assertEqual(state,{})
        self.assertEqual(events[0][0],1);self.assertEqual(events[0][1]['maximum_supported_strain'],.1)

    def test_uninitialized_sdk_mass_or_inertia_cannot_start_a_workflow(self):
        from labenv.native_specimens import verify_dynamics_readback
        expected=[1e-6,0,0,0,1e-6,0,0,0,1e-6]
        verify_dynamics_readback([.008],[expected],[.008],[expected])
        for masses,inertias in [([0.],[expected]),([.008],[[0.]*9]),([float('nan')],[expected])]:
            with self.assertRaises(RuntimeError):verify_dynamics_readback(masses,inertias,[.008],[expected])
