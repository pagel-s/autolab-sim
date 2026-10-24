"""Analytic mass moments and fixed-domain refusal; no simulation qualification."""
from itertools import permutations,product
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

from labenv.architected_geometry import build_mesh
from labenv.finite_specimen_contract_v1 import load_fixed_candidates,mass_properties,manifold_connected,sha
from labenv.spatial_fem import boundary_triangles


def cuboid(dims):
    indices=list(product((0,1),repeat=3));lookup={x:i for i,x in enumerate(indices)}
    q=np.asarray(indices,dtype=float)*dims;t=[]
    for order in permutations(range(3)):
        a=np.zeros(3,dtype=int);b=a.copy();b[order[0]]=1;c=b.copy();c[order[1]]=1
        row=[lookup[tuple(x)]for x in (a,b,c,np.ones(3,dtype=int))]
        p=q[row]
        if np.linalg.det((p[1:]-p[:1]).T)<0:row[1],row[2]=row[2],row[1]
        t.append(row)
    return q,np.asarray(t)


class FiniteSpecimenContractTests(unittest.TestCase):
    def test_cuboid_mass_com_and_inertia_match_analytic_integrals(self):
        q,t=cuboid([1.,2.,3.]);p=mass_properties(q,t,2.)
        self.assertAlmostEqual(p['volume_m3'],6.);self.assertAlmostEqual(p['mass_kg'],12.)
        np.testing.assert_allclose(p['centroid_m'],[.5,1.,1.5],rtol=0.,atol=1e-14)
        np.testing.assert_allclose(p['inertia_kg_m2'],np.diag([13.,10.,5.]),rtol=1e-14,atol=1e-14)
        self.assertTrue(manifold_connected(t,boundary_triangles(t)))

    def test_single_tetrahedron_has_known_off_diagonal_inertia(self):
        p=mass_properties([[0.,0.,0.],[1.,0.,0.],[0.,1.,0.],[0.,0.,1.]],[[0,1,2,3]],6.)
        np.testing.assert_allclose(p['centroid_m'],[.25]*3,rtol=0.,atol=0.)
        np.testing.assert_allclose(p['inertia_kg_m2'],np.full((3,3),.0125)+np.eye(3)*.0625,rtol=1e-14)

    def test_fractional_reversed_duplicate_and_disconnected_bodies_are_refused(self):
        q,t=cuboid([1.,2.,3.])
        for bad in (t.astype(float),np.r_[t,t[:1]],t[:,[0,2,1,3]]):
            with self.subTest(kind=str(bad.dtype)),self.assertRaises(ValueError):mass_properties(q,bad,2.)
        surface=boundary_triangles(t).copy();surface[0]=surface[0,[0,2,1]]
        with self.assertRaises(ValueError):manifold_connected(t,surface)
        both=np.r_[t,t+8]
        with self.assertRaises(ValueError):manifold_connected(both,boundary_triangles(both))

    def fixture(self,folder):
        rows=[dict(id='bcc',geometry=dict(type='bcc',unit_cells=1,resolution=12,cap_layers=1,relative_radius=.16)),
              dict(id='schwarz',geometry=dict(type='schwarz_p',unit_cells=1,resolution=12,cap_layers=1,level_band=.65))]
        declaration=dict(schema_version='native-finite-candidate-declaration-1',candidates=rows,dimensions_m=[.035,.03,.04],solid_density_kg_m3=500.,
            protocol_id='original-linear',protocol_total_s=2.,profiles=[dict(substeps=32,iterations=96),dict(substeps=64,iterations=96)],
            contact_stiffness_N_m=1000.,contact_record_capacity=1024,young_pa=50000.,poisson=.3,max_strain=.08,physics_started=False,
            acceptance=dict(work_energy_ratio=[.8,1.2],maximum_hold_force_imbalance=.05,minimum_determinant=.1,finest_pair_relative_energy_work_reaction_lt=.02))
        (folder/'declaration.json').write_text(json.dumps(declaration));saved=[]
        for row in rows:
            mesh=build_mesh(declaration['dimensions_m'],row['geometry']);path=folder/(row['id']+'.json');path.write_text(json.dumps(mesh))
            mass=mesh['volume_m3']*500.
            saved.append(dict(**row,mesh_file=path.name,mesh_artifact_sha256=sha(path),mesh_identity_sha256=mesh['mesh_sha256'],vertices=len(mesh['vertices_m']),
                tetrahedra=len(mesh['tetrahedra']),surface_triangles=len(mesh['surface_triangles']),volume_m3=mesh['volume_m3'],mass_kg=mass,
                relative_density=mesh['relative_density'],centroid_local_mesh_m=mesh['centroid_m'],
                center_of_mass_from_envelope_center_m=(np.asarray(mesh['centroid_m'])-[0.,0.,.02]).tolist(),
                inertia_kg_m2=(np.asarray(mesh['inertia_per_kg_m2'])*mass).tolist()))
        prepared=dict(schema_version='native-finite-candidate-preparation-1',declaration_sha256=sha(folder/'declaration.json'),candidates=saved,physics_started=False)
        (folder/'preparation.json').write_text(json.dumps(prepared));return declaration,prepared

    def test_actual_finite_inputs_share_integrated_mass_between_handling_and_newton(self):
        with tempfile.TemporaryDirectory()as tmp:
            folder=Path(tmp);self.fixture(folder);result=load_fixed_candidates(folder)
            self.assertFalse(result['full_native_lab_qualified']);self.assertFalse(result['force_acquisition_qualified'])
            for row in result['samples']:
                self.assertEqual(row['job_parameters']['mass_kg'],row['mass_kg'])
                np.testing.assert_allclose(row['center_of_mass_from_envelope_center_m'],[0.]*3,rtol=0.,atol=1e-12)
            self.assertNotEqual(result['samples'][0]['mass_kg'],.008)

    def test_rehashed_mass_or_inertia_metadata_does_not_override_explicit_tetrahedra(self):
        for field in ('mass_kg','inertia_kg_m2','center_of_mass_from_envelope_center_m'):
            with self.subTest(field=field),tempfile.TemporaryDirectory()as tmp:
                folder=Path(tmp);_,prepared=self.fixture(folder)
                if field=='mass_kg':prepared['candidates'][0][field]=.008
                elif field=='inertia_kg_m2':prepared['candidates'][0][field][0][0]*=1.2
                else:prepared['candidates'][0][field][0]=.001
                (folder/'preparation.json').write_text(json.dumps(prepared))
                with self.assertRaises(ValueError):load_fixed_candidates(folder)

    def test_changed_mesh_bytes_or_rehashed_scientific_limits_are_refused(self):
        for kind in ('mesh_bytes','limits'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory()as tmp:
                folder=Path(tmp);declaration,prepared=self.fixture(folder)
                if kind=='mesh_bytes':
                    p=folder/prepared['candidates'][0]['mesh_file'];p.write_text(p.read_text()+' ')
                else:
                    declaration['acceptance']['work_energy_ratio']=[.1,10.]
                    (folder/'declaration.json').write_text(json.dumps(declaration));prepared['declaration_sha256']=sha(folder/'declaration.json')
                    (folder/'preparation.json').write_text(json.dumps(prepared))
                with self.assertRaises(ValueError):load_fixed_candidates(folder)


if __name__=='__main__':unittest.main()
