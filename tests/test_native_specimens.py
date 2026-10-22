from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from labenv.native_specimens import validate_specimens,cuboid_inertia,true_mass
from labenv.native_scientific_plan import compile_plan,public_rehearsal_evidence
from labenv.native_control_audit import contains_private_fields
from labenv.native_recorded_process import specimen_record,solve_records
from labenv.native_recorded_audit import record_matches


class NativeSpecimenTests(unittest.TestCase):
    def test_si_mass_bounds_and_inertia_are_not_fixed_eight_grams(self):
        data=dict(schema_version='native-specimens-1',specimens=[dict(id='A',mass_kg=.003),dict(id='B',mass_kg=.007)])
        validate_specimens(data,2);self.assertEqual(true_mass(dict(num_envs=2,specimens=data),1),.007)
        a,b=cuboid_inertia(.003),cuboid_inertia(.007)
        self.assertAlmostEqual(b[0]/a[0],7/3);self.assertEqual([a[k] for k in (1,2,3,5,6,7)],[0.]*6)
        for value in (0.,float('nan'),True,.1):
            broken=deepcopy(data);broken['specimens'][0]['mass_kg']=value
            with self.assertRaises(ValueError):validate_specimens(broken,2)
    def test_compression_command_does_not_invent_a_controlled_force(self):
        plan=dict(schema_version='native-scientific-plan-1',commands=[dict(action='compression_test'),dict(action='accept_result')])
        compiled=compile_plan(plan);self.assertTrue(compiled[0]['recorded_compression']);self.assertNotIn('force_N',compiled[0])
        plan['commands'][0]['force_N']=-30
        with self.assertRaises(ValueError):compile_plan(plan)
    def test_actual_published_curve_and_mass_link_with_private_truth_excluded(self):
        specimen=dict(id='A',mass_kg=.00255,compression=dict(campaign=3,n=8,theta=75,r=2,t=.7))
        specimen_record(specimen)
        bad=deepcopy(specimen);bad['mass_kg']=.008
        with self.assertRaises(ValueError):specimen_record(bad)
        parameters=dict(specimen_id='A',compression=specimen['compression'])
        with tempfile.TemporaryDirectory() as tmp:
            result=solve_records([parameters],tmp)[0]
            self.assertTrue(record_matches(parameters,result,tmp))
            public=public_rehearsal_evidence(dict(control_protocol_version=2,worlds=[dict(id=0,events=[dict(outcome='assay',job_id='world-0-job-1',result=result)])]))
            self.assertFalse(contains_private_fields(public));self.assertIsNone(public['worlds'][0]['observations'][0]['numerical_model_domain']['within_declared_domain'])
            artifact=Path(tmp)/result['curve_artifact']['path'];curve=json.loads(artifact.read_text());curve[-1][2]+=10;artifact.write_text(json.dumps(curve))
            import hashlib
            result['curve_artifact']['sha256']=hashlib.sha256(artifact.read_bytes()).hexdigest()
            self.assertFalse(record_matches(parameters,result,tmp))
