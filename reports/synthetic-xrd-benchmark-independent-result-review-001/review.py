"""Review retained arrays/scalars/ownership; no candidate imports or numerical replay."""
import hashlib, json, math, re
from datetime import datetime, timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
BASE=ROOT/'reports/synthetic-xrd-benchmark-validation-001'
CANDIDATE=ROOT/'reports/synthetic-xrd-benchmark-candidate-001'
pins,checks={},[]
def sha(path):
    path=Path(path); value=hashlib.sha256(path.read_bytes()).hexdigest()
    pins[str(path.relative_to(ROOT))]=value
    return value
def load(path):
    sha(path); return json.loads(Path(path).read_text())
def canonical_sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def check(name,value,**details):checks.append(dict(name=name,passed=bool(value),**details))
def instant(value):return datetime.fromisoformat(value)
def equal(a,b):return math.isclose(a,b,rel_tol=0,abs_tol=1e-13)

outcome=load(BASE/'outcome.json'); q=load(BASE/'validation/qualification.json')
copies=load(BASE/'source-and-input-copies.json');closure=load(BASE/'terminal-closure.json')
owner=load(BASE/'command/owner.json');live=load(BASE/'actual-preoperation-host.json')
invocation=load(BASE/'actual-invocation.json');approval=load(CANDIDATE/'root-validation-approval.json')
launch=load(CANDIDATE/'launch-plan.json');plan=load(CANDIDATE/'validation-plan.json')
cases=load(CANDIDATE/'cases-proposed-evaluator-only.json');host=load(OUT/'actual-host.json')
check('all36_terminal_artifact_digests_exact',len(outcome['artifact_sha256'])==36 and all(
    sha(BASE/name)==digest for name,digest in outcome['artifact_sha256'].items()))
check('all16_current_frozen_source_input_copies_exact',len(copies)==16 and copies==outcome['source_and_input_copies']
      and all(sha(ROOT/name)==sha(ROOT/row['copied_path'])==row['sha256'] for name,row in copies.items()))
check('all11_plan_sources_and_prerequisites_current',all(sha(ROOT/name)==digest for name,digest in plan['source_sha256'].items()))
review=load(ROOT/'reports/synthetic-xrd-benchmark-independent-source-review-001/review.json')
check('source_review_passed_and_five_scientific_sources_unchanged',review['status']=='passed_source_review' and all(
    sha(ROOT/name)==digest for name,digest in review['input_sha256'].items() if name.endswith('.py')))
runtime=load(ROOT/'reports/diffraction-forward-independent-review-001/review.json')
check('previous_runtime_and_forward_input_closure_still_exact',runtime['status']=='passed' and all(
    sha(ROOT/name)==digest for name,digest in runtime['input_sha256'].items()))
check('actual_root_approval_precedes_once_launch_and_binds_inputs',
      invocation['root_approval_sha256']==sha(CANDIDATE/'root-validation-approval.json')
      and instant(approval['utc'])<instant(invocation['started_utc'])<instant(owner['started_utc'])
      and approval['automatic_retries_allowed'] is False and all(
          sha(ROOT/name)==digest for name,digest in approval['input_sha256'].items()))
check('actual_command_cwd_environment_match_approved_plan',invocation['command']==launch['command']
      and invocation['cwd']==launch['cwd']==str(ROOT) and invocation['environment']==launch['environment']
      and invocation['cleared_environment']==launch['clear_inherited_environment']
      and invocation['no_automatic_retries'] is True)
check('clean_actual_terminal_owner_and19_closure_checks',owner==closure['owner']
      and owner['status']=='exited' and owner['returncode']==0 and owner['stopped'] is True
      and owner['termination_signal'] is None and not any(owner.get(k) for k in ('interruption_signal','forced_kill'))
      and len(closure['checks'])==19 and all(c['passed'] is True for c in closure['checks']))
valid=True
for pid,ticks,parent,command in [(3143818,24366232,3143755,invocation['command']),
                                (3143819,24366237,3143818,owner['command'])]:
    row=live['actual_host'][str(pid)]
    valid &= row['argv']==command and row['cwd']==str(ROOT) and row['ppid']==parent
    valid &= row['start_ticks']==ticks and row['exe_sha256']==sha(Path(command[0]))==plan['runtime_sha256']
    for key in ('raw_stat_before','raw_stat_after'):
        f=row[key].rsplit(')',1)[1].split()
        valid &= row[key].startswith(str(pid)+' (') and f[0] not in ('Z','X','x') and int(f[1])==parent and int(f[19])==ticks
check('both_genuine_live_raw_generation_parent_command_cwd_executable_bindings',valid)
ready=load(BASE/'validation/ready.json')
check('preoperation_ready_lifetime_bound_to_actual_child',sha(BASE/'validation/ready.json')==live['ready_sha256']
      and ready['pid']==owner['owned_pid'] and ready['start_ticks']==owner['owned_start_ticks']
      and instant(owner['started_utc'])<instant(live['observed_utc'])<instant(q['utc'])<instant(owner['finished_utc']))
check('fresh_genuine_host_both_original_generations_inactive',len(host['roles'])==2
      and all(row['original_generation_alive'] is False for row in host['roles'].values()))
