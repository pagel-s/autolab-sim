"""Adversarial postterminal V4 contracts; no SDK, physical replay or service."""
import copy
import errno
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from labenv import contact_short_cycle_audit_v4 as v4

ROOT=Path('/fixture')
START='2026-10-24T12:00:00+00:00'
END='2026-10-24T12:01:00+00:00'


def formal_fixture():
    cases={}
    for (s,i),steps,records in zip(v4.PROFILES,(360,360,720,720),(440,450,800,810)):
        cases[f'substeps-{s}-iterations-{i}']=dict(metrics=dict(accepted=True,actual_steps=steps,
            actual_original_iterations=steps*i,work_energy_ratio=1.04),
            iteration_evidence=dict(retained_iteration_records=records))
    value=dict(schema_version='native-contact-short-cycle-independent-audit-3',status='not_qualified',
        error="FileNotFoundError(2, 'No such file or directory')",ownership={},
        bounded_cpu_short_cycle_numerical_qualified=False,force_acquisition_qualified=False,
        sdk_steps_performed_by_assessor=0,model_calls=False,process_signals_sent=False,
        checks=[dict(name=n,passed=True) for n in v4.EXPECTED_CHECKS],check_count=len(v4.EXPECTED_CHECKS),
        cases=cases,refinement=dict(passed=True),input_sha256={'exact-raw':'a'*64},
        assessed_utc=END,review_source_sha256=dict(v4.IMMUTABLE_SOURCES))
    replay={k:copy.deepcopy(v) for k,v in value.items() if k not in ('assessed_utc','review_source_sha256')}
    return value,replay


def ownership_fixture():
    interpreter=str(ROOT/'.cache/python-stability-001/install/bin/python3.12')
    producer=str(ROOT/'scripts/probe_native_contact_short_cycle_cpu_v3.py')
    command=[interpreter,'-X','faulthandler','-u',producer,'--output',str(ROOT/v4.CAMPAIGN)]
    outer=[interpreter,'-X','faulthandler','-u',str(ROOT/'scripts/run_owned_command.py'),
        '--output',str(ROOT/v4.OWNER/'command'),'--cwd',str(ROOT),'--',*command]
    launch=dict(jobs=[dict(pid=101,start_ticks=1001,command=outer)],created_utc=START,observer_pid=100)
    life=dict(status='exited',returncode=0,stopped=True,coordinator_pid=101,owned_pid=102,
        owned_start_ticks=1002,command=command,started_utc=START,finished_utc=END)
    workers={}
    for j,(s,i) in enumerate(v4.PROFILES):
        label=f'substeps-{s}-iterations-{i}'
        workers[label]=dict(life,coordinator_pid=102,owned_pid=103+j,owned_start_ticks=1003+j,
            command=[interpreter,'-X','faulthandler','-u',producer,'--output',str(ROOT/v4.CAMPAIGN/label),
                '--substeps',str(s),'--iterations',str(i),'--captured-input',str(ROOT/v4.CAMPAIGN)])
    return launch,life,workers


def launch_fixture():
    launch,life,workers=ownership_fixture()
    launch.update(schema_version='native-contact-v3-owned-launch-1',output=str(ROOT/v4.CAMPAIGN),
        environment=v4.expected_environment(ROOT),observer_start_ticks=1000,
        observer_source_sha256=v4.LAUNCHER_SHA256,root_approval_path=v4.APPROVAL,
        root_approval_sha256=v4.APPROVAL_SHA256,software_gate_sha256=v4.OLD_SOFTWARE_SHA256)
    prelaunch=copy.deepcopy(dict(launch,jobs=[]))
    approval=dict(status='authorized_matrix_once_after_actual172_and_independent144',owner=v4.OWNER,
        output=v4.CAMPAIGN,max_SDK_calls=2160,predeclared_profiles=[list(p) for p in v4.PROFILES],
        no_automatic_retries=True,no_GPU_or_queue_intervention=True,utc=START,
        source_sha256={v4.LAUNCHER:v4.LAUNCHER_SHA256},input_sha256={v4.OLD_SOFTWARE:v4.OLD_SOFTWARE_SHA256})
    gate=dict(status='passed',qualification_mode='fresh_process_per_test_module_v1',production_scope=True,
        production_full_suite_qualified=True,sources_unchanged_during_run=True,failures=0,errors=0,skipped=0,
        supervision=dict(life,finished_utc=START))
    metadata=dict(status='passed_actual_admission_metadata_only',software_gate=v4.OLD_SOFTWARE,
        software_gate_sha256=v4.OLD_SOFTWARE_SHA256,SDK_calls=0,worker_processes_started=0)
    return prelaunch,launch,approval,gate,metadata


