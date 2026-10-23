"""V2 evidence adversaries: abstention, numerical profiles and raw SDK rewards."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import shutil
import unittest

import numpy as np

from integrations.arena.native_scientist_audit_v2 import (actor_checks,checks_pass,physical_checks,
    profile_checks,prerequisite_checks,reconstructed_state,reward_assessment,reward_checks,trace_evidence,REWARD_WEIGHTS)
from labenv.native_skill_protocol import public_state
from labenv.native_spatial_profile_v1 import load_qualified_profile
from labenv.spatial_fem import elastic_evidence
from tests.test_native_scientist_audit_v1 import NETWORK,event,initial,actor_record,add_choice
from tests.test_native_spatial_profile_v1 import raw_fixture
from tests.test_native_reward_contract_v1 import valid_events,NETWORK as REWARD_NETWORK


class NativeScientistV2InterfaceTests(unittest.TestCase):
    def test_agent_can_abstain_before_any_robot_delivery_without_inserted_action(self):
        events=[event('episode_started')];actor=actor_record('completed')
        receipt=add_choice(actor,9,public_state(initial(),events,NETWORK),step=0,count=1,status='stopped_unresolved')
        events.append(event('stopped_unresolved'))
        rows=actor_checks(actor,events,[receipt],NETWORK,execution_status='completed')
        self.assertTrue(checks_pass(rows),rows)
        state=reconstructed_state(events,actor['deliveries'],NETWORK,1)
        self.assertTrue(state['done']);self.assertFalse(state['ready']);self.assertFalse(state['running'])
        episode=dict(operational_success=False,terminal_evaluation=dict(status='unresolved',scientifically_valid=None),completed_step=0)
        self.assertEqual(physical_checks(events,NETWORK,.008,episode)[1],'unresolved_agent')
        bad=deepcopy(actor);bad['deliveries'][0]['code']=1
        self.assertFalse(checks_pass(actor_checks(bad,events,[receipt],NETWORK,execution_status='completed')))


class NativeScientistV2NumericalTests(unittest.TestCase):
    def fixture(self,root):
        probe,runtime=raw_fixture(root)
        numerical=json.loads((probe/'admission.json').read_text())
        for world,item in enumerate(numerical['baseline_traces']):
            path=root/'reports/native-furnished-solid-refinement-002/substeps-08-iterations-12'/f'job-{world}/spatial-trace.json'
            path.parent.mkdir(parents=True);path.write_bytes((root/item['original_path']).read_bytes())
            item['original_path']=str(path.relative_to(root))
        (probe/'admission.json').write_text(json.dumps(numerical))
        profile=load_qualified_profile(root,probe,runtime=runtime)
        folder=root/'reports/actual';folder.mkdir()
        (folder/'numerical-profile.json').write_text(json.dumps(profile))
        numerical=json.loads((probe/'admission.json').read_text())
        admission=dict(source_sha256=deepcopy(numerical['source_sha256']),frozen_input_sha256={'numerical-profile.json':hashlib.sha256((folder/'numerical-profile.json').read_bytes()).hexdigest()})
        network=dict(spatial_instrument=dict(material={k:profile['physical_parameters'][k]for k in ('young_pa','poisson','cells')}))
        record=dict(qualified_numerical_profile=deepcopy(profile))
        def read(path,raw=False):return path.read_bytes()if raw else json.loads(path.read_text())
        return profile,admission,record,network,probe,folder,read

    def test_all_seven_raw_profiles_and_both_worlds_are_reopened(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
            rows=profile_checks(p,a,r,n,[],root,f,read,read)
            self.assertTrue(checks_pass(rows),[x for x in rows if not x['passed']])
            p['raw_artifact_sha256'].pop(next(iter(p['raw_artifact_sha256'])))
            self.assertFalse(checks_pass(profile_checks(p,a,r,n,[],root,f,read,read)))

    def test_rehashed_original_and_copied_baseline_cannot_hide_force_disagreement(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
            admission_path=probe/'admission.json';numerical=read(admission_path);item=numerical['baseline_traces'][0]
            original=root/item['original_path'];copied=probe/item['copied_path'];trace=read(copied)
            trace['frames'][0]['upper_reaction_N'][2]+=.5
            raw=json.dumps(trace).encode();original.write_bytes(raw);copied.write_bytes(raw);sha=hashlib.sha256(raw).hexdigest();item['sha256']=sha
            admission_path.write_text(json.dumps(numerical));p['admission_sha256']=hashlib.sha256(admission_path.read_bytes()).hexdigest()
            for path in(original,copied):p['raw_artifact_sha256'][str(path.relative_to(root))]=sha
            r['qualified_numerical_profile']=deepcopy(p);(f/'numerical-profile.json').write_text(json.dumps(p));a['frozen_input_sha256']['numerical-profile.json']=hashlib.sha256((f/'numerical-profile.json').read_bytes()).hexdigest()
            rows=profile_checks(p,a,r,n,[],root,f,read,read)
            self.assertFalse(checks_pass(rows))
            self.assertTrue(any('all_actual_trajectories_equivalent'in c['name']and not c['passed']for c in rows))

    def test_graph_grouping_cannot_change_under_the_same_physics_profile(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
            job=read(probe/'loaded-inputs.json')['inputs'][0]
            trace=read(probe/'substeps-64-iterations-96/job-0/spatial-trace.json')
            trace['numerics']['graph_capture_substeps']=64
            with self.assertRaises(ValueError):trace_evidence(trace,job,64,96)
            numerical=read(probe/'admission.json');numerical['baseline_replay_tolerances']['force_atol_N']=20.
            (probe/'admission.json').write_text(json.dumps(numerical))
            p['admission_sha256']=hashlib.sha256((probe/'admission.json').read_bytes()).hexdigest();r['qualified_numerical_profile']=deepcopy(p)
            (f/'numerical-profile.json').write_text(json.dumps(p));a['frozen_input_sha256']['numerical-profile.json']=hashlib.sha256((f/'numerical-profile.json').read_bytes()).hexdigest()
            rows=profile_checks(p,a,r,n,[],root,f,read,read)
            self.assertFalse(checks_pass(rows))
            self.assertTrue(any('bounded_graph_grouping_and_original_replay_tolerances'in c['name']and not c['passed']for c in rows))

    def test_rehashed_worker_command_or_coordinator_lease_substitution_is_rejected(self):
        for mutation in ('command','coordinator','terminal'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as name:
                root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
                path=probe/'owned-workers/substeps-64-iterations-96/owner.json';owner=read(path)
                if mutation=='command':owner['command'][-1]='12'
                if mutation=='coordinator':owner['coordinator_pid']+=1
                if mutation=='terminal':owner['stopped']=False
                path.write_text(json.dumps(owner));sha=hashlib.sha256(path.read_bytes()).hexdigest()
                qpath=probe/'qualification.json';qualification=read(qpath);qualification['profiles'][-1]['worker_sha256']=sha;qpath.write_text(json.dumps(qualification))
                p['qualification_sha256']=hashlib.sha256(qpath.read_bytes()).hexdigest();p['raw_artifact_sha256'][str(path.relative_to(root))]=sha
                r['qualified_numerical_profile']=deepcopy(p);(f/'numerical-profile.json').write_text(json.dumps(p));a['frozen_input_sha256']['numerical-profile.json']=hashlib.sha256((f/'numerical-profile.json').read_bytes()).hexdigest()
                rows=profile_checks(p,a,r,n,[],root,f,read,read)
                self.assertFalse(checks_pass(rows))
                self.assertTrue(any('actual_clean_owned_worker'in c['name']and not c['passed']for c in rows))

    def test_rehashed_bad_nodal_data_or_changed_solver_profile_cannot_inherit_pass(self):
        for change in ('nodes','numerics'):
            with self.subTest(change=change),tempfile.TemporaryDirectory()as name:
                root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
                path=probe/'substeps-64-iterations-96/job-1/spatial-trace.json';trace=read(path)
                if change=='nodes':trace['frames'][0]['positions_m'][-1][2]-=.003
                else:trace['numerics']['iterations']=12
                path.write_text(json.dumps(trace))
                # Even coordinated digest substitutions do not fix wrong physics.
                sha=hashlib.sha256(path.read_bytes()).hexdigest();p['raw_artifact_sha256'][str(path.relative_to(root))]=sha
                with self.assertRaises(ValueError):trace_evidence(trace,read(probe/'loaded-inputs.json')['inputs'][1],64,96)

    def test_fresh_selected_specimen_must_use_exact_qualified_physics(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
            job=dict(specimen_id='world-0-epoch-2-specimen',**deepcopy(p['physical_parameters']))
            job['young_pa']=60000.
            events=[event('assay_submitted',parameters=job)]
            rows=profile_checks(p,a,r,n,events,root,f,read,read)
            self.assertFalse(checks_pass(rows))
            self.assertTrue(any('exact_loaded_qualified_physical_profile'in x['name']and not x['passed']for x in rows))

    def test_fresh_actual_batch_requires_selected_profile_runtime_and_source_copies(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
            source=probe/'substeps-64-iterations-96';target=f/'spatial-batches/batch-000';target.mkdir(parents=True)
            for name in ('spatial_process_refined_v2.py','spatial_process_kernels.py','spatial_fem.py'):shutil.copy2(source/name,target/name)
            job=dict(specimen_id='world-0-epoch-2-specimen',**deepcopy(p['physical_parameters']))
            trace=read(source/'job-0/spatial-trace.json');trace['specimen_id']=job['specimen_id']
            path=target/'job-0/spatial-trace.json';path.parent.mkdir();path.write_text(json.dumps(trace))
            result=read(source/'batch.json')['results'][0];result.update(specimen_id=job['specimen_id'],trace_artifact=str(path),trace_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            batch=read(source/'batch.json');batch.update(status='passed',inputs=[job],results=[result],world_count=1,newton_world_count=1,world_ids=[0]*216)
            batch_path=target/'batch.json';batch_path.write_text(json.dumps(batch));events=[event('assay_submitted',parameters=job)]
            rows=profile_checks(p,a,r,n,events,root,f,read,read)
            self.assertTrue(checks_pass(rows),[x for x in rows if not x['passed']])
            batch['numerical_profile']['solver_iterations']=12;batch_path.write_text(json.dumps(batch))
            self.assertFalse(checks_pass(profile_checks(p,a,r,n,events,root,f,read,read)))
            batch['numerical_profile']['solver_iterations']=96;batch_path.write_text(json.dumps(batch))
            (target/'spatial_fem.py').write_text('unqualified_source = 1\n')
            self.assertFalse(checks_pass(profile_checks(p,a,r,n,events,root,f,read,read)))

    def test_correct_energy_cannot_mask_wrong_physical_dimensions_or_grid_resolution(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
            trace=read(probe/'substeps-64-iterations-96/job-0/spatial-trace.json');job=read(probe/'loaded-inputs.json')['inputs'][0]
            wrong=deepcopy(job);wrong['cells']=4
            with self.assertRaises(ValueError):trace_evidence(trace,wrong,64,96)
            wrong=deepcopy(job);wrong['dimensions_m']=[.03,.035,.04]
            with self.assertRaises(ValueError):trace_evidence(trace,wrong,64,96)

    def test_network_modulus_and_runtime_cannot_drift_from_frozen_profile(self):
        with tempfile.TemporaryDirectory()as name:
            root=Path(name);p,a,r,n,probe,f,read=self.fixture(root)
            n['spatial_instrument']['material']['young_pa']=60000.
            self.assertFalse(checks_pass(profile_checks(p,a,r,n,[],root,f,read,read)))
            n['spatial_instrument']['material']['young_pa']=50000.;r['qualified_numerical_profile']['runtime']['newton']='2.0'
            self.assertFalse(checks_pass(profile_checks(p,a,r,n,[],root,f,read,read)))


class NativeScientistV2RewardTests(unittest.TestCase):
    def fixture(self,folder,*,mode='valid'):
        events=valid_events()
        for i,e in enumerate(events):e['step']=i*8
        if mode=='invalid_mass':events[0]['mass_kg']=events[3]['mass_kg']=.003
        if mode=='poor_archive':events[-2]['support_force_N']=.06
        if mode=='unresolved':events=[event('episode_started'),event('stopped_unresolved')]
        count=1 if mode=='unresolved'else 6;dt=1/30;entries=[];actual_total=0.;sparse=[];online_events=[];latest=None
        for index in range(count):
            step=8*(index+1);terminal=index==count-1
            assessment=dict(reward_class=None,measurement_valid=None,archive_custody_qualified=None)
            if terminal:
                assessment=dict(reward_class='unresolved'if mode=='unresolved'else'valid'if mode=='valid'else'invalid',
                    measurement_valid=None if mode=='unresolved'else mode!='invalid_mass',
                    archive_custody_qualified=None if mode=='unresolved'else mode!='poor_archive')
            payout=0. if not terminal or mode=='unresolved'else 1. if mode=='valid'else -1.
            assay=-.01 if mode!='unresolved'and index==1 else 0.
            components=dict(total=payout+assay-.0001*dt,terminal=payout,assay_cost=assay,time_cost=-.0001*dt,duplicate=False)
            expected=components['total'];actual=float(np.float32(expected));actual_total+=actual
            row=dict(world=0,epoch=1,step=step,actual_returned_reward=actual,expected_reward=expected,components=components,dt_s=dt,terminal_assessment=assessment)
            entries.append(dict(step=step,step_before=step-8,compute_count_delta=1,active_before=[True],actual_rewards=[actual],rows=[row],integrity_errors=[]))
            latest=dict(world=0,epoch=1,step=step,components=deepcopy(components),terminal_assessment=deepcopy(assessment),dt_s=dt,expected_sdk_reward=expected,raw_rate=expected/dt)
            if payout or assay:
                sparse.append(dict(world=0,epoch=1,step=step,actual_returned_reward=actual,expected_reward=expected));online_events.append(deepcopy(latest))
        record=dict(actual_decimation=8,environment_dt_s=dt,body_readbacks=dict(before=dict(step=0),after=dict(step=count*8)),
            training_reward_compute_count=count,training_reward_weights=REWARD_WEIGHTS,training_reward_events=online_events,training_reward_last=[latest],
            training_reward_sdk_audit=dict(steps=count,all_actual_returns_match=True,world_totals=[actual_total],event_returns=sparse))
        self.save(folder,record,entries)
        return record,entries,events

    def save(self,folder,record,entries):
        raw=b''.join((json.dumps(row,separators=(',',':'))+'\n').encode()for row in entries)
        path=folder/'training-rewards.jsonl';path.write_bytes(raw)
        record['training_reward_sdk_audit']['step_returns_artifact']=dict(path=path.name,sha256=hashlib.sha256(raw).hexdigest(),rows=len(entries))

    def test_actual_sparse_returns_costs_and_scientific_custody_components_are_independent(self):
        for mode in ('valid','invalid_mass','poor_archive','unresolved'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory()as name:
                folder=Path(name);record,entries,events=self.fixture(folder,mode=mode)
                rows=reward_checks(record,events,REWARD_NETWORK,.008,folder,lambda p:p.read_bytes())
                self.assertTrue(checks_pass(rows),[x for x in rows if not x['passed']])
                if mode=='invalid_mass':
                    self.assertTrue(reward_assessment(events,REWARD_NETWORK,.008,1)['archive_custody_qualified'])
                if mode=='poor_archive':
                    self.assertTrue(reward_assessment(events,REWARD_NETWORK,.008,1)['measurement_valid'])

    def test_aggregate_pass_flag_cannot_hide_a_changed_actual_sdk_return(self):
        with tempfile.TemporaryDirectory()as name:
            folder=Path(name);record,entries,events=self.fixture(folder)
            entries[1]['rows'][0]['actual_returned_reward']+=.01;entries[1]['actual_rewards'][0]+=.01
            self.save(folder,record,entries)
            self.assertFalse(checks_pass(reward_checks(record,events,REWARD_NETWORK,.008,folder,lambda p:p.read_bytes())))

    def test_missing_reordered_or_duplicate_step_cannot_be_rehashed_as_a_complete_run(self):
        for mutation in ('missing','reorder','duplicate'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as name:
                folder=Path(name);record,entries,events=self.fixture(folder)
                if mutation=='missing':entries.pop(2)
                elif mutation=='reorder':entries[1],entries[2]=entries[2],entries[1]
                else:entries.insert(2,deepcopy(entries[1]))
                self.save(folder,record,entries)
                self.assertFalse(checks_pass(reward_checks(record,events,REWARD_NETWORK,.008,folder,lambda p:p.read_bytes())))

    def test_extra_terminal_payout_or_omitted_assay_credit_is_rejected(self):
        for mutation in ('assay','terminal'):
            with self.subTest(mutation=mutation),tempfile.TemporaryDirectory()as name:
                folder=Path(name);record,entries,events=self.fixture(folder)
                row=entries[1 if mutation=='assay'else 2]['rows'][0]
                if mutation=='assay':row['components']['assay_cost']=0.
                else:row['components']['terminal']=1.
                row['components']['total']=sum(row['components'][k]for k in ('terminal','assay_cost','time_cost'))
                row['expected_reward']=row['actual_returned_reward']=row['components']['total']
                self.save(folder,record,entries)
                self.assertFalse(checks_pass(reward_checks(record,events,REWARD_NETWORK,.008,folder,lambda p:p.read_bytes())))


class NativeScientistV2PrerequisiteTests(unittest.TestCase):
    def fixture(self):
        from tests.test_native_prerequisite_contract_v1 import PrerequisiteTests
        case=PrerequisiteTests();case.setUp();self.addCleanup(case.doCleanups)
        prior=json.loads((case.folder/'admission.json').read_text());execution=json.loads((case.folder/'execution.json').read_text())
        source='labenv/native_stop_contract_v1.py';case.write(case.root/source,b'stop_source\n');case.write(case.folder/'sources'/source,b'stop_source\n')
        prior['source_sha256'][source]=hashlib.sha256((case.root/source).read_bytes()).hexdigest()
        paths={
            'isaaclab_arena.environments.isaaclab_arena_manager_based_env':'vendor/IsaacLab-Arena/isaaclab_arena/environments/isaaclab_arena_manager_based_env.py',
            'isaaclab_arena.environments.arena_env_builder':'vendor/IsaacLab-Arena/isaaclab_arena/environments/arena_env_builder.py',
            'isaaclab_arena.evaluation.policy_runner':'vendor/IsaacLab-Arena/isaaclab_arena/evaluation/policy_runner.py',
            'isaaclab.envs.manager_based_rl_env':'vendor/IsaacLab-Arena/submodules/IsaacLab/source/isaaclab/isaaclab/envs/manager_based_rl_env.py'}
        sdk={}
        for module,path in paths.items():
            case.write(case.root/path,b'actual_sdk\n');case.write(case.folder/'sdk'/path,b'actual_sdk\n');sdk[path]=hashlib.sha256((case.root/path).read_bytes()).hexdigest()
        prior.update(sdk_sha256=sdk,num_envs=2,episodes_per_world=2)
        execution.update(num_envs=2,completed_episodes=[{}for _ in range(4)],metrics=dict(num_episodes=4),
            actual_sdk_sources={module:dict(path=path,sha256=sdk[path])for module,path in paths.items()})
        case.json('admission.json',prior);case.json('execution.json',execution)
        case.result['input_sha256'].update({name:hashlib.sha256((case.folder/name).read_bytes()).hexdigest()for name in ('admission.json','execution.json')})
        case.json('qualification.json',case.result);records=case.freeze()
        admission=dict(prerequisites=records,source_sha256=deepcopy(prior['source_sha256']),sdk_sha256=sdk,
            frozen_input_sha256=deepcopy(records[0]['frozen_copy_sha256']),external_input_sha256=deepcopy(records[0]['external_input_sha256']))
        def read(path,raw=False):return path.read_bytes()if raw else json.loads(path.read_text())
        return case,admission,read

    def test_exact_typed_interface_source_SDK_and_raw_evidence_prerequisite_binds(self):
        case,admission,read=self.fixture()
        rows=prerequisite_checks(admission,case.profile,case.root,case.out,read,read)
        self.assertTrue(checks_pass(rows),[x for x in rows if not x['passed']])
        admission['prerequisites'][0]['required_flag']='some_other_passed_check'
        self.assertFalse(checks_pass(prerequisite_checks(admission,case.profile,case.root,case.out,read,read)))

    def test_copied_receipt_substitution_or_omitted_raw_input_cannot_reuse_pass(self):
        case,admission,read=self.fixture();copied=case.out/'prerequisites/00/qualification.json'
        forged=json.loads(copied.read_text());forged['native_interactive_skills_qualified']=False;copied.write_text(json.dumps(forged))
        self.assertFalse(checks_pass(prerequisite_checks(admission,case.profile,case.root,case.out,read,read)))
        copied.write_bytes((case.folder/'qualification.json').read_bytes())
        key='reports/qualified/trajectories.json';admission['prerequisites'][0]['external_input_sha256'].pop(key);admission['external_input_sha256'].pop(key)
        self.assertFalse(checks_pass(prerequisite_checks(admission,case.profile,case.root,case.out,read,read)))


if __name__=='__main__':unittest.main()
