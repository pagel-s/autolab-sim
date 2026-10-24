"""Pure fixtures/source checks only. No native scene, port or solver execution."""
import ast
from copy import deepcopy
import hashlib
import importlib
import json
from pathlib import Path
import sys
import tempfile
import types
import unittest


# Explicit project root for direct owned entrypoints.
import sys as _project_sys
from pathlib import Path as _ProjectPath
_project_sys.path.insert(0, str(_ProjectPath(__file__).resolve().parents[1]))

from labenv.cpu_contact_contract_v1 import DOMAIN
from integrations.arena.native_solid_port_v1 import boundary_faces,retain_json,rotate_xyzw
from labenv.stored_elastic_room_contract_v1 import StoredElasticEnergyDomain,solid_handling_intent,verify_native_properties
from integrations.arena.native_solid_configuration_v1 import (actual_geometry_contract,verify_provider_package,
    room_output_paths,compose_native_room_configuration,ROOM_PHYSICS_DT_S,ROOM_DECIMATION)

HERE=Path(__file__).resolve().parents[1]
class FixtureRegistry:
    profile_sha256='a'*64


def acquired():
    return {'fresh_acquisition_verified':True,'profile_sha256':'a'*64,'metrics':{'energy_J':.007},
        'job_id':'world-0-epoch-1-job-1','specimen_id':'solid-0','public_curve':{'path':'private/curve.json','sha256':'b'*64},
        'world':0,'epoch':1,'support_revision':2,'actual_body_mass_kg':.008,'private_source_parameters':{'mass':.008}}


def actual_properties():
    intent=solid_handling_intent();I=[v for row in intent['expected_float32_rigid_inertia_kg_m2'] for v in row]
    return verify_native_properties(intent['expected_float32_mass_kg'],I,[0,0,0,0,0,0,1],intent['dimensions_m'])