def source_gate_fixture():
    sources=dict(v4.IMMUTABLE_SOURCES)
    sources.update({name:'c'*64 for name in v4.NEW_SOURCES})
    modules=['tests/test_contact_short_cycle_audit_v4.py']
    ids=[f'test_contact_short_cycle_audit_v4.Tests.test_{i:04d}' for i in range(1324)]
    gate=dict(status='passed',qualification_mode='fresh_process_per_test_module_v1',production_scope=True,
        production_full_suite_qualified=True,sources_unchanged_during_run=True,final_source_bytes_match=True,
        failures=0,errors=0,skipped=0,unittest_errors=0,infrastructure_errors=0,
        supervision=dict(status='exited',returncode=0,stopped=True,started_utc=END,
            finished_utc='2026-10-24T12:02:00+00:00'),source_sha256=copy.deepcopy(sources),
        test_count=1324,completed_test_count=1324,observed_test_starts=1324,observed_test_finishes=1324,
        test_ids=ids,finished_test_ids=list(ids),verified_complete_module_test_ids=list(ids),
        test_id_coverage=dict(baseline_test_count=1311,baseline_missing_test_ids=[]),
        expected_module_workers=1,module_invocations_issued=1,actual_module_workers_started=1,
        completed_module_workers=1,module_inventory=modules)
    return gate,sources


def frame_fixture(role):
    fields=['R',str(role['parent'])]+['0']*17+[str(role['ticks'])]
    raw=f"{role['pid']} (python3.12) "+' '.join(fields)
    return dict(role=role['role'],pid=role['pid'],start_ticks=role['ticks'],stat_before=raw,stat_after=raw,
        argv=list(role['command']),cwd=str(ROOT),environment=v4.expected_environment(ROOT),
        executable=role['command'][0],executable_sha256='87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82',
        observed_utc_start=START,observed_utc_end=END)


