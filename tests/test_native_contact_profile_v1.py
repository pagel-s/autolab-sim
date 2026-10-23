from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.contact_protocol_v1 import PROTOCOL_IDS,protocol_spec
from labenv.native_contact_profile_v1 import require_qualified_contact_jobs,load_qualified_contact_profile,RUNTIME
from labenv.room_contact_protocol_instrument_v1 import protocol_capture_indices


class NativeContactProfileTests(unittest.TestCase):
    def fixture(self):
        physical=dict(dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,max_strain=.08,cells=5)
        profile=dict(schema_version='native-qualified-contact-profile-1',loading_protocol=protocol_spec('seated-smooth'),
            physical_parameters=physical,runtime=dict(RUNTIME),substeps=64,solver_iterations=96,contact_penalty=1e6,
            numerical_contact_protocol_qualified=True,full_native_lab_qualified=False)
        return profile,[dict(specimen_id='new-world-0-epoch-2',**deepcopy(physical)),dict(specimen_id='new-world-1-epoch-2',**deepcopy(physical))]

    def test_fresh_jobs_keep_physics_but_have_distinct_new_identity(self):
        profile,jobs=self.fixture();self.assertEqual(require_qualified_contact_jobs(profile,jobs),jobs)
        for key,value in [('mass_kg',.009),('young_pa',51000.),('max_strain',.09),('cells',4)]:
            altered=deepcopy(jobs);altered[0][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):require_qualified_contact_jobs(profile,altered)
        altered=deepcopy(jobs);altered[1]['specimen_id']=altered[0]['specimen_id']
        with self.assertRaises(ValueError):require_qualified_contact_jobs(profile,altered)
        bad=deepcopy(profile);bad['numerical_contact_protocol_qualified']=False
        with self.assertRaises(ValueError):require_qualified_contact_jobs(bad,jobs)
        bad=deepcopy(profile);bad['loading_protocol']['hold_sample_window_s']=[.85,1.05]
        with self.assertRaises(ValueError):require_qualified_contact_jobs(bad,jobs)

    def test_failed_numerical_receipt_never_imports_or_constructs_an_instrument(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);probe=root/'reports/probe';probe.mkdir(parents=True)
            (probe/'qualification.json').write_text(json.dumps(dict(status='failed_checks',qualified_protocol_ids=[])))
            (probe/'admission.json').write_text('{}')
            assessment=root/'reports/assessment.json';assessment.write_text('{}');owner=root/'reports/owner.json';owner.write_text('{}')
            with self.assertRaisesRegex(ValueError,'failed or ineligible'):
                load_qualified_contact_profile(root,probe,assessment,owner,'seated-smooth',runtime=RUNTIME)

    def test_native_readbacks_include_real_hold_for_every_declared_protocol(self):
        for pid in PROTOCOL_IDS:
            spec=protocol_spec(pid);total=round(spec['total_s']*60)
            frames=[dict(frame=f,time_s=(f+1)/60) for f in list(range(0,total,2))+[total-1]]
            trace=dict(loading_protocol=spec,frames=frames);indices=protocol_capture_indices(trace)
            self.assertEqual(len(set(indices)),6);self.assertEqual(indices[0],0);self.assertEqual(indices[-1],len(frames)-1)
            self.assertTrue(any(spec['hold_sample_window_s'][0]<=frames[i]['time_s']<=spec['hold_sample_window_s'][1] for i in indices))
        broken=deepcopy(trace);broken['frames'][1]['time_s']=float('nan')
        with self.assertRaises(ValueError):protocol_capture_indices(broken)


if __name__=='__main__':unittest.main()