class ContractTests(unittest.TestCase):
    def setUp(self): self.domain=StoredElasticEnergyDomain(FixtureRegistry(),['solid-0'],'unused-fixture')
    def test_flexible_plan_no_inserted_diagnostic(self):
        plan={'schema_version':'native-stored-elastic-plan-candidate-1','commands':[{'action':'weigh'},{'action':'acquire_stored_elastic_energy'},{'action':'accept_result'}]}
        result=self.domain.compile_plan(plan)
        self.assertEqual([r['kind'] for r in result],['weigh','assay','accept'])
    def test_only_declared_solid_assay_not_BEAR_or_strain_alias(self):
        for action in ('compress','retrieve_published_compression','assay'):
            with self.assertRaises(ValueError):self.domain.compile_plan({'schema_version':'native-stored-elastic-plan-candidate-1','commands':[{'action':action},{'action':'accept_result'}]})
        with self.assertRaises(ValueError):self.domain.compile_plan({'schema_version':'native-stored-elastic-plan-candidate-1','commands':[{'action':'acquire_stored_elastic_energy','strain':.08},{'action':'accept_result'}]})
    def test_recovery_plan_still_explicit(self):
        cmds=[{'action':a} for a in ('weigh','inspect_support','withdraw_support','weigh','acquire_stored_elastic_energy','accept_result')]
        result=self.domain.compile_plan({'schema_version':'native-stored-elastic-plan-candidate-1','commands':cmds})
        self.assertEqual([r.get('label') for r in result if r['kind']=='weigh'],['initial','fresh'])
    def test_request_world_epoch_operation_exact(self):
        cmd=self.domain.assay_command(0,{'kind':'assay','stored_elastic_energy':True},epoch=2,operation_index=9)
        self.assertEqual(cmd['attempt_id'],'world-0-epoch-2-operation-9')
        with self.assertRaises(ValueError):self.domain.assay_command(1,{'stored_elastic_energy':True},epoch=2,operation_index=9)
    def test_public_projection_never_private_mass_or_paths(self):
        value=self.domain.public_projection(acquired());serialized=json.dumps(value)
        for forbidden in ('actual_body_mass','private_source','private/curve','true_body_mass'):
            self.assertNotIn(forbidden,serialized)
        self.assertEqual(value['energy_J'],.007)
        self.assertFalse(value['empirical_material_validity'])
    def test_unacquired_energy_refused(self):
        row=acquired();row['fresh_acquisition_verified']=False
        with self.assertRaises(ValueError):self.domain.public_projection(row)
    def test_evaluation_uses_physically_acquired_kg(self):
        result=self.domain.evaluate(assay=acquired(),mass_measurement={'kg':.003,'revision':2},support_revision=2,body_mass_kg=.008,world=0,epoch=1,job_id='world-0-epoch-1-job-1')
        self.assertFalse(result['scientifically_valid']);self.assertAlmostEqual(result['accepted_score_J_per_kg'],.007/.003)
    def test_stale_support_and_wrong_specimen_refused(self):
        for changed in ('revision','epoch','world','specimen'):
            args=dict(assay=acquired(),mass_measurement={'kg':.008,'revision':2},support_revision=2,body_mass_kg=.008,world=0,epoch=1,job_id='world-0-epoch-1-job-1')
            if changed=='revision':args['mass_measurement']['revision']=1
            elif changed=='specimen':args['assay']['specimen_id']='Schwarz-P'
            else:args['assay'][changed]+=1
            with self.assertRaises(ValueError):self.domain.evaluate(**args)
    def test_native_expected_and_actual_nodal_inertias_distinct(self):
        actual=actual_properties();self.assertEqual(actual['actual_COM_m'],[0,0,0])
        self.assertNotAlmostEqual(actual['actual_rigid_inertia_kg_m2'][0][0],1.80000023e-6,delta=1e-8)
        self.assertFalse(solid_handling_intent()['CPU_continuum_nodal_rigid_inertia_equivalence_qualified'])
    def test_non8g_actual_native_props_refused(self):
        p=actual_properties();I=sum(p['actual_rigid_inertia_kg_m2'],[])
        with self.assertRaises(ValueError):verify_native_properties(.013824,I,[0,0,0,0,0,0,1],DOMAIN['dimensions_m'])
    def test_offset_com_or_scaled_proxy_refused(self):
        p=actual_properties();I=sum(p['actual_rigid_inertia_kg_m2'],[])
        with self.assertRaises(ValueError):verify_native_properties(.008,I,[0,0,.02,0,0,0,1],DOMAIN['dimensions_m'])
        with self.assertRaises(ValueError):verify_native_properties(.008,I,[0,0,0,0,0,0,1],[.03,.03,.04])
    def test_actual_geometry_projection_keeps_frame_transform(self):
        p=actual_properties();model={'rest_positions_m':[[0,0,.0203]]*216,'particle_mass':[.008/216]*216,'tetrahedra':[[0,1,2,3]]*625}
        readback={'schema_version':'native-solid-zero-step-property-readbacks-candidate-1','observed_SDK_root_view_properties':True,'worlds':[dict(world=0,**p)]}
        result=actual_geometry_contract(readback,world=0,cpu_model=model,cpu_model_artifact={'path':'fixture/model','sha256':'4e8207a5432c9707097ca07df7a39a9c8c1cf5ee663ef074d97419b93bbba4e1'},native_readback_artifact={'path':'fixture/actual','sha256':'c'*64})
        self.assertAlmostEqual(result['CPU_fixture_frame_to_rigid_body_translation_m'][2],-.0203)
        self.assertEqual(result['actual_COM_m'],[0,0,0]);self.assertFalse(result['geometry_readback_source_independently_qualified'])
    def test_analytic_intent_not_accepted_as_actual_receipt(self):
        with self.assertRaises((ValueError,KeyError)):
            actual_geometry_contract(solid_handling_intent(),world=0,cpu_model={},cpu_model_artifact={},native_readback_artifact={})
    def test_boundary_faces_remove_interior_shared_face(self):
        faces=boundary_faces([[0,1,2,3],[0,2,1,4]])
        self.assertEqual(len(faces),6);self.assertNotIn([0,1,2],[sorted(f) for f in faces])
    def test_nonmanifold_mesh_refused(self):
        with self.assertRaises(ValueError):boundary_faces([[0,1,2,3],[0,2,1,4],[0,1,2,5]])
    def test_actual_quaternion_rotates_upper_platen_offset(self):
        s=2**-.5;v=rotate_xyzw([0,0,-s,s],[0,-.0975,-.16])
        self.assertAlmostEqual(v[0],-.0975);self.assertAlmostEqual(v[1],0.);self.assertAlmostEqual(v[2],-.16)
    def test_changed_same_tick_or_traversal_cannot_overwrite_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            ref=retain_json(folder,'x/state.json',{'actual':1});self.assertEqual(ref,retain_json(folder,'x/state.json',{'actual':1}))
            with self.assertRaises(ValueError):retain_json(folder,'x/state.json',{'actual':2})
            with self.assertRaises(ValueError):retain_json(folder,'../escape.json',{})
    def test_candidate_imports_have_no_SDK_side_effects(self):
        before=set(sys.modules)
        importlib.import_module('integrations.arena.native_async_scientific_core_v1')
        importlib.import_module('integrations.arena.native_solid_port_v1')
        importlib.import_module('integrations.arena.native_solid_configuration_v1')
        self.assertFalse(any(name.split('.')[0] in {'torch','warp','newton','isaaclab','pxr'} for name in set(sys.modules)-before))
    def test_no_synchronous_solver_in_new_core(self):
        tree=ast.parse((HERE/'integrations/arena/native_async_scientific_core_v1.py').read_text())
        calls=[node for node in ast.walk(tree) if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='dispatch']
        self.assertEqual(len(calls),1);self.assertEqual(len(calls[0].args),1)
        self.assertFalse(any(isinstance(n,ast.Name) and n.id=='NativeInstrumentJobs' for n in ast.walk(tree)))
    def test_port_fingerprint_actual_and_noncolliding_not_fake(self):
        source=(HERE/'integrations/arena/native_solid_port_v1.py').read_text()
        for required in ('root_view.get_transforms()','root_view.get_masses()','root_view.get_inertias()','root_view.get_coms()',
                         'GetFilteredPairsRel().GetTargets()','GetPointsAttr().Get()','normal_force_matrix_w','UsdPhysics.CollisionAPI'):
            self.assertIn(required,source)
        self.assertNotIn('run_owned(',source);self.assertNotIn('solve_jobs(',source)
    def test_provider_package_binds_actual_imports_not_just_manifest(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);sources={};old={}
            names=('labenv.cpu_contact_contract_v1','labenv.owned_cpu_contact_jobs_v1','labenv.room_cpu_contact_adapter_v1')
            try:
                for name in names:
                    old[name]=sys.modules.get(name);path=root/(name+'.py');path.write_text('# explicit fixture module\n')
                    sys.modules[name]=types.SimpleNamespace(__file__=str(path))
                    sources[path.name]=hashlib.sha256(path.read_bytes()).hexdigest()
                payload={'schema_version':'native-cpu-contact-provider-package-candidate-1','source_sha256':sources,'public_modules':list(names)}
                registry=types.SimpleNamespace(root=root)
                artifact=retain_json(root,'package.json',payload)
                self.assertEqual(verify_provider_package(registry,artifact).sha256,artifact['sha256'])
                other=root/'unbound.py';other.write_text('# same API different unbound code\n');sys.modules[names[1]]=types.SimpleNamespace(__file__=str(other))
                with self.assertRaises(ValueError):verify_provider_package(registry,artifact)
            finally:
                for name,value in old.items():
                    if value is None:sys.modules.pop(name,None)
                    else:sys.modules[name]=value
    def test_actuator_motion_reads_custody_before_writer(self):
        tree=ast.parse((HERE/'integrations/arena/native_solid_port_v1.py').read_text())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='NativeSolidPort')
        advance=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='advance')
        calls=[(n.lineno,n.func.attr) for n in ast.walk(advance) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
        self.assertLess(min(n for n,name in calls if name=='_motion_interlock'),min(n for n,name in calls if name=='_set_z'))
    def test_normal_completion_does_not_teleport_actuator(self):
        tree=ast.parse((HERE/'integrations/arena/native_solid_port_v1.py').read_text())
        cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='NativeSolidPort')
        reset=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='reset_representation')
        self.assertFalse(any(isinstance(n,ast.Attribute) and n.attr=='write_root_pose_to_sim_index' for n in ast.walk(reset)))

    def test_shutdown_keeps_owned_drain_separate_from_physics(self):
        tree=ast.parse((HERE/'integrations/arena/native_solid_configuration_v1.py').read_text())
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='poll_provider_shutdown')
        calls=[n.func.attr for n in ast.walk(function) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute)]
        self.assertIn('dispatch',calls);self.assertIn('close_after_drain',calls);self.assertNotIn('step',calls);self.assertNotIn('kill',calls)


    def test_actual_immutable_base_configure_composes_new_room_clock(self):
        # Execute only the actual base function's config assignments with fake
        # config classes, not the native module or any SDK constructor.
        source=HERE/'integrations/arena/furnished_workflow_scene_v3.py'
        tree=ast.parse(source.read_text())
        outer=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='configuration')
        inner=next(n for n in outer.body if isinstance(n,ast.FunctionDef) and n.name=='configure')
        old_action=object();old_observation=object()
        namespace={'Actions':lambda:types.SimpleNamespace(laboratory=old_action),
                   'NativeWorkflowObservations':lambda:old_observation}
        exec(compile(ast.Module(body=[inner],type_ignores=[]),str(source),'exec'),namespace)
        base=namespace['configure']
        before=base(types.SimpleNamespace(sim=types.SimpleNamespace(),decimation=0))
        self.assertEqual(before.sim.dt,1/240.)
        action,observations,rewards=object(),object(),object()
        cfg=types.SimpleNamespace(sim=types.SimpleNamespace(),decimation=0)
        observed=compose_native_room_configuration(cfg,base,action=action,observations=observations,rewards=rewards)
        self.assertIs(observed,cfg);self.assertEqual(cfg.sim.dt,1/120.)
        self.assertEqual(cfg.sim.dt,ROOM_PHYSICS_DT_S);self.assertEqual(cfg.decimation,ROOM_DECIMATION)
        self.assertIs(cfg.actions.laboratory,action);self.assertIs(cfg.observations,observations);self.assertIs(cfg.rewards,rewards)

    def test_existing_room_output_gets_distinct_fresh_relative_jobs_child(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);room=root/'reports/native-room-fixture';room.mkdir(parents=True)
            (room/'dynamics-sdk-sources').mkdir();(room/'admission.json').write_text('fixture only')
            a=room_output_paths(root,room);b=room_output_paths(root,'reports/native-room-fixture')
            self.assertEqual(a,b);self.assertEqual(a[0],room)
            self.assertEqual(a[1],'reports/native-room-fixture/cpu-jobs')
            self.assertFalse((root/a[1]).exists())
            # Mirrors jobs' fresh directory requirement while retaining the
            # existing native report/readback directory unchanged.
            (root/a[1]).mkdir(parents=True,exist_ok=False)
            self.assertTrue((room/'dynamics-sdk-sources').is_dir())
            self.assertEqual((room/'admission.json').read_text(),'fixture only')
            with self.assertRaises(ValueError):room_output_paths(root,room)

    def test_room_output_outside_missing_or_report_root_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);(root/'reports').mkdir();outside=root/'other';outside.mkdir()
            for bad in (outside,'reports',root/'reports/missing',root/'reports/../other'):
                with self.subTest(bad=bad),self.assertRaises(ValueError):room_output_paths(root,bad)

    def test_dangling_jobs_symlink_never_reused(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);room=root/'reports/room';room.mkdir(parents=True)
            (room/'cpu-jobs').symlink_to(room/'not-created')
            with self.assertRaises(ValueError):room_output_paths(root,room)


if __name__=='__main__':unittest.main()