class PostterminalAuditV4Tests(unittest.TestCase):
    def test_real172_module_inventory_uses_exact_canonical_source_paths(self):
        root=Path(__file__).resolve().parents[1]
        gate=json.loads((root/v4.OLD_SOFTWARE).read_text())
        paths=sorted(name for name in gate['source_sha256'] if Path(name).parent==Path('tests')
            and Path(name).name.startswith('test_') and Path(name).suffix=='.py')
        self.assertEqual(len(paths),236)
        self.assertEqual(gate['module_inventory'],paths)
        self.assertTrue(all(p.startswith('tests/test_') and p.endswith('.py') for p in paths))

    def test_immutable_helpers_and_original_receipt_hashes_remain_exact(self):
        root=Path(__file__).resolve().parents[1]
        for name,digest in dict(v4.IMMUTABLE_SOURCES,**v4.RETAINED,
            **{v4.ORIGINAL:v4.ORIGINAL_SHA256,v4.SUPPLEMENTAL:v4.SUPPLEMENTAL_SHA256}).items():
            self.assertEqual(hashlib.sha256((root/name).read_bytes()).hexdigest(),digest)
        self.assertIs(v4.v3.assess_campaign.__globals__['analyze_steps'],v4.v3.analyze_steps)

    def test_exact_complete_refusal_is_distinct_from_physical_or_partial_failure(self):
        original,replay=formal_fixture()
        self.assertTrue(v4.validate_v3_refusal(original,replay,missing_exists=False))
        for field,value in (('error',"ValueError('bad physics')"),('ownership',{'partial':True}),('check_count',0)):
            bad=copy.deepcopy(original);bad[field]=value
            with self.assertRaises(ValueError):v4.validate_v3_refusal(bad,replay,missing_exists=False)
        bad=copy.deepcopy(original);next(iter(bad['cases'].values()))['metrics']['accepted']=False
        with self.assertRaisesRegex(ValueError,'case and paired'):v4.validate_v3_refusal(bad,replay,missing_exists=False)

    def test_recomputed_ledger_refinement_inputs_and_sources_cannot_be_substituted(self):
        original,replay=formal_fixture()
        for key,value in (('refinement',{'passed':False}),('input_sha256',{'changed':'b'*64}),('cases',{})):
            bad=copy.deepcopy(replay);bad[key]=value
            with self.assertRaisesRegex(ValueError,'replay differs'):v4.validate_v3_refusal(original,bad,missing_exists=False)
        original['review_source_sha256']['labenv/contact_short_cycle_audit_v3.py']='f'*64
        with self.assertRaisesRegex(ValueError,'source binding'):v4.validate_v3_refusal(original,replay,missing_exists=False)

    def test_backfilled_outer_admission_is_explicitly_refused(self):
        original,replay=formal_fixture()
        with self.assertRaisesRegex(ValueError,'remain absent'):v4.validate_v3_refusal(original,replay,missing_exists=True)

    def test_direct_immutable_ownership_missing_filename_must_be_exact(self):
        launch,life,_=ownership_fixture()
        class Records:
            root=ROOT
            missing=v4.MISSING
            def json(self,path):
                if str(path).endswith('/launch.json'):return launch
                if str(path).endswith('/command/owner.json'):return life
                raise FileNotFoundError(errno.ENOENT,'No such file or directory',str(self.root/self.missing))
        records=Records()
        args=(ROOT/v4.CAMPAIGN,ROOT/v4.OWNER/'launch.json',ROOT/v4.OWNER/'host-observations.json')
        self.assertTrue(v4.verify_exact_old_ownership_refusal(records,*args)['immutable_old_ownership_callsite_verified'])
        records.missing='reports/another-missing.json'
        with self.assertRaisesRegex(ValueError,'sole known missing'):v4.verify_exact_old_ownership_refusal(records,*args)

    def test_prior_prelaunch_is_exact_jobs_transition_and_cannot_be_rehashed_swap(self):
        args=list(launch_fixture());self.assertTrue(v4.validate_prelaunch_records(ROOT,*args))
        args[0]['environment']['OMP_NUM_THREADS']='8'
        with self.assertRaisesRegex(ValueError,'prelaunch'):v4.validate_prelaunch_records(ROOT,*args)
        args=list(launch_fixture());args[1]['root_approval_sha256']='a'*64
        args[0]=dict(args[1],jobs=[])
        with self.assertRaisesRegex(ValueError,'root approval'):v4.validate_prelaunch_records(ROOT,*args)

    def test_late_approval_or_original_gate_and_different_profile_are_refused(self):
        for index,key,value in ((2,'utc',END),(2,'max_SDK_calls',2161)):
            args=list(launch_fixture());args[index][key]=value
            with self.assertRaises(ValueError):v4.validate_prelaunch_records(ROOT,*args)
        args=list(launch_fixture());args[3]['supervision']['finished_utc']=END
        with self.assertRaisesRegex(ValueError,'precede'):v4.validate_prelaunch_records(ROOT,*args)
        args=list(launch_fixture());args[3]['qualification_mode']='long_lived'
        with self.assertRaisesRegex(ValueError,'original producer'):v4.validate_prelaunch_records(ROOT,*args)

    def test_fresh173_cannot_relabel_old_gate_or_omit_changed_source_or_test(self):
        gate,sources=source_gate_fixture()
        kwargs=dict(prior_test_ids=gate['test_ids'],original_assessed_utc=START)
        self.assertTrue(v4.validate_assessor_gate(gate,sources,'2026-10-24T12:03:00+00:00',**kwargs))
        for mutate in ('changedsource','oldmode','skip','missingid','late','omittedmodule'):
            bad=copy.deepcopy(gate)
            if mutate=='changedsource':bad['source_sha256']['labenv/contact_short_cycle_audit_v4.py']='d'*64
            elif mutate=='oldmode':bad['qualification_mode']='old'
            elif mutate=='skip':bad['skipped']=1
            elif mutate=='missingid':bad['test_ids']=bad['test_ids'][:-1]
            elif mutate=='late':bad['supervision']['finished_utc']='2026-10-24T12:04:00+00:00'
            else:bad['module_inventory']=[]
            with self.assertRaises(ValueError):v4.validate_assessor_gate(bad,sources,'2026-10-24T12:03:00+00:00',**kwargs)

    def test_owned_generation_command_interrupt_and_parent_are_strict(self):
        launch,life,workers=ownership_fixture()
        self.assertEqual(len(v4.owned_roles(ROOT,launch,life,workers)),6)
        for mutate in ('parent','signal','command','generation'):
            bad=copy.deepcopy(workers);row=next(iter(bad.values()))
            if mutate=='parent':row['coordinator_pid']=999
            elif mutate=='signal':row['forced_kill']=True
            elif mutate=='command':row['command'][-1]='/another-campaign'
            else:row['owned_pid']=life['owned_pid']
            with self.assertRaises(ValueError):v4.owned_roles(ROOT,launch,life,bad)

    def test_live_frame_requires_actual_parent_environment_bytes_and_lifetime(self):
        launch,life,workers=ownership_fixture();role=v4.owned_roles(ROOT,launch,life,workers)[0]
        frame=frame_fixture(role);self.assertTrue(v4.validate_live_frame(frame,role,ROOT,START))
        for key,value in (('environment',{}),('executable_sha256','b'*64),('observed_utc_end','2026-10-24T12:02:00+00:00'),('argv',[])):
            bad=copy.deepcopy(frame);bad[key]=value
            with self.assertRaises(ValueError):v4.validate_live_frame(bad,role,ROOT,START)
        bad=copy.deepcopy(frame);bad['stat_before']=bad['stat_before'].replace(' R 100 ',' R 999 ')
        with self.assertRaises(ValueError):v4.validate_live_frame(bad,role,ROOT,START)

    def test_terminal_absence_never_replaces_live_proof_or_foreign_generation(self):
        launch,life,workers=ownership_fixture();roles=v4.owned_roles(ROOT,launch,life,workers)
        terminal=dict(reviewer_host_pid=100,observed_utc=END,processes=[dict(pid=r['pid'],
            recorded_start_ticks=r['ticks'],proc_exists=False,same_generation_running=False) for r in roles])
        self.assertTrue(v4.validate_terminal(terminal,roles,100))
        for mutate in ('missing','running','foreign','early'):
            bad=copy.deepcopy(terminal)
            if mutate=='missing':bad['processes'].pop()
            elif mutate=='running':bad['processes'][0]['same_generation_running']=True
            elif mutate=='foreign':bad['processes'][0]['recorded_start_ticks']+=1
            else:bad['observed_utc']='2026-10-24T11:59:59+00:00'
            with self.assertRaises(ValueError):v4.validate_terminal(bad,roles,100)

    def test_missing_or_coordinated_foreign_live_role_cannot_inherit_terminal_absence(self):
        launch,life,workers=ownership_fixture();roles=v4.owned_roles(ROOT,launch,life,workers)
        frames=[(frame_fixture(r),START) for r in roles]
        self.assertTrue(v4.verify_live_roles(frames,roles,ROOT))
        with self.assertRaisesRegex(ValueError,'No exact genuine'):v4.verify_live_roles(frames[:-1],roles,ROOT)
        bad=copy.deepcopy(frames);bad[-1][0]['start_ticks']+=1
        with self.assertRaisesRegex(ValueError,'No exact genuine'):v4.verify_live_roles(bad,roles,ROOT)

    def test_forged_original_and_changed_unpinned_supplemental_inputs_fail_closed(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);path=root/v4.ORIGINAL;path.parent.mkdir(parents=True)
            path.write_text('{"status":"not_qualified","rewritten":true}')
            with self.assertRaisesRegex(ValueError,'bound digest'):
                v4.Archive(root).json(v4.ORIGINAL,v4.ORIGINAL_SHA256)
            # The supplemental anchor is also an exact prior receipt, never a
            # fresh semantic-only acquisition of worker/frame hashes.
            path=root/v4.SUPPLEMENTAL;path.parent.mkdir(parents=True);path.write_text('{}')
            with self.assertRaisesRegex(ValueError,'bound digest'):
                v4.verify_supplemental_anchor(v4.Archive(root))

    def test_any_initial_source_binding_failure_masks_all_qualification_flags(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            result=v4.assess_campaign(root/v4.CAMPAIGN,root/v4.OWNER/'launch.json',
                root/v4.OWNER/'host-observations.json',root=root)
            self.assertEqual(result['status'],'not_qualified')
            for key in ('bounded_cpu_short_cycle_numerical_qualified','force_acquisition_qualified',
                'numerical_method_and_limits_unchanged','full_native_lab_qualified','GPU_qualification',
                'empirical_material_qualified','original107_protocol_qualified',
                'causal_whole_protocol_improvement_qualified','closed_energy_law_qualified'):
                self.assertIs(result[key],False,key)


if __name__=='__main__':unittest.main()
