from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from labenv.contact_baseline_closure_v1 import load_completed_baseline,freeze_completed_baseline,verify_frozen_baseline


_fixture_spec=importlib.util.spec_from_file_location('contact_baseline_test_fixture',Path(__file__).with_name('test_native_spatial_profile_v1.py'))
_fixture_module=importlib.util.module_from_spec(_fixture_spec);_fixture_spec.loader.exec_module(_fixture_module)


def rejected_fixture(root):
    probe,runtime=_fixture_module.raw_fixture(root)
    q=json.loads((probe/'qualification.json').read_bytes())
    q.update(status='failed_checks',full_lab_qualified=False,checks=dict(all_seven_isolated_workers_completed_cleanly=True,
        actual_eight_substep_baseline_replay_equivalent=True))
    row=q['profiles'][-1]['worlds'][0];row.update(work_energy_ratio=1.4,work_J=row['energy_J']*1.4,accepted=False)
    directory=probe/'substeps-64-iterations-96';trace_path=directory/'job-0/spatial-trace.json'
    trace=json.loads(trace_path.read_bytes())
    for frame in trace['frames']:frame['external_platen_work_J']=row['work_J']
    trace_path.write_text(json.dumps(trace));row['trace_sha256']=hashlib.sha256(trace_path.read_bytes()).hexdigest()
    batch=json.loads((directory/'batch.json').read_bytes());batch['status']='invalid_numerical_domain'
    batch['results'][0].update(external_platen_work_J=row['work_J'],within_declared_domain=False,trace_sha256=row['trace_sha256'])
    (directory/'batch.json').write_text(json.dumps(batch));(probe/'qualification.json').write_text(json.dumps(q))
    original=root/'reports/original-loaded-batch.json';original.write_bytes((probe/'loaded-inputs.json').read_bytes())
    owner_folder=root/'reports/owned';(owner_folder/'command').mkdir(parents=True)
    child=[str(root/'vendor/IsaacLab-Arena/.venv/bin/python'),'-X','faulthandler','-u',str(root/'scripts/probe_native_solid_numerics_v3.py'),
        '--input-batch',str(original),'--output',str(probe)]
    command=[str(root/'vendor/IsaacLab/.venv/bin/python'),'-X','faulthandler','-u',str(root/'scripts/run_owned_command.py'),
        '--output',str(owner_folder/'command'),'--',*child]
    record=dict(jobs=[dict(pid=201,start_ticks=300,command=command)])
    (owner_folder/'launch.json').write_text(json.dumps(record))
    owner=dict(command=child,coordinator_pid=201,owned_pid=101,owned_start_ticks=200,status='exited',returncode=1,stopped=True,termination_signal=None)
    (owner_folder/'command/owner.json').write_text(json.dumps(owner))
    return probe,runtime,owner_folder/'launch.json'


class ContactBaselineClosureTests(unittest.TestCase):
    def test_complete_rejected_probe_is_only_runtime_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);probe,runtime,owner=rejected_fixture(root)
            result=load_completed_baseline(root,probe,runtime=runtime)
            self.assertFalse(result['numerical_profile_qualified']);self.assertFalse(result['full_native_lab_qualified'])
            self.assertEqual(len(result['raw_artifact_sha256']),54)
            out=root/'reports/new';out.mkdir()
            receipt=freeze_completed_baseline(root,probe,owner,out,runtime=runtime)
            digest=hashlib.sha256((out/'baseline-prerequisite.json').read_bytes()).hexdigest()
            self.assertEqual(len(receipt['artifacts']),78)
            self.assertEqual(verify_frozen_baseline(root,out,digest),receipt)
            self.assertEqual(receipt['baseline_assessment_status'],'failed_checks')
            copied=out/receipt['artifacts'][0]['copied_path'];copied.write_bytes(copied.read_bytes()+b' ')
            with self.assertRaises(ValueError):verify_frozen_baseline(root,out,digest)

    def test_partial_crashed_or_wrong_owner_cannot_become_a_runtime_baseline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);probe,runtime,owner=rejected_fixture(root)
            original=(probe/'qualification.json').read_bytes();q=json.loads(original)
            for field,value in [('status','failed_incomplete'),('sources_unchanged',False)]:
                altered=deepcopy(q);altered[field]=value;(probe/'qualification.json').write_text(json.dumps(altered))
                with self.subTest(field=field),self.assertRaises(ValueError):load_completed_baseline(root,probe,runtime=runtime)
            (probe/'qualification.json').write_bytes(original)
            owner_path=owner.parent/'command/owner.json';owned=json.loads(owner_path.read_bytes());owned['owned_start_ticks']=0;owner_path.write_text(json.dumps(owned))
            out=root/'reports/new';out.mkdir()
            with self.assertRaises(ValueError):freeze_completed_baseline(root,probe,owner,out,runtime=runtime)

    def test_retained_source_cannot_be_a_symlink_to_the_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);probe,runtime,_=rejected_fixture(root)
            target=probe/'sources/labenv/spatial_fem.py';target.unlink();target.symlink_to(root/'labenv/spatial_fem.py')
            with self.assertRaises(ValueError):load_completed_baseline(root,probe,runtime=runtime)


if __name__=='__main__':unittest.main()
