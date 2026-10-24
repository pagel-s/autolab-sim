"""Scientific domain and source-only port boundaries; no native execution claim."""
import ast
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from labenv.native_measurement_domain_v1 import RecordedCompressionDomain, verify_handling_geometry
from labenv.native_source_skill_protocol_v1 import SKILLS, decode_skill, public_state, vector_schema, vector_observation
from labenv.native_recorded_compression_v1 import source_specimen_contract, retrieve_recorded_batch


def local_fixture_module(name):
    # Native SDK environments may install an unrelated regular `tests` package.
    # Load these exact local fixture bytes rather than whichever package wins.
    spec=importlib.util.spec_from_file_location(name,Path(__file__).with_name(name+'.py'))
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


protocol_tests=local_fixture_module('test_native_skill_protocol')
NETWORK,STATE=protocol_tests.NETWORK,protocol_tests.STATE
recorded_tests=local_fixture_module('test_native_recorded_compression_v1')


class NativeMeasurementDomainTests(unittest.TestCase):
    def domain(self):
        # No data is fabricated as a qualified source result by this public-view fixture.
        return RecordedCompressionDomain.__new__(RecordedCompressionDomain)

    def assay(self):
        return dict(schema_version="native-recorded-compression-observation-1", source_kind="recorded_data",
                    measurement_kind="bear-recorded-specific-absorption",
                    author_reported_energy_J=2.5, job_id="world-0-epoch-2-job-1",specimen_id="source-A",
                    curve_artifact={"path":"recorded-curves/sample.csv","sha256":"0"*64})

    def test_public_projection_excludes_hidden_mass_source_parameters_and_score(self):
        baseline = self.assay()
        extra = {**baseline,"recorded_mass_kg":.008,"source_parameters":{"mass":8.},
                 "historical_specific_energy_J_per_kg":312.5,"evaluation":{"scientifically_valid":True}}
        extra["curve_artifact"] = {**extra["curve_artifact"],"hidden_mass":.008}
        before = deepcopy(extra)
        view = public_state({**STATE,"assay":extra,"evaluation":{"true_body_mass_kg":.008}},[],NETWORK,self.domain())
        self.assertEqual(view,public_state({**STATE,"assay":baseline},[],NETWORK,self.domain()))
        self.assertEqual(extra,before)
        wire=json.dumps(view)
        for name in ("recorded_mass","source_parameters","historical_specific","true_body_mass","scientifically_valid","elastic_strain_energy"):
            self.assertNotIn(name,wire)
        self.assertEqual(view['assay']['energy_J'],2.5)
        self.assertEqual(len(vector_observation(view,NETWORK)),len(vector_schema(NETWORK)['fields']))

    def test_source_skill_and_plan_have_no_elastic_alias_or_inserted_diagnostic(self):
        self.assertEqual(decode_skill(7,NETWORK),('retrieve_published_compression',{'kind':'assay','recorded_compression':True}))
        plan=dict(schema_version='native-source-scientific-plan-1',commands=[
            dict(action='weigh'),dict(action='move_sample',destination='compression'),
            dict(action='retrieve_published_compression'),dict(action='accept_result')])
        result=self.domain().compile_plan(plan)
        self.assertEqual([r['kind']for r in result],['weigh','move_sample','assay','accept'])
        self.assertEqual(len(result),4)
        for forbidden in ('elastic','strain','inspect_support','withdraw_support'):
            self.assertNotIn(forbidden,json.dumps(result))
        for bad in (True,7.,-1,10):
            with self.assertRaises(ValueError):decode_skill(bad,NETWORK)
        for action in ('spatial_compression','elastic_test','compression_test'):
            bad=deepcopy(plan);bad['commands'][2]={'action':action}
            with self.assertRaises(ValueError):self.domain().compile_plan(bad)
        bad=deepcopy(plan);bad['commands'][2]['strain']=.08
        with self.assertRaises(ValueError):self.domain().compile_plan(bad)

    def test_cross_domain_or_nonfinite_result_cannot_enter_public_projection(self):
        for mutation in ({'source_kind':'fresh_simulation'},{'measurement_kind':'different-energy'},
                         {'author_reported_energy_J':float('nan')},
                         {'elastic_strain_energy_J':2.5},{'within_declared_domain':True}):
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                self.domain().public_projection({**self.assay(),**mutation})
        self.assertEqual(self.domain().public_projection({**self.assay(),'author_reported_energy_J':0.})['energy_J'],0.)

    def test_balance_fixture_applicability_does_not_follow_a_sample_to_another_station(self):
        event=dict(outcome='support_observation',external_support_force_N=0.,revision=3,step=80)
        deposit=dict(outcome='verified_deposit',station='compression',step=70)
        state={**STATE,'loaded_station':'compression'}
        value=public_state(state,[deposit,event],NETWORK,self.domain())
        self.assertEqual(value['external_support_sensor']['station'],'balance')
        self.assertFalse(value['external_support_sensor']['sample_at_sensor_station'])
        self.assertFalse(value['external_support_sensor']['current'])
        value=public_state(STATE,[{**deposit,'station':'balance'},event],NETWORK,self.domain())
        self.assertTrue(value['external_support_sensor']['current'])

    def test_actual_geometry_readout_units_and_noncentered_com_are_rejected(self):
        dims=[[.035,.03,.04]];pose=[[0.,0.,0.,0.,0.,0.,1.]]
        verify_handling_geometry(dims,pose,1)
        for bad_dims,bad_pose in (([[35.,30.,40.]],pose),(dims,[[.001,0.,0.,0.,0.,0.,1.]]),
                                 (dims,[[0.,0.,0.,0.,0.,0.,2.]])):
            with self.assertRaises(ValueError):verify_handling_geometry(bad_dims,bad_pose,1)

    def test_source_bound_acceptance_scores_biased_mass_without_silently_repairing_it(self):
        # The real parser and retained-byte verifier operate on a hand-authored
        # miniature archive here. This tests scoring/lineage, not native physics.
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)
            specimens=recorded_tests.NativeRecordedCompressionTests.fixture(self,output)
            contract=source_specimen_contract(specimens)
            job=recorded_tests.NativeRecordedCompressionTests.parameters(self,specimens)
            assay=retrieve_recorded_batch([job],contract,output/'batch',artifact_root=output)[0]
            domain=self.domain();domain.specimens=specimens['specimens'];domain.output=output
            arguments=dict(assay=assay,support_revision=3,body_mass_kg=.008,
                           world=0,epoch=2,job_id=job['native_job_id'])
            valid=domain.evaluate(mass_measurement=dict(kg=.008,revision=3),**arguments)
            biased=domain.evaluate(mass_measurement=dict(kg=.004,revision=3),**arguments)
            self.assertTrue(valid['scientifically_valid'])
            self.assertFalse(biased['scientifically_valid'])
            self.assertEqual(biased['accepted_score_J_per_kg'],375.)
            self.assertEqual(biased['measured_mass_kg'],.004)
            self.assertEqual(valid['author_reported_energy_J'],1.5)
            for mutation in ({'world':1},{'epoch':3},{'body_mass_kg':.009}):
                with self.subTest(mutation=mutation),self.assertRaises(ValueError):
                    domain.evaluate(mass_measurement=dict(kg=.008,revision=3),**{**arguments,**mutation})
            with self.assertRaises(ValueError):
                domain.evaluate(mass_measurement=dict(kg=.008,revision=2),**arguments)
            changed=deepcopy(assay);changed['author_reported_energy_J']=3.
            with self.assertRaises(ValueError):
                domain.evaluate(mass_measurement=dict(kg=.008,revision=3),**{**arguments,'assay':changed})

    def test_motor_port_changes_only_declared_domain_acceptance_and_contact_threshold(self):
        root=Path(__file__).resolve().parents[1]
        def methods(path,class_name):
            parsed=ast.parse((root/path).read_text())
            cls=next(n for n in parsed.body if isinstance(n,ast.ClassDef)and n.name==class_name)
            return {m.name:m for m in cls.body if isinstance(m,ast.FunctionDef)}
        old=methods('integrations/arena/furnished_workflow_core_v2.py','NativeFurnishedWorkflow')
        new=methods('integrations/arena/furnished_scientific_core_v1.py','NativeScientificWorkflow')
        self.assertEqual(set(old),set(new))
        for name in old.keys()-{'__init__','advance'}:
            self.assertEqual(ast.dump(old[name]),ast.dump(new[name]),name)
        def normalized(node):
            node=deepcopy(node)
            for n in ast.walk(node):
                if isinstance(n,ast.If) and isinstance(n.test,ast.Compare) and ast.unparse(n.test)=="kind == 'accept'":
                    n.body=[ast.Pass()]
                if isinstance(n,ast.Compare) and isinstance(n.left,ast.Name) and n.left.id=='force' and isinstance(n.ops[0],ast.Lt):
                    n.comparators=[ast.Constant(value=.04)]
                if isinstance(n,ast.Constant) and isinstance(n.value,str) and n.value.startswith('Native physically loaded'):
                    n.value='Native physically loaded instrument refused:'
                if isinstance(n,ast.Name) and n.id=='TracedBalanceAcquisition':
                    n.id='BalanceAcquisition'
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='observe':
                    n.keywords=[k for k in n.keywords if k.arg!='step']
                if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='event':
                    n.keywords=[k for k in n.keywords if k.arg not in ('acquisition_inputs','accepted_force_window_N')]
            return ast.dump(node)
        self.assertEqual(normalized(old['advance']),normalized(new['advance']))


if __name__=='__main__':unittest.main()
