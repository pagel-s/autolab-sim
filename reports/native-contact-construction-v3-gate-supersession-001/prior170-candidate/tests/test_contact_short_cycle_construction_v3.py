"""Pure geometry/readback contracts; synthetic mutations of retained143 arrays."""
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from labenv.contact_short_cycle_construction_v3 import integrated_properties,guard_readback

ROOT=Path(__file__).resolve().parents[1]
REFERENCE=ROOT/'reports/native-contact-short-cycle-cpu-002/substeps-64-iterations-96/actual-model.npz'
JOB=ROOT/'reports/native-contact-short-cycle-cpu-002/admission.json'

class ConstructionV3(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with np.load(REFERENCE,allow_pickle=False) as f:cls.reference={n:f[n].copy() for n in f.files}
        cls.job=json.loads(JOB.read_text())['construction_job']
        cls.properties=integrated_properties(cls.reference['rest_positions_m'],cls.reference['tetrahedra'],
            cls.job['mass_kg']/float(np.prod(cls.job['dimensions_m'])))

    def fixture(self):
        # An explicitly fabricated corrected readback tests guard arithmetic only.
        raw=copy.deepcopy(self.reference)
        raw['particle_mass']=self.properties['node_mass_kg'].astype(np.float32)
        raw['particle_inv_mass']=(1./raw['particle_mass']).astype(np.float32)
        return raw

    def test_continuum_matches_closed_form_box_and_nodal_first_moments(self):
        p=self.properties;x,y,z=self.job['dimensions_m'];m=self.job['mass_kg']
        self.assertLess(abs(p['total_mass_kg']/m-1),1e-5)
        np.testing.assert_allclose(p['COM_m'],[0,0,z/2+.0003],atol=1e-8,rtol=0)
        analytic=np.diag([m*(y*y+z*z)/12,m*(x*x+z*z)/12,m*(x*x+y*y)/12])
        np.testing.assert_allclose(p['continuum_inertia_kg_m2'],analytic,rtol=2e-6,atol=1e-12)
        self.assertGreater(np.linalg.norm(p['nodal_inertia_kg_m2']-p['continuum_inertia_kg_m2']),1e-9)
        self.assertTrue(np.all(np.linalg.eigvalsh(p['nodal_inertia_kg_m2'])>0))

    def test_actual143_invalid_mass_refused_before_any_step(self):
        with self.assertRaises(ValueError):guard_readback(self.reference,self.job,self.reference)
        self.assertAlmostEqual(float(self.reference['particle_mass'].astype(float).sum()),.013824,places=8)

    def test_valid_synthetic_readback_guard_and_scope(self):
        result=guard_readback(self.fixture(),self.job,self.reference)
        self.assertEqual(result['status'],'passed_pre_step_identity')
        self.assertFalse(result['post_construction_mass_rewrite'])
        self.assertFalse(result['numerical_profile_qualified'])
        self.assertFalse(result['dynamic_inertia_correspondence_qualified'])

    def test_correct_total_but_wrong_per_node_allocation_refused(self):
        raw=self.fixture();raw['particle_mass'][:]=self.job['mass_kg']/216
        raw['particle_inv_mass'][:]=1./raw['particle_mass']
        with self.assertRaises(ValueError):guard_readback(raw,self.job,self.reference)

    def test_mass_relocation_with_total_preserved_refused(self):
        raw=self.fixture();raw['particle_mass'][0]+=1e-7;raw['particle_mass'][1]-=1e-7
        raw['particle_inv_mass']=1./raw['particle_mass']
        with self.assertRaises(ValueError):guard_readback(raw,self.job,self.reference)

    def test_changed_material_geometry_color_or_fixed_node_refused(self):
        for name in ('tet_materials','rest_positions_m','particle_colors','particle_flags'):
            raw=self.fixture();raw[name].flat[0]+=1
            with self.assertRaises(ValueError):guard_readback(raw,self.job,self.reference)

    def test_inverted_or_duplicate_tet_refused(self):
        for kind in ('invert','duplicate'):
            t=self.reference['tetrahedra'].copy()
            if kind=='invert':t[0,[0,1]]=t[0,[1,0]]
            else:t[0]=t[1]
            with self.assertRaises(ValueError):integrated_properties(self.reference['rest_positions_m'],t,100.)

    def test_build_model_has_no_mass_assign_and_construction_probe_has_no_step(self):
        helper=ast.parse((ROOT/'labenv/contact_short_cycle_construction_v3.py').read_text())
        build=next(n for n in helper.body if isinstance(n,ast.FunctionDef) and n.name=='build_model')
        calls=[n for n in ast.walk(build) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
        self.assertTrue(any(c.func.attr=='add_soft_mesh' for c in calls))
        self.assertFalse(any(c.func.attr=='add_soft_grid' or (c.func.attr=='assign' and 'mass' in ast.unparse(c.func)) for c in calls))
        probe=ast.parse((ROOT/'scripts/probe_native_contact_construction_cpu_v3.py').read_text())
        self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='step' for n in ast.walk(probe)))

    def test_matrix_guard_and_reference_comparison_precede_first_sdk_step(self):
        tree=ast.parse((ROOT/'scripts/probe_native_contact_short_cycle_cpu_v3.py').read_text())
        case=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='case')
        guards=[n.lineno for n in ast.walk(case) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='guard_readback']
        steps=[n.lineno for n in ast.walk(case) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='step']
        self.assertEqual(len(guards),1);self.assertEqual(len(steps),1);self.assertLess(guards[0],steps[0])

    def test_actual_prior_input_metadata_can_be_reopened_without_sdk(self):
        from scripts import probe_native_contact_construction_cpu_v3 as entry
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as name:
            folder=Path(name);pins,job,binding,geometry=entry.freeze_inputs(folder)
            rest,tets,reference=entry.load_geometry(folder,geometry)
            self.assertTrue(entry.verify_copies(folder/'frozen',pins))
            np.testing.assert_array_equal(rest,reference['rest_positions_m'])
            np.testing.assert_array_equal(tets,reference['tetrahedra'])

if __name__=='__main__':unittest.main()
