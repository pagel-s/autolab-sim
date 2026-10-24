"""Hand-authored record/parser/lineage tests; not published-data qualification."""
from contextlib import ExitStack
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile
import numpy as np

from scripts.recorded_materials import RecordedCompression
from labenv.native_recorded_compression_v1 import (
    source_specimen_contract,validate_parameters,retrieve_recorded_batch,verify_observation,sha)
from labenv.native_recorded_compression_v1 import NativeRecordedCompressionInstrument


class NativeRecordedCompressionTests(unittest.TestCase):
    def fixture(self,root):
        table=b'n,theta,r,t,campaignid,mass,toughness\n8,75,2,0.7,1,8,1.5\n9,75,2,0.7,1,9,2\n'
        curve=b'Raw Data\nTime,Displacement,Force\n(s),(mm),(kN)\n0,0,0\n1,1,0.001\n2,2,0.002\n'
        archive=root/'hand-authored.zip'
        with zipfile.ZipFile(archive,'w')as z:
            z.writestr('parameterspace.csv',table)
            for n in(8,9):z.writestr(f'RawData_1/n{n}_theta75_r2_t0.7.csv',curve)
        specimens=dict(schema_version='native-specimens-1',specimens=[dict(id=f'fixture-{n}',mass_kg=n/1000.,compression=dict(campaign=1,n=n,theta=75,r=2,t=.7))for n in(8,9)])
        stack=ExitStack();self.addCleanup(stack.close)
        base='labenv.native_recorded_compression_v1.'
        stack.enter_context(patch(base+'RecordedCompression',side_effect=lambda**kwargs:RecordedCompression(archive=archive,**kwargs)))
        stack.enter_context(patch(base+'PARAMETERS_SHA256',hashlib.sha256(table).hexdigest()))
        stack.enter_context(patch(base+'ARCHIVE_SHA256',sha(archive)))
        stack.enter_context(patch(base+'ARCHIVE',archive))
        return specimens

    def parameters(self,specimens,world=0,epoch=2,sequence=1):
        row=specimens['specimens'][world]
        return dict(specimen_id=row['id'],world=world,epoch=epoch,native_job_id=f'world-{world}-epoch-{epoch}-job-{sequence}',
            compression_source=row['compression'],actual_body_mass_kg=row['mass_kg'],handling_dimensions_m=[.035,.03,.04])

    def test_source_mass_and_inertia_are_private_preparation_not_a_physics_claim(self):
        with tempfile.TemporaryDirectory()as tmp:
            specimens=self.fixture(Path(tmp));contract=source_specimen_contract(specimens)
            self.assertEqual(contract['masses_kg'],[.008,.009]);self.assertFalse(contract['physical_properties_provisioned'])
            self.assertFalse(contract['native_elastic_assay_qualified']);self.assertTrue(contract['private_evaluator_input'])
            changed=deepcopy(specimens);changed['specimens'][0]['mass_kg']=.0079
            with self.assertRaises(ValueError):source_specimen_contract(changed)

    def test_actual_parser_retrieval_has_relative_source_bytes_and_no_elastic_aliases(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);specimens=self.fixture(root);contract=source_specimen_contract(specimens)
            result=retrieve_recorded_batch([self.parameters(specimens)],contract,root/'batch',artifact_root=root)[0]
            self.assertEqual(result['author_reported_energy_J'],1.5)
            self.assertNotEqual(result['recorded_curve_diagnostics']['signed_machine_work_J'],1.5)
            self.assertNotIn('elastic_strain_energy_J',result);self.assertNotIn('within_declared_domain',result)
            self.assertFalse(Path(result['source_result_artifact']['path']).is_absolute())
            verified=verify_observation(result,specimen=specimens['specimens'][0],world=0,epoch=2,job_id='world-0-epoch-2-job-1',output=root)
            self.assertTrue(verified['source_binding_verified'])

    def test_world_epoch_specimen_mass_and_units_cannot_be_substituted(self):
        with tempfile.TemporaryDirectory()as tmp:
            specimens=self.fixture(Path(tmp));contract=source_specimen_contract(specimens);original=self.parameters(specimens)
            for key,value in [('world',1),('epoch',3),('specimen_id','other'),('actual_body_mass_kg',.009),('handling_dimensions_m',[35.,30.,40.])]:
                with self.subTest(key=key):
                    changed=deepcopy(original);changed[key]=value
                    with self.assertRaises(ValueError):validate_parameters(changed,contract)
            with self.assertRaises(ValueError):retrieve_recorded_batch([original,original],contract,Path(tmp)/'duplicate')

    def test_changed_energy_source_truth_or_elastic_flag_are_refused(self):
        with tempfile.TemporaryDirectory()as tmp:
            root=Path(tmp);specimens=self.fixture(root);contract=source_specimen_contract(specimens)
            result=retrieve_recorded_batch([self.parameters(specimens)],contract,root/'batch',artifact_root=root)[0]
            for key,value in [('author_reported_energy_J',2.),('recorded_mass_kg',.009),('within_declared_domain',True),('world',1),('epoch',3)]:
                with self.subTest(key=key):
                    altered=deepcopy(result);altered[key]=value
                    with self.assertRaises(ValueError):verify_observation(altered,specimen=specimens['specimens'][0],world=0,epoch=2,job_id='world-0-epoch-2-job-1',output=root)

    def test_rehashed_private_provider_record_and_curve_are_compared_to_actual_source(self):
        for kind in('provider','curve'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory()as tmp:
                root=Path(tmp);specimens=self.fixture(root);contract=source_specimen_contract(specimens)
                result=retrieve_recorded_batch([self.parameters(specimens)],contract,root/'batch',artifact_root=root)[0]
                key='source_result_artifact'if kind=='provider'else'curve_artifact';path=root/result[key]['path']
                if kind=='provider':
                    value=json.loads(path.read_bytes());value['author_reported_toughness_J']=9.;path.write_text(json.dumps(value))
                else:path.write_bytes(path.read_bytes()+b'3,3,0.003\n')
                result[key]['sha256']=sha(path)
                with self.assertRaises(ValueError):verify_observation(result,specimen=specimens['specimens'][0],world=0,epoch=2,job_id='world-0-epoch-2-job-1',output=root)

    def test_traversal_and_symlink_escape_cannot_supply_a_source_artifact(self):
        for kind in('traversal','symlink'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory()as tmp:
                root=Path(tmp);specimens=self.fixture(root);contract=source_specimen_contract(specimens);report=root/'report';report.mkdir()
                result=retrieve_recorded_batch([self.parameters(specimens)],contract,report/'batch',artifact_root=report)[0]
                original=report/result['source_result_artifact']['path'];outside=root/'outside.json';outside.write_bytes(original.read_bytes())
                if kind=='traversal':result['source_result_artifact']['path']='../outside.json'
                else:
                    original.unlink();original.symlink_to(outside)
                with self.assertRaises(ValueError):verify_observation(result,specimen=specimens['specimens'][0],world=0,epoch=2,job_id='world-0-epoch-2-job-1',output=report)

    def bridge_gate_fixture(self):
        # Pure state-boundary fixture; no native body, contact simulation or
        # actuator readback qualification is inferred from these input numbers.
        bridge=object.__new__(NativeRecordedCompressionInstrument)
        bridge.torch=SimpleNamespace(linalg=SimpleNamespace(vector_norm=np.linalg.norm))
        bridge.config=dict(station='compression',open_crosshead_z_m=.9)
        bridge.guard_config=dict(closed_z_m=.2,open_z_m=.8)
        bridge.network=dict(stations=[dict(id='compression',sample_position_m=[0.,0.,0.])])
        bridge.event=lambda *args,**kwargs:None
        jobs=SimpleNamespace(submit_calls=0)
        def forbidden_submit(*args,**kwargs):
            jobs.submit_calls+=1;raise AssertionError('Invalid loading/interlock reached submit')
        jobs.submit=forbidden_submit
        inputs=dict(sample_position=np.zeros(3),hand_position=np.array([-.3,0.,0.]),contacts=np.zeros((6,3)),jobs=jobs,epoch=2)
        inputs['contacts'][5,2]=.03
        return bridge,jobs,inputs

    def test_invalid_loading_and_unretracted_crosshead_cannot_submit_a_source_job(self):
        bridge,jobs,inputs=self.bridge_gate_fixture()
        state=dict(loaded_station='elsewhere',assay=None)
        self.assertEqual(bridge.handle(0,state,dict(kind='assay',recorded_compression=True),**inputs)[0],'refused')
        self.assertEqual(jobs.submit_calls,0)
        state=dict(loaded_station='compression',assay=None,recorded_cycle=dict(phase='verify_guard',parameters={}))
        bridge._readback=lambda *args:dict(guard_pose_m_xyzw=[0.,0.,.2,0.,0.,0.,1.],crosshead_pose_m_xyzw=[0.,0.,.85,0.,0.,0.,1.])
        with self.assertRaisesRegex(RuntimeError,'retracted'):bridge.handle(0,state,dict(kind='assay',recorded_compression=True),**inputs)
        self.assertEqual(jobs.submit_calls,0)

    def test_source_result_is_not_released_after_custody_is_lost_during_guard_opening(self):
        bridge,jobs,inputs=self.bridge_gate_fixture();inputs['contacts'][5]=0.
        state=dict(loaded_station='compression',assay=None,recorded_cycle=dict(phase='verify_open',job_id='world-0-epoch-2-job-1',result=dict(source_kind='recorded_data')))
        bridge._readback=lambda *args:dict(guard_pose_m_xyzw=[0.,0.,.8,0.,0.,0.,1.],crosshead_pose_m_xyzw=[0.,0.,.9,0.,0.,0.,1.])
        with self.assertRaisesRegex(RuntimeError,'custody lost'):bridge.handle(0,state,dict(kind='assay',recorded_compression=True),**inputs)
        self.assertIsNone(state['assay']);self.assertEqual(jobs.submit_calls,0)


if __name__=='__main__':unittest.main()