log=(BASE/'validation/unittest.log').read_text();sha(BASE/'validation/unittest.log')
test_ids=re.findall(r'^(test_\S+) \(([^\n]+)\) \.\.\. ok$',log,re.M)
check('actual16_tests_unique_no_failures_or_errors',len(test_ids)==16 and len(set(test_ids))==16
      and 'Ran 16 tests' in log and log.rstrip().endswith('OK') and q['actual_tests']==16)
check('all_six_actual_numerical_validation_gates_pass',len(q['checks'])==6 and all(c['passed'] is True for c in q['checks'])
      and q['status']==outcome['status']=='passed_bounded_synthetic_acquisition_candidate')

rows=[];trace_ok=budgets_ok=inputs_ok=projections_ok=outcomes_ok=True
total_acquisitions=0;unique_draw_keys=set()
for index,case in enumerate(cases['cases']):
    pair=[]
    for policy in ('nominal','reference_and_reacquisition'):
        folder=BASE/'validation'/f'case-{index:03d}'
        trace=load(folder/(policy+'-public.json'))
        attempted=load(folder/(policy+'-attempts.json'))
        private=load(folder/(policy+'-evaluator-only.json'))
        cfg=private['private']['config']; truth=private['private']['truth']; score=private['score']
        inputs_ok &= truth==case['truth'] and private['private']['public_trace_sha256']==canonical_sha(trace)
        inputs_ok &= private['private']['evaluator_only'] is True and private['private']['never_agent_input'] is True
        trace_ok &= attempted['error'] is None and attempted['end_public_state']==trace[-1]['receipt']['public_state']
        trace_ok &= attempted['attempts']==[dict(command=r['command'],receipt=r['receipt']) for r in trace]
        scans=[];analyses=[];ticks=0
        for decision,entry in enumerate(trace,1):
            command=entry['command']; receipt=entry['receipt']; action=command['action']
            trace_ok &= receipt['accepted'] is True and receipt['decision_cost']==1 and receipt['new_independent_preparations']==0
            if action=='acquire':
                obs=receipt['observation']; setting=cfg['windows'][command['window']]
                scan_index=len(scans); unique_draw_keys.add((truth['seed'],scan_index));total_acquisitions+=1
                cost=cfg['cost']['mount_ticks']+int(setting['bins']*command['exposure']*cfg['cost']['dwell_ticks_per_bin_exposure'])
                trace_ok &= obs['id']==f'scan-{scan_index:03d}' and obs['specimen']==command['specimen']
                trace_ok &= obs['exposure']==command['exposure'] and len(obs['counts'])==setting['bins']
                trace_ok &= len(obs['edges_degree'])==len(obs['counts'])+1
                trace_ok &= all(type(v) is int and v>=0 for v in obs['counts'])
                trace_ok &= equal(obs['edges_degree'][0],setting['first_degree']) and equal(obs['edges_degree'][-1],setting['last_degree'])
                trace_ok &= all(a<b for a,b in zip(obs['edges_degree'],obs['edges_degree'][1:]))
                trace_ok &= receipt['new_observations']==1 and receipt['effect']=='new_acquisition'
                projections_ok &= set(obs)=={'id','specimen','window','exposure','edges_degree','counts','instrument_model','provenance'}
                scans.append(obs)
            elif action=='analyze':
                cost=cfg['cost']['analysis_ticks']; analysis=receipt['analysis']
                trace_ok &= receipt['effect']=='new_analysis' and receipt['new_observations']==0
                trace_ok &= analysis['id']==f'analysis-{len(analyses):03d}' and analysis['data_revision']==len(scans)
                selected={r['id']:r for r in scans}
                inputs_ok &= analysis['unknown_ids']==analysis['estimate']['input_observation_ids']==command['unknown_ids']
                inputs_ok &= analysis['estimate']['input_observation_sha256']=={k:canonical_sha(selected[k]) for k in command['unknown_ids']}
                if command['mode']=='reference_calibrated':
                    cal=analysis['calibration']
                    inputs_ok &= cal['input_observation_ids']==command['reference_ids']
                    inputs_ok &= cal['input_observation_sha256']=={k:canonical_sha(selected[k]) for k in command['reference_ids']}
                else:inputs_ok &= analysis['calibration'] is None
                analyses.append(analysis)
            else:
                cost=0
                trace_ok &= action=='report_fraction' and receipt['effect']=='final_report' and receipt['new_observations']==0
                trace_ok &= command['anatase_mass_fraction']==analyses[-1]['estimate']['anatase_mass_fraction']
            ticks+=cost;state=receipt['public_state']
            budgets_ok &= receipt['time_cost_ticks']==cost and state['time_spent_ticks']==ticks<=cfg['time_budget_ticks']
            budgets_ok &= state['acquisitions_used']==len(scans)<=cfg['acquisition_budget'] and state['decisions_used']==decision<=cfg['decision_budget']
            trace_ok &= state['observations']==scans and state['analyses']==analyses and state['data_revision']==len(scans) and state['config']==cfg
            projections_ok &= set(state['available_actions'])=={'acquire','analyze','report_fraction','abstain'} and state['private_evaluator_oracle_included'] is False
        final=trace[-1]['command'];estimate=final['anatase_mass_fraction'];error=abs(estimate-truth['anatase_mass_fraction'])
        accurate=error<=cfg['scoring']['fraction_absolute_tolerance']
        outcomes_ok &= score==q['outcomes'][index][policy] and score['reported'] is True
        outcomes_ok &= equal(error,score['actual_absolute_fraction_error']) and score['scientifically_correct_within_declared_synthetic_tolerance']==accurate
        outcomes_ok &= score['accepted_biased_fraction']==(not accurate) and score['acquisitions']==len(scans) and score['time_spent_ticks']==ticks
        outcomes_ok &= score['decisions']==len(trace) and score['analyses']==len(analyses) and score['reference_acquisitions']==sum(r['specimen']=='reference' for r in scans)
        pair.append((trace,dict(policy=policy,reported_fraction=estimate,absolute_error=error,accurate=accurate,
                               scans=len(scans),time_ticks=ticks,decisions=len(trace))))
    check(f'case{index}_initial_two_steps_are_exact_matched_evidence',pair[0][0][:2]==pair[1][0][:2])
    check(f'case{index}_joint_policy_uses_reference_and_new_broad_unknown',
          [r['command']['action'] for r in pair[1][0]]==['acquire','analyze','acquire','acquire','analyze','report_fraction']
          and pair[1][0][2]['command']['specimen']=='reference' and pair[1][0][2]['command']['window']=='broad'
          and pair[1][0][3]['command']['specimen']=='unknown' and pair[1][0][3]['command']['window']=='broad'
          and pair[1][0][4]['command']['unknown_ids']==['scan-000','scan-002'])
    rows.append(dict(case=index,true_anatase_fraction=case['truth']['anatase_mass_fraction'],
                     nominal=pair[0][1],joint_reference_and_reacquisition=pair[1][1]))
check('all_eight_retained_trajectories_attempts_arrays_and_state_transitions_consistent',trace_ok)
check('all_actual_costs_budgets_independently_reconstructed_without_candidate_execution',budgets_ok)
check('actual_analysis_arrays_hashes_and_private_case_seed_bindings_exact',inputs_ok)
check('public_states_arrays_have_no_private_truth_expected_means_projection',projections_ok)
check('all_reported_errors_accuracy_flags_and_case_summaries_match_actual_numbers',outcomes_ok)
check('actual_two_biased_nominal_reports_four_accurate_joint_reports',sum(not r['nominal']['accurate'] for r in rows)==2
      and all(r['joint_reference_and_reacquisition']['accurate'] for r in rows))
check('joint_intervention_and_nonempirical_nonLLM_scope_explicit',outcome['joint_intervention_not_component_ablation'] is True
      and all(outcome[k] is False for k in ('empirical_phase_truth','uncertainty_coverage_qualified','heldout_agent_generalization_qualified','promoted_into_application','GPU_used'))
      and outcome['actual_LLM_calls']==outcome['SDK_steps']==0)
check('all_review_inputs_unchanged_at_completion',all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in list(pins.items())))
result=dict(schema_version='synthetic-xrd-independent-result-review-1',status='passed' if all(c['passed'] for c in checks) else 'failed',
            utc=datetime.now(timezone.utc).isoformat(),checks=checks,input_sha256=pins,cases=rows,
            actual_tests=16,scripted_trajectories=8,actual_trajectory_acquisition_commands=total_acquisitions,
            unique_case_seed_and_scan_index_pairs=len(unique_draw_keys),
            blockers=[c['name'] for c in checks if not c['passed']],
            scope='Retained-data/source/runtime/actual-owner review. Independent scalar budget/error/array provenance checks; no forward evaluation, optimizer, scorer/episode/model or test rerun.',
            limitations=['Correction is from a JOINT reference scan plus broad unknown reacquisition; no calibration-only or acquisition-only ablation establishes separate benefits.',
                        'Case1 joint report is0.35169758360668324, not0.348302; absolute error0.0016975836066832617. Case3 joint report0.1992210209276849.',
                        'Matched policies intentionally reuse the same first seed/index draw. Sixteen acquisition commands span twelve distinct case-seed/index pairs; none are independent preparations.',
                        'Seeded-Poisson numerical reconstruction was executed by the held independent scorer inside the actual run. This reviewer checked retained count arrays, source path, identities, hashes and matched draws; did not regenerate means/counts or rerun fits.',
                        'Live proof attests actual generations/argv/parent/cwd/executable. Selected launcher environment/package bytes are separate evidence; no full historical loaded-library map attestation.',
                        'Four predeclared synthetic development cases and scripted policies; no LLM generalization, empirical phase truth, confidence coverage, PG/AIF truth, discovery or application promotion.'],
            review_forward_calls=0,review_fit_calls=0,review_episode_calls=0,review_model_calls=0,review_SDK_steps=0)
target=OUT/'review.json'
if target.exists():raise FileExistsError(target)
target.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(dict(status=result['status'],checks=len(checks),inputs=len(pins),blockers=result['blockers'])))
