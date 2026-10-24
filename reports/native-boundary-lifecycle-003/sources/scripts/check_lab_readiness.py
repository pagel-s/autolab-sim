"""Evidence-based readiness audit; failures and unavailable integrations stay open."""
import argparse,json,hashlib,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.room_procedure_evidence import observer_assessment_bound
from labenv.room_instrument_assessment import assessment_bound as instrument_assessment_bound
from labenv.biology_matched_assessment import assessment_bound as biology_matched_bound
from labenv.scientific_program_assessment import author_bound as program_author_bound,transfer_bound as program_transfer_bound,scientifically_valid_transfer
p=argparse.ArgumentParser()
p.add_argument('--output',type=Path,default=ROOT/'reports/lab-readiness.json')
p.add_argument('--stretch-audit',default='reports/stretch-closure-006/qualification.json',help='Explicit bounded stretch audit artifact, relative to repository root')
p.add_argument('--native-run',default='reports/native-labs-operator-377890044d0f',help='Explicit native complete-lab run, relative to repository root')
p.add_argument('--native-campaign',default='reports/native-rehearsal-005',help='Explicit native model-revision campaign, relative to repository root')
p.add_argument('--native-agent-session',default='native-session-local-agents-002',help='Explicit local-model episode session directory name under reports')
p.add_argument('--native-materials-campaign',default='native-materials-campaign-002',help='Explicit native adaptive qualification; interrupted attempt 001 is preserved')
p.add_argument('--native-room-run',default='native-room-development-004',help='Explicit furnished-room physical qualification; failed earlier attempts stay preserved')
p.add_argument('--spatial-room-run',default='native-room-spatial-detailed-001',help='Explicit complete furnished-room spatial instrument qualification; fixtures cannot close this gate')
p.add_argument('--room-plan-campaign',default='native-room-plan-campaign-001',help='Explicit local-model furnished-room campaign; execution integrity and useful rehearsal are separate gates')
p.add_argument('--room-episode-run',default='native-room-episodes-001',help='Explicit multi-epoch heterogeneous furnished-room qualification')
p.add_argument('--room-agent-run',default='native-room-model-episodes-001',help='Explicit independent local-model furnished-room episodes')
p.add_argument('--room-tool-campaign',default='native-room-plan-campaign-tools-002',help='Explicit tool-authored full-room rehearsal and transfer campaign')
p.add_argument('--room-arena-run',default='native-room-arena-runner-003',help='Explicit upstream Arena external furnished-room runner qualification')
p.add_argument('--workspace-probe',default='room-decision-workspace-008',help='Explicit local-model public-interface probe; not a physical success gate')
p.add_argument('--workspace-audit',default='room-decision-workspace-audit-010',help='Independent audit of the declared interface probe')
p.add_argument('--room-observer-check',default='native-room-observer-check-025',help='Explicit frozen-room observer correspondence assessment')
p.add_argument('--articulation-observer-check',default='native-room-observer-check-026',help='Explicit recorded-articulation correspondence assessment')
p.add_argument('--decision-observer-check',default='native-room-model-observer-check-007',help='Explicit model-decision observer correspondence assessment')
p.add_argument('--live-room-check',default='native-room-live-check-015',help='Explicit point-in-time live-room observation assessment')
p.add_argument('--instrument-observer-check',default='native-room-instrument-observer-check-004',help='Explicit recorded native material/actuator/camera correspondence assessment; separate from a live-owner check')
p.add_argument('--strict',action='store_true')
p.add_argument('--local',action='store_true',help='Exclude explicitly deferred second-machine reproduction from the exit-status gate')
a=p.parse_args()
checks=[]
def artifact(name,path,predicate,scope):
 file=ROOT/path
 if not file.exists():checks.append(dict(name=name,status='pending',artifact=path,scope=scope));return
 try:
  data=json.loads(file.read_text());passed=predicate(data)
  checks.append(dict(name=name,status='passed' if passed else 'running' if data.get('status') in ('running','waiting','loading') else 'not_passed',artifact=path,artifact_status=data.get('status'),scope=scope))
 except Exception as exc:checks.append(dict(name=name,status='invalid_artifact',artifact=path,error=repr(exc),scope=scope))
artifact('full_cell_engineering_recovery','reports/runs/reference-cell-support-002/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['scientifically_valid'],'Scripted full physical workflow, contact diagnosis, intervention, fresh mass and source ranking')
artifact('conditional_scientific_program_authorship','reports/scientific-program-author-review-005/audit.json',
 lambda d:program_author_bound(ROOT,ROOT/'reports/scientific-program-author-review-005',d),
 'Actual offline CPU FP32 model authored a bounded public-observation graph. Exact prompts/replies, reserved cases and unchanged program are reconstructed; compilation is not physical or scientific success.')
artifact('native_conditional_program_execution','reports/native-room-model-program-001/execution/program-audit.json',
 lambda d:program_transfer_bound(ROOT,ROOT/'reports/native-room-model-program-001',d),
 'Unchanged actual-model graph in four furnished native laboratories, own-world sensor branches, actual contact custody, loaded 3D instrument jobs, explicit aborts and independent scoring. Scientific success is separate.')
artifact('native_conditional_program_scientific_validity','reports/native-room-model-program-001/execution/program-audit.json',
 lambda d:scientifically_valid_transfer(ROOT,ROOT/'reports/native-room-model-program-001',d),
 'All four frozen cases must complete with independently valid conclusions. Even a pass would not establish comparative rehearsal benefit, robust autonomy or empirical material fidelity.')
def biology_sampling_bound(d):
 folder=ROOT/'reports/biology-repeat-validation-001'
 if d.get('status')!='sampling_verified_empirically_unqualified' or d.get('numerical_verification_passed')is not True or d.get('empirical_validation_passed')is not False:return False
 if not d.get('checks') or not all(c.get('passed')is True for c in d['checks']) or not d.get('input_sha256'):return False
 for name,sha in d['input_sha256'].items():
  path=(folder/name).resolve()
  if not path.is_relative_to(folder) or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:return False
 for name,sha in d.get('audit_sources_sha256',{}).items():
  if hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/'independent-auditor'/name).read_bytes()).hexdigest()!=sha:return False
 study=json.loads((folder/'study.json').read_text())
 for name,sha in study['source_sha256'].items():
  current=ROOT/('scripts' if name in ('characterize_biology_repeats.py','recorded_biology.py','recorded_biology_controls.py') else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/name).read_bytes()).hexdigest()!=sha:return False
 return set(d.get('audit_sources_sha256',{}))=={'biology_repeat_audit.py','biology_repeat_validation.py'}
artifact('biology_endpoint_sampling_verification','reports/biology-repeat-validation-001/qualification.json',biology_sampling_bound,
 '4096 actual source-conditioned simulated preparations; analytic mean/variance/shared-batch covariance, raw-reading identity and stable rereads. Conditional numerical verification only. One matched comparison recipe and missing controls do not validate biological fidelity or the earlier AB-domain provider.')
artifact('biology_matched_source_and_optical_ancestry','reports/biology-matched-auditor-mutations-002/qualification.json',
 lambda d:biology_matched_bound(ROOT,ROOT/'reports/biology-matched-auditor-mutations-002',d),
 '12288 conditional simulated preparations across three lysates, exact 16-field recipe/control matching, original five optical readouts, shared-acquisition clusters and independent mutation rejection. Source/sampling characterization only; no new physical workflow or empirical predictive qualification.')
artifact('biology_endpoint_empirical_prediction','reports/biology-matched-auditor-mutations-002/baseline-audit.json',
 lambda d:d.get('empirical_generalization_qualified')is True,
 'The nominal 95% conditional intervals covered 7/52 raw matched recipe groups and 10/44 control-normalized candidates. These correlated source panels do not establish empirical generalization; the existing surrogate remains unvalidated.')
def materials_uncertainty_bound(d):
 folder=ROOT/'reports/materials-uncertainty-001';review=ROOT/'reports/materials-uncertainty-review-001'
 if (d.get('status')!='source_assessment_verified' or d.get('execution_integrity_passed')is not True
     or d.get('study')!='reports/materials-uncertainty-001' or d.get('error')is not None
     or len(d.get('checks',[]))!=13 or not all(c.get('passed')is True for c in d['checks'])
     or d.get('adaptive_coverage_qualified')is not False or d.get('physical_validation')is not False
     or d.get('empirical_new_material_validation')is not False or not d.get('input_sha256')):return False
 if d.get('audit_source_sha256')!=hashlib.sha256((ROOT/'labenv/materials_uncertainty_audit.py').read_bytes()).hexdigest():return False
 for name,sha in d['input_sha256'].items():
  path=(folder/name).resolve()
  if not path.is_relative_to(folder)or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:return False
 for name,sha in d.get('review_source_sha256',{}).items():
  if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((review/Path(name).name).read_bytes()).hexdigest()!=sha:return False
 study=json.loads((folder/'study.json').read_text())
 for name,sha in study['source_sha256'].items():
  if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:return False
 return set(d.get('review_source_sha256',{}))=={'scripts/audit_materials_uncertainty.py','labenv/materials_uncertainty_audit.py'}
artifact('materials_uncertainty_source_assessment','reports/materials-uncertainty-review-001/qualification.json',materials_uncertainty_bound,
 'Frozen campaign-2 residual scaling and campaign-3 assessment, forty disjoint twelve-candidate panels per source, 2/4/6 observed scores. Exact table ancestry, independent GP/quantile/interval reconstruction and separate coverage outcomes; no adaptive or physical qualification.')
artifact('materials_predictive_uncertainty','reports/materials-uncertainty-review-001/qualification.json',
 lambda d:materials_uncertainty_bound(d)and d.get('random_panel_nominal_coverage_met')is True and d.get('adaptive_coverage_qualified')is True,
 'The nominal 90% residual intervals covered 38/40, 39/40 and 35/40 held-out-for-fit queries; median interval widths were approximately 233, 95 and 8.36 times observed scores. Random-panel coverage and useful adaptive uncertainty remain unqualified; the profile is not enabled for agent decisions.')
def biology_optical_jobs_bound(d):
 folder=ROOT/'reports/biology-optical-jobs-001'
 if (d.get('status')!='passed'or d.get('physical_device_jobs_qualified')is not True
     or d.get('empirical_biology_qualified')is not False or d.get('autonomous_decisions_qualified')is not False
     or d.get('error')is not None or len(d.get('checks',[]))!=10 or not all(c.get('passed')is True for c in d['checks'])
     or d.get('audit_source_sha256')!=hashlib.sha256((ROOT/'labenv/biology_optical_audit.py').read_bytes()).hexdigest()
     or not d.get('input_sha256')):return False
 for name,sha in d['input_sha256'].items():
  path=(folder/name).resolve()
  if not path.is_relative_to(folder)or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:return False
 run=json.loads((folder/'run.json').read_text())
 for name,sha in {**run['source_sha256'],**run['input_sha256']}.items():
  path=(ROOT/name).resolve()
  if not path.is_relative_to(ROOT)or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:return False
 owner=json.loads((ROOT/'reports/development-owned-qualification-033/command/owner.json').read_text())
 return (owner.get('status')=='exited'and owner.get('returncode')==0 and owner.get('stopped')is True
         and owner.get('owned_pid')==run['coordinator_pid']and str(folder)in owner['command']
         and str(ROOT/'scripts/qualify_biology_optical_jobs.py')in owner['command'])
artifact('biology_physical_optical_device_jobs','reports/biology-optical-jobs-001/qualification.json',biology_optical_jobs_bound,
 'One physically transported prepared plate, driven incubation/reader drawers, two reader jobs while continuously loaded, cached completed-result reads and exact original technical-scan ancestry. Reference controller; no new reactions, kinetics, empirical predictive qualification or autonomous repeat choice.')
def workspace_probe_bound(d):
 folder=ROOT/'reports'/a.workspace_audit
 if d.get('status')!='passed' or d.get('physical_recovery_qualified')is not False or d.get('scientific_success_qualified')is not False or not d.get('checks') or not all(c.get('passed')is True for c in d['checks']):return False
 if hashlib.sha256((ROOT/'scripts/audit_room_decision_workspace.py').read_bytes()).hexdigest()!=d.get('audit_source_sha256') or hashlib.sha256((folder/'audit_room_decision_workspace.py').read_bytes()).hexdigest()!=d.get('audit_source_sha256'):return False
 if not d.get('input_sha256') or not d.get('audit_sources_sha256'):return False
 if 'reports/'+a.workspace_probe+'/probe.json'not in d['input_sha256']:return False
 for name,sha in d['input_sha256'].items():
  path=(ROOT/name).resolve()
  if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:return False
 for name,sha in d['audit_sources_sha256'].items():
  if hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/name).read_bytes()).hexdigest()!=sha:return False
 probe=json.loads((ROOT/'reports'/a.workspace_probe/'probe.json').read_text())
 for name,sha in probe['source_sha256'].items():
  current=ROOT/('scripts' if name in ('probe_room_decision_workspace.py','serve_local_quantized_agent.py','run_native_session_agents.py') else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 return True
artifact('public_workspace_real_model_inference','reports/'+a.workspace_audit+'/qualification.json',workspace_probe_bound,
 'Actual cached 14B authors or revises a draft and selects actions on six fixed public records, with exact wire/context/source audit. Initial authorship includes a model rehearsal choice; revision uses audited frozen physical records and no extra rehearsal credit. Developmental interface evidence; no new physical rollout, scientific success or comparative benefit.')
artifact('full_cell_real_llm_success','reports/runs/full-cell-qwen14b-validity-20261020-v1-clear-a-direct/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['scientifically_valid'],'Real LLM, fixed robot, physical mass and published-data ranking; one authored clear case')
artifact('frozen_non_thinking_comparison','reports/expansion/qwen14b-validity-20261020-v1/status.json',lambda d:d['status'] in ('completed','completed_with_failures') and len(d['comparisons'])==12,'Experiment executed, irrespective of whether rehearsal improves performance')
artifact('mobile_reference_route_and_transfer','reports/mobile-manipulation-019/qualification.json',lambda d:d['status']=='passed' and d['pickup_transfer']['destination_error_m']<.01,'Origin reset, wheel-driven navigation, docking and contact grasp/deposit in one world')
artifact('mobile_llm_integrated_run','reports/runs/full-cell-mobile-agent-001/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['operational_success'],'LLM-selected route and transfer commands in the actual mobile world')
artifact('arena_independent_worlds','reports/arena-scientific-isolation-001/qualification.json',lambda d:d['status']=='passed' and len(d.get('isolation_checks',[]))==2,'Independent physical interventions, freshness, partial reset and scientific termination across 16 worlds')
for modality in ('instrument','vision'):
 artifact('cosmos_full_cell_'+modality,'reports/runs/full-cell-cosmos-'+modality+'-001/results.json',lambda d:d['status']=='completed' and len(d['episodes'][0]['calls'])>0,'Native model actually operates full lab; scientific score must be reported separately')
artifact('parallel_arms','reports/parallel-arms-16/qualification.json',lambda d:d['status']=='passed','16 independent joint trajectories; does not qualify sample manipulation or whole-lab rehearsal')
artifact('elastic_numerical_verification','reports/elastic-process/qualification.json',lambda d:d['status']=='passed','Analytic and mesh-convergence verification; no nonlinear or experimental validation')
artifact('whole_robot_rehearsal','reports/planning/full-robot-rehearsal-001/planning-evaluation.json',lambda d:d['status']=='completed' and d.get('full_robot_rollouts',0)>0 and all(t['returncode']==0 for t in d['trials']),'Agent-selected full physical workflow rollouts in independent worlds; sequential, not parallel whole laboratories')
artifact('whole_robot_rehearsal_final_execution','reports/runs/full-cell-whole-robot-rehearsal-001/results.json',lambda d:d['status']=='completed' and len(d['episodes'][0]['calls'])>0,'Separate full-lab execution consumes only public rehearsal evidence; scientific outcome is not assumed successful')
artifact('mobile_scientific_handoff','reports/mobile-scientific-reference-001/qualification.json',lambda d:d['status']=='passed' and d['scientific_process']['scientifically_valid'],'Mobile delivery, contact weighing and an event-level elastic assay in the same physical scene; no reset/teleport handoff')
artifact('numerical_process_device_coupling','reports/runs/full-cell-elastic-reference-002/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['scientifically_valid'] and len(d.get('process_events',[]))==2,'Numerical elastic provider invoked by two physically loaded instrument jobs; authored parameters, no deformable contact model. Failed attempt 001 retained.')
artifact('arena_standard_policy_runner','reports/arena-policy-runner-001/qualification.json',lambda d:d['status']=='passed' and d['metrics']['success_rate']==1. and d['metrics']['num_episodes']==32,'Native Arena action manager, public observations, standard policy runner and scientific metrics across repeated physical resets')
artifact('operator_launcher_end_to_end','reports/runs/lab-launcher-qualification-001/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['scientifically_valid'],'One-command model startup, physical lab execution, result capture and owned-service shutdown')
artifact('operator_owned_service_shutdown','reports/launches/lab-launcher-qualification-001/manifest.json',lambda d:d['status']=='completed' and d.get('model_shutdown',{}).get('status')=='stopped','Launcher records successful termination of its own model service')
artifact('thinking_comparison_complete','reports/expansion/local-completion-20261021-v1/combined-comparison.json',lambda d:d['status']=='completed' and len(d['comparisons'])==12,'All twelve declared thinking-agent comparisons, retaining original completed cases and explicit continuation provenance; no benefit assumption')
artifact('biology_thinking_executed','reports/runs/full-cell-biology-thinking-001/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['operational_success'],'Full physical biology workflow executed; scientific repeat decision scored separately, actual new repeats remain outside this task')
artifact('cosmos_adapter_persistence','reports/runs/cosmos-provenance-qualification-003/visual-adapter.json',lambda d:d['visual'] is True and bool(d['source_sha256']),'Adapter source and camera mode persist before native simulator shutdown; actual rerun, beyond the earlier image-input audit')
artifact('compression_pickup_regression','reports/motion-recovery-applied-003/qualification.json',lambda d:d['status']=='passed' and d.get('current_controller') is True,'Applied station-local pickup replay with unchanged checks and at most one explicitly recorded reference-policy placement recovery; failed attempt 001 retained')
artifact('final_controller_elastic_coupling','reports/runs/full-cell-elastic-reference-006/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['scientifically_valid'],'Coupled numerical process rerun on the final guarded controller')
artifact('final_controller_comparison','reports/expansion/final-controller-20261021-v2/status.json',lambda d:d['status']=='completed' and len(d['comparisons'])==12 and any(c['score'].get('scientifically_valid') for c in d['comparisons']),'Fresh complete three-condition study on final source, including real-agent scientific success; earlier studies retained separately')
artifact('final_controller_physical_reliability','reports/expansion/final-controller-20261021-v2/failure-audit.json',lambda d:d['status']=='complete' and d['observed_cases']==12 and all(not set(r['categories'])&{'physical_motion_failure','execution_error'} and r['score'].get('unintended_contacts',0)==0 for r in d['rows']),'All twelve final authored cases audited for motion failures and unintended contacts; agent stopping/scientific failure remain separate')
artifact('physical_facility_scheduler_and_recovery','reports/physical-scheduler-002/qualification.json',lambda d:d['status']=='passed' and d['facility_scheduler']['success'] and any(c['refine'] and c['accepted'] for c in d['docking_checks']),'Bounded three-station physical scheduler workflow with actual wheel-driven dock correction')
artifact('physical_facility_obstructed_aisle','reports/physical-scheduler-detour-002/qualification.json',lambda d:d['status']=='passed' and d['peak_obstacle_contact_N']==0 and bool(d['station_network'].get('route_planning')),'Declared-obstacle transit planning and physical completion; not online perception/replanning')
artifact('parallel_complete_facilities','reports/parallel-facilities-001/qualification.json',lambda d:d['status']=='passed' and len(d['worlds'])==2 and d['process_overlap_s']>0 and all(w['physical_status']=='passed' and w['scheduler_success'] and w['audit']['status']=='passed' for w in d['worlds']),'Two complete process-isolated physical labs; not native GPU world batching')
def current_native_audit(d):
 run=ROOT/a.native_run
 report=json.loads((run/'qualification.json').read_text())
 audit_sources=d.get('audit_sources_sha256',{})
 required={'native_lab_audit.py':ROOT/'labenv/native_lab_audit.py','native_numeric_audit.py':ROOT/'labenv/native_numeric_audit.py',
           'audit_native_labs.py':ROOT/'scripts/audit_native_labs.py'}
 return (d['status']=='passed' and bool(d.get('checks')) and all(c['passed'] for c in d['checks'])
         and report.get('status')=='passed' and report.get('workflow_qualified') is True and report.get('num_envs',0)>=2
         and d['qualification_sha256']==hashlib.sha256((run/'qualification.json').read_bytes()).hexdigest()
         and d['audit_source_sha256']==hashlib.sha256((ROOT/'labenv/native_lab_audit.py').read_bytes()).hexdigest()
         and set(audit_sources)==set(required) and all(hashlib.sha256(path.read_bytes()).hexdigest()==audit_sources[name]
             and hashlib.sha256((run/'native-auditor'/name).read_bytes()).hexdigest()==audit_sources[name] for name,path in required.items())
         and bool(report.get('source_sha256')) and all((run/name).is_file() and hashlib.sha256((run/name).read_bytes()).hexdigest()==digest for name,digest in report.get('source_sha256',{}).items()))
artifact('native_gpu_complete_laboratories',a.native_run+'/native-audit.json',current_native_audit,'One native GPU scene with complete physical handoffs, contact recovery, per-world scientific jobs and bounded reset isolation; reference skills, not arbitrary layouts or external agent orchestration')
artifact('native_nonlinear_complete_workflow',a.native_run+'/qualification.json',lambda d:d.get('process_provider')=='hyperelastic'
         and d.get('workflow_qualified') is True and d.get('scientific_valid_worlds')==d.get('num_envs') and d.get('num_envs',0)>=4,
         'Four robot-delivered complete workflows with reduced nonlinear Warp instrument jobs; interpreted together with the independent native audit, not 3D deformable contact or empirical validation')
artifact('gpu_parent_death_and_lease_cleanup','reports/gpu-lifecycle-001/qualification.json',lambda d:d.get('status')=='passed'
         and len(d.get('checks',[]))==5 and all(c['passed'] for c in d['checks']) and d.get('native_worker_cancelled') is True,
         'Actual native GPU parent-death test: inherited lease, cancellation, preserved failure evidence and released kernel lock')
artifact('native_operator_restart_ownership','reports/operator-jobs/observer-restart-qualification.json',lambda d:d.get('status')=='passed'
         and d.get('verified_live_after_restart') is True,'Actual observer restart retained identity of the independent physical worker')
artifact('native_operator_stop','reports/operator-jobs/41cad92eed69.json',lambda d:d.get('status')=='stopped'
         and bool(d.get('stop_requested_utc')) and json.loads((ROOT/d['output']/'qualification.json').read_text()).get('cancellation_reason')=='signal_15',
         'Browser-requested stop terminated its owned native worker with interruption evidence; not scientific success')
def bound_audit(d,folder,subdir,required,statuses=('passed',)):
 sources=d.get('audit_sources_sha256',{})
 return (d.get('status') in statuses and bool(d.get('checks')) and all(c['passed'] for c in d['checks'])
         and set(sources)==set(required) and all(hashlib.sha256(path.read_bytes()).hexdigest()==sources[name]
             and hashlib.sha256((folder/subdir/name).read_bytes()).hexdigest()==sources[name] for name,path in required.items())
         and bool(d.get('input_sha256')) and all((folder/name).resolve().is_relative_to(folder.resolve())
             and hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in d['input_sha256'].items()))
control_sources={name:ROOT/'labenv'/name for name in ('native_control_audit.py','native_experiment_audit.py','native_numeric_audit.py','native_scientific_plan.py')}
control_sources['audit_native_controlled.py']=ROOT/'scripts/audit_native_controlled.py'
artifact('native_independent_live_control','reports/native-live-control-workflow-001/control-audit.json',lambda d:bound_audit(d,ROOT/'reports/native-live-control-workflow-001','control-auditor',control_sources)
         and d.get('scientific_valid_worlds')==4,
         'Four separate public-only feedback controllers, one native full mobile lab per world; reference controllers, not LLMs or Gym/Arena integration')
def eight_complete_labs(d):
 folder=ROOT/'reports/native-live-control-scale-003'
 physical=json.loads((folder/'physical/qualification.json').read_text())
 return (bound_audit(d,folder,'control-auditor',control_sources) and d.get('scientific_valid_worlds')==8
         and physical.get('num_envs')==8 and physical.get('requested_stage')=='workflow' and physical.get('operations_completed') is True
         and any(e.get('outcome')=='measurement_quality_failed' for w in physical.get('worlds',[]) for e in w.get('events',[])))
artifact('eight_native_complete_labs_and_refused_acquisition','reports/native-live-control-scale-003/control-audit.json',eight_complete_labs,
         'Eight complete native GPU mobile labs with separate public reference controllers, actual refused acquisition/physical diagnostic recovery, eight valid conclusions, zero monitored workstation contact and a bounded reset probe. Not eight LLM agents, asynchronous episode resets or a controlled speed comparison.')
def native_session_bound(d,name):
 folder=ROOT/'reports'/name
 inputs=d.get('input_sha256',{})
 return (d.get('execution_integrity_passed') is True and bool(d.get('checks')) and all(c.get('passed') is True for c in d['checks'])
         and bool(inputs) and all((folder/path).resolve().is_relative_to(folder.resolve()) and hashlib.sha256((folder/path).read_bytes()).hexdigest()==sha for path,sha in inputs.items())
         and all(inputs.get('session-auditor/'+name)==hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest() for name in ('native_session_audit.py','native_numeric_audit.py','native_scientific_plan.py','native_support_audit.py','native_control_audit.py','native_experiment_audit.py','native_agent.py','model_choice.py','native_specimens.py','native_recorded_audit.py','native_placement.py','native_placement_audit.py'))
         and inputs.get('session-auditor/recorded_materials.py')==hashlib.sha256((ROOT/'scripts/recorded_materials.py').read_bytes()).hexdigest())
def furnished_room_bound(d):
 folder=ROOT/'reports'/a.native_room_run
 physical=json.loads((folder/'session/physical/qualification.json').read_text())
 room=physical.get('room',{})
 return (native_session_bound(d,a.native_room_run) and d.get('scientific_valid_episodes')==2
         and physical.get('num_envs')==2 and physical.get('requested_stage')=='workflow'
         and room.get('size_m')==[10.,7.] and len(room.get('workstations',[]))==8
         and len(physical.get('contact_monitoring',{}).get('partners',[]))==9)
artifact('furnished_native_room_complete_route','reports/'+a.native_room_run+'/session-audit.json',furnished_room_bound,
         'Two independently controlled 10 x 7 m furnished rooms, actual preparation-to-balance-to-archive custody and valid science, all nine furniture/shell collision groups monitored. Only three of eight workstation process routes connected; not spatial compression integration or arbitrary room variants.')
def spatial_compression_bound(d):
 folder=ROOT/'reports/spatial-compression-qualification-002'
 if d.get('status')!='passed' or len(d.get('checks',[]))!=23 or not all(c.get('passed') is True for c in d['checks']):return False
 for name,sha in d.get('source_sha256',{}).items():
  if not (ROOT/name).resolve().is_relative_to(ROOT):return False
  if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/Path(name).name).read_bytes()).hexdigest()!=sha:return False
 if {row.get('name') for row in d.get('cases',[])}!={'baseline','time-refined','stiffer','mesh-refined'}:return False
 for row in d['cases']:
  base=folder/row['name'];q=json.loads((base/'qualification.json').read_text());raw=(base/'spatial-trace.json').read_bytes()
  if q.get('status')!='passed' or q.get('device')!='cuda:0' or q.get('trace_sha256')!=hashlib.sha256(raw).hexdigest() or row.get('trace_sha256')!=q.get('trace_sha256'):return False
  if len(q.get('checks',[]))!=9 or not all(c.get('passed') is True for c in q['checks']):return False
  for name,sha in q.get('source_sha256',{}).items():
   if d['source_sha256'].get(name)!=sha or hashlib.sha256((base/Path(name).name).read_bytes()).hexdigest()!=sha:return False
  trace=json.loads(raw)
  if not trace.get('tetrahedra') or not all(type(frame.get('external_platen_work_J')) in (int,float) for frame in trace.get('frames',[])):return False
 return bool(d.get('source_sha256'))
artifact('spatial_3d_tetrahedral_compression','reports/spatial-compression-qualification-002/qualification.json',spatial_compression_bound,
         'Actual Newton GPU 3D free-node deformation/contact and per-substep work, four fresh mesh/time/modulus cases, energy/stress and equilibrium checks. Synthetic elastic solid only; not experimental calibration, fracture or a room-integrated instrument.')
def spatial_room_bound(d,name=None):
 folder=ROOT/'reports'/(name or a.spatial_room_run)
 if d.get('status')!='passed' or d.get('requested_stage')!='workflow' or not d.get('checks') or not all(c.get('passed') is True for c in d['checks']):return False
 physical=json.loads((folder/'session/physical/qualification.json').read_text())
 root=json.loads((folder/'qualification.json').read_text())
 if root.get('status')!='executed' or root.get('stage')!='workflow' or physical.get('status')!='evaluated' or physical.get('process_provider')!='spatial':return False
 if physical.get('num_envs',0)<2 or d.get('scientific_valid_episodes')!=physical['num_envs'] or physical.get('room',{}).get('physical_route')!=['preparation','measurement','compression','archive']:return False
 inputs=d.get('input_sha256',{})
 if not inputs or not all((folder/name).resolve().is_relative_to(folder.resolve()) and hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in inputs.items()):return False
 network=json.loads((folder/'session/physical/station-network.json').read_text())
 architected=bool(network.get('spatial_architectures'))
 auditors={'room_spatial_audit.py','spatial_fem.py','room_scientific.py'}
 if architected:auditors.add('architected_geometry.py')
 if network.get('instrument_detail'):auditors.add('native_instrument_detail.py')
 if set(d.get('audit_sources_sha256',{}))!=auditors:return False
 for name,sha in d['audit_sources_sha256'].items():
  if hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/'spatial-room-auditor'/name).read_bytes()).hexdigest()!=sha:return False
 current=['native_lab_runner.py','native_session_control.py','room_scientific.py','room_instrument_runtime.py','spatial_process.py','spatial_process_kernels.py','spatial_fem.py','native_specimens.py']
 if architected:current+=['architected_geometry.py','room_architectures.py']
 if network.get('instrument_detail'):current+=['native_instrument_detail.py']
 for name in current:
  sha=physical.get('source_sha256',{}).get(name)
  if not sha or hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/'session/physical'/name).read_bytes()).hexdigest()!=sha:return False
 return all({c['frame'] for c in episode.get('spatial_camera_records',[])}=={0,21,27,32,48,60} for episode in physical.get('completed_episodes',[]))
artifact('furnished_room_spatial_instrument_integration','reports/'+a.spatial_room_run+'/spatial-room-audit.json',spatial_room_bound,
 'Complete two-world preparation-to-balance-to-guarded-compression-to-archive route with actual custody, load and guard checks, online GPU 3D deformation, native solver-state-bound instrument views and independently scored science. Separate rigid handling and deformable process; synthetic elastic material. Failed fixture and running attempts do not close this gate.')
def architected_matrix_bound(d):
 folder=ROOT/'reports/architected-spatial-qualification-001'
 if d.get('status')!='passed' or len(d.get('checks',[]))!=49 or not all(c.get('passed')is True for c in d['checks']):return False
 sha=d.get('audit_source_sha256')
 if not sha or hashlib.sha256((ROOT/'scripts/audit_architected_sensitivity.py').read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/'audit_architected_sensitivity.py').read_bytes()).hexdigest()!=sha:return False
 if not d.get('input_sha256'):return False
 for name,sha in d['input_sha256'].items():
  path=(ROOT/name).resolve()
  if not path.is_relative_to(ROOT) or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:return False
  if path.name=='qualification.json':
   q=json.loads(path.read_text())
   for source,expected in q['source_sha256'].items():
    actual=ROOT/('scripts' if source=='qualify_architected_process.py' else 'labenv')/source
    if hashlib.sha256(actual.read_bytes()).hexdigest()!=expected or hashlib.sha256((path.parent/source).read_bytes()).hexdigest()!=expected:return False
 return True
artifact('architected_spatial_numerical_matrix','reports/architected-spatial-qualification-001/qualification.json',architected_matrix_bound,
 'Actual capped porous BCC/Schwarz-P tetrahedral GPU jobs: SI geometry, mass, independent energy/force checks, timestep/contact sensitivity and separate single-world reference. Fixed voxel geometries only; no continuum convergence, empirical calibration, crush, self-contact or fracture claim.')
artifact('architected_complete_furnished_rooms','reports/native-room-spatial-architected-002/spatial-room-audit.json',lambda d:spatial_room_bound(d,'native-room-spatial-architected-002'),
 'Fresh complete furnished-room execution of two distinct geometry-derived mass/inertia specimens, handled as rigid envelopes, followed by online spatial deformation and scientific scoring. Failed startup or in-progress motion cannot close this gate.')
artifact('detailed_native_furnished_rooms','reports/native-room-spatial-detailed-001/spatial-room-audit.json',lambda d:spatial_room_bound(d,'native-room-spatial-detailed-001'),
 'Actual two-room execution with the detailed native frame and two extra monitored housing colliders, own-world force/height display segments, native instrument/panel views, online deformation, interlocks and scientific archive completion. Construction checks alone cannot close this gate.')
def room_variant_bound(d):
 folder=ROOT/'reports/native-room-spatial-variant-distributed-001/layout-audit'
 if d.get('status')!='passed' or not d.get('checks') or not all(c.get('passed')is True for c in d['checks']):return False
 if not d.get('input_sha256') or not all((ROOT/name).resolve().is_relative_to(ROOT) and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in d['input_sha256'].items()):return False
 sources={'audit_room_variant.py':ROOT/'scripts/audit_room_variant.py','build_room_variant.py':ROOT/'scripts/build_room_variant.py','room_layout.py':ROOT/'labenv/room_layout.py'}
 if set(d.get('audit_sources_sha256',{}))!=set(sources):return False
 if not all(hashlib.sha256(path.read_bytes()).hexdigest()==d['audit_sources_sha256'][name] and hashlib.sha256((folder/name).read_bytes()).hexdigest()==d['audit_sources_sha256'][name] for name,path in sources.items()):return False
 core=json.loads((folder.parent/'spatial-room-audit.json').read_text())
 return spatial_room_bound(core,folder.parent.name) and len(d.get('worlds',[]))>=2 and all(w.get('scientifically_valid')is True and w.get('compiled_detours',0)>0 and bool(w.get('cart_clearance_m')) for w in d['worlds'])
artifact('distributed_native_room_configuration_and_detour','reports/native-room-spatial-variant-distributed-001/layout-audit/qualification.json',room_variant_bound,
 'Fresh two-world workflow in physically relocated ports with the actual declared aisle obstacle, exact compiled/delivered waypoints, sampled detour trajectory, per-step contact monitoring and scientific archive completion. Offline geometry planning, not unexpected-obstacle sensing or arbitrary-layout generalization.')
def room_plan_campaign_bound(d,require_rehearsal=False):
 folder=ROOT/'reports'/a.room_plan_campaign
 sources={name:ROOT/'labenv'/name for name in ('room_plan_campaign_audit.py','room_planning.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_control_audit.py','spatial_fem.py','architected_geometry.py')}
 if not bound_audit(d,folder,'campaign-auditor',sources,statuses=('passed','invalid_science','qualified_with_truncations')) or d.get('execution_integrity_passed')is not True:return False
 campaign=json.loads((folder/'campaign.json').read_text())
 if campaign.get('status')!='completed' or campaign.get('local_models_only')is not True or campaign.get('initial_proposal_model_authored')is not True:return False
 for name,sha in campaign.get('source_sha256',{}).items():
  current=ROOT/('scripts' if name.startswith('run_') else 'labenv')/name
  if not current.is_file() or hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 for phase in campaign.get('phases',[]):
  if phase['name']not in ('development-rehearsal','final-execution'):continue
  physical=json.loads((folder/phase['name']/'session/physical/qualification.json').read_text())
  if physical.get('num_envs',0)<2 or physical.get('requested_stage')!='workflow' or physical.get('process_provider')!='spatial':return False
  for name in ('native_lab_runner.py','native_session_control.py','room_scientific.py','room_instrument_runtime.py','spatial_process.py','spatial_process_kernels.py','spatial_fem.py','native_specimens.py','architected_geometry.py','room_architectures.py','native_instrument_detail.py'):
   sha=physical.get('source_sha256',{}).get(name)
   if not sha or hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest()!=sha:return False
 if require_rehearsal:
  return campaign.get('rehearsal_requested')is True and campaign.get('procedure_changed')is True and d.get('scientific_valid_episodes',0)>=2 and bool(campaign.get('task_outcomes')) and all(row.get('task_valid')is True for row in campaign['task_outcomes'])
 return True
artifact('furnished_room_real_model_plan_execution','reports/'+a.room_plan_campaign+'/campaign-audit.json',room_plan_campaign_bound,
 'Actual cached local model authors its own procedure for complete furnished spatial-material rooms; exact commands, public-only inputs, owned services, 3D physics and independent scoring are bound. Invalid/unscored model outcomes may satisfy integrity; useful rehearsal is a separate gate.')
artifact('furnished_room_model_selected_rehearsal_revision','reports/'+a.room_plan_campaign+'/campaign-audit.json',lambda d:room_plan_campaign_bound(d,True),
 'The local model must actually choose independent whole-room rehearsal, revise its own procedure from public development evidence and complete at least two scientifically valid separate evaluation episodes at the stated target strain. No comparative benefit or calibrated material prediction is implied.')
def room_tool_campaign_bound(d,require_recovery=False):
 folder=ROOT/'reports'/a.room_tool_campaign
 if d.get('schema_version')!='room-tool-campaign-audit-1' or d.get('execution_integrity_passed')is not True or not d.get('checks') or not all(c.get('passed')is True for c in d['checks']):return False
 if not d.get('input_sha256') or not all((folder/name).resolve().is_relative_to(folder.resolve()) and hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in d['input_sha256'].items()):return False
 sources=d.get('audit_sources_sha256',{})
 if 'room_rehearsal_tool_audit.py'not in sources or not all(hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest()==sha and hashlib.sha256((folder/'tool-campaign-auditor'/name).read_bytes()).hexdigest()==sha for name,sha in sources.items()):return False
 root=json.loads((folder/'campaign.json').read_text())
 if root.get('status')!='completed' or root.get('profile')!='room_tool_campaign' or root.get('local_models_only')is not True:return False
 for name,sha in root['source_sha256'].items():
  current=ROOT/('scripts' if name in ('run_room_tool_campaign.py','run_room_session_agents.py','run_native_session_agents.py','serve_local_quantized_agent.py','audit_room_world_scene.py') else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 for phase in root['phases']:
  if phase['name']not in ('development-rehearsal','final-execution'):continue
  physical=json.loads((folder/phase['name']/'session/physical/qualification.json').read_text())
  if physical.get('num_envs')!=4 or physical.get('requested_stage')!='workflow' or not physical.get('world_bundle'):return False
  for name,sha in physical['source_sha256'].items():
   if hashlib.sha256((ROOT/('scripts' if name in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/name).read_bytes()).hexdigest()!=sha:return False
 if require_recovery:
  dev=d.get('development_summary')or{}
  return root.get('rehearsal_requested')is True and root.get('procedure_changed')is True and bool(d.get('requested_public_inspections')) and d.get('task_valid_episodes')==4 and dev.get('scientific_invalid_episodes',0)+dev.get('scientific_unscored_episodes',0)>0
 return True
artifact('full_room_model_procedure_tools','reports/'+a.room_tool_campaign+'/campaign-audit.json',room_tool_campaign_bound,
 'Actual local model authors every procedure command, chooses whether to rehearse, requests its own public development-world records and transfers unchanged final commands into four heterogeneous native rooms. Wire prompts, exact observations, costs and independent science are bound. Integrity permits failed science.')
artifact('full_room_agent_selected_rehearsal_recovery','reports/'+a.room_tool_campaign+'/campaign-audit.json',lambda d:room_tool_campaign_bound(d,True),
 'The model must choose rehearsal, inspect requested public records and revise a procedure with an invalid/unscored development outcome, then complete all four separate frozen evaluation experiments at the requested strain. This does not establish comparative benefit, causal visual benefit or empirical material fidelity.')
def room_arena_runner_bound(d):
 folder=ROOT/'reports'/a.room_arena_run
 if d.get('execution_integrity_passed')is not True or not d.get('checks') or not all(c.get('passed')is True for c in d['checks']):return False
 if not d.get('input_sha256') or not all((folder/n).resolve().is_relative_to(folder.resolve()) and hashlib.sha256((folder/n).read_bytes()).hexdigest()==sha for n,sha in d['input_sha256'].items()):return False
 sources=d.get('audit_sources_sha256',{})
 if 'room_arena_audit.py'not in sources:return False
 for name,sha in sources.items():
  current=ROOT/('scripts' if name=='audit_room_world_scene.py' else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/'room-episode-auditor'/name).read_bytes()).hexdigest()!=sha:return False
 root=json.loads((folder/'qualification.json').read_text());physical=json.loads((folder/'session/physical/qualification.json').read_text())
 if root.get('status')!='executed' or root.get('interface')!='arena_external_full_room_runner' or root.get('native_action_manager_registration')is not False:return False
 for name,sha in root['source_sha256'].items():
  current=ROOT/('integrations/arena' if name=='furnished_room.py' else 'scripts' if name in ('qualify_room_arena_runner.py','run_room_session_agents.py') else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 for name,sha in physical['source_sha256'].items():
  current=ROOT/('scripts' if name in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 upstream={'policy_runner.py':'evaluation/policy_runner.py','policy_base.py':'policy/policy_base.py','metric_data.py':'metrics/metric_data.py','metric_term_cfg.py':'metrics/metric_term_cfg.py','metrics_logger.py':'metrics/metrics_logger.py'}
 return (set(root.get('upstream_sources_sha256',{}))==set(upstream)
     and all(hashlib.sha256((ROOT/'vendor/IsaacLab-Arena/isaaclab_arena'/path).read_bytes()).hexdigest()==root['upstream_sources_sha256'][name] for name,path in upstream.items())
     and root.get('runner_profile_events')==['call','return'] and physical.get('num_envs')==4 and physical.get('episodes_per_world')==2
     and d.get('scientific_valid_episodes')==7 and d.get('scientific_unscored_episodes')==1)
artifact('furnished_room_upstream_arena_runner','reports/'+a.room_arena_run+'/room-episode-audit.json',room_arena_runner_bound,
 'Actual upstream rollout_policy/PolicyBase/metric schemas over four complete furnished native rooms and two epochs: exact public Gym actions, independent physical resets, seven valid archives and one deliberate unscored refusal control. External process bridge; not native Arena manager/action-manager registration, learned motor control or an LLM result.')
def heterogeneous_scene_bound(d):
 folder=ROOT/'reports/native-room-spatial-heterogeneous-scene-004'
 if d.get('status')!='passed' or d.get('workflow_qualified')is not False or not d.get('checks') or not all(c.get('passed')is True for c in d['checks']):return False
 if not d.get('input_sha256') or not all((ROOT/name).resolve().is_relative_to(ROOT) and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in d['input_sha256'].items()):return False
 for name,sha in d.get('source_sha256',{}).items():
  current=ROOT/('scripts' if name=='audit_room_world_scene.py' else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/'scene-audit'/name).read_bytes()).hexdigest()!=sha:return False
 physical=json.loads((folder/'session/physical/qualification.json').read_text())
 if physical.get('num_envs')!=4 or physical.get('physics_replication_enabled')is not False:return False
 for name,sha in physical['source_sha256'].items():
  current=ROOT/('scripts' if name in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 return len({network['id'] for network in physical['world_networks']})>=2 and len(physical.get('world_initialization_readbacks',[]))==4
artifact('heterogeneous_native_scene_and_body_assignment','reports/native-room-spatial-heterogeneous-scene-004/scene-audit/qualification.json',heterogeneous_scene_bound,
 'Four actual GPU PhysX rooms with two scene geometries, native clone-mask/source readback, own-port movable-body initialization and geometry-derived masses/inertias. Scene and initialization only; does not qualify complete workflows or resets.')
heterogeneous_sources={name:ROOT/'labenv'/name for name in ('room_world_workflow_audit.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_control_audit.py','spatial_fem.py','architected_geometry.py','room_worlds.py')}
heterogeneous_sources.update({name:ROOT/'scripts'/name for name in ('audit_room_world_scene.py','build_room_variant.py')})
artifact('heterogeneous_native_complete_furnished_labs','reports/native-room-spatial-heterogeneous-001/room-plan-audit.json',
 lambda d:bound_audit(d,ROOT/'reports/native-room-spatial-heterogeneous-001','room-plan-auditor',heterogeneous_sources)
     and d.get('heterogeneous_workflow_qualified')is True and d.get('scientific_valid_episodes')==4,
 'Four complete furnished laboratory workflows with two physically distinct layouts in one native GPU process: own routing/custody/guards, online 3D compression, displays/cameras and independent scientific archive outcomes. Reference public controllers; not learned policies, useful LLM rehearsal or online unexpected-obstacle sensing.')
def room_observer_bound(d,name='native-room-observer-003'):
 if d.get('status')!='passed' or d.get('workflow_qualification_inferred')is not False or not d.get('checks') or not all(c.get('passed')is True for c in d['checks']):return False
 if not d.get('source_sha256') or not all((ROOT/name).resolve().is_relative_to(ROOT) and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in d['source_sha256'].items()):return False
 folder=ROOT/'reports'/name;manifest=folder/'manifest.json'
 if hashlib.sha256(manifest.read_bytes()).hexdigest()!=d.get('manifest_sha256'):return False
 exported=json.loads(manifest.read_text())
 return all((folder/name).resolve().is_relative_to(folder) and hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in exported['files_sha256'].items()) and all((ROOT/name).resolve().is_relative_to(ROOT/'reports') and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in exported['input_sha256'].items())
artifact('interactive_native_room_observer','reports/'+a.room_observer_check+'/qualification.json',room_observer_bound,
 'Orbitable frozen native room, exact recorded base/TCP/sample centres, original events and six native applied mesh/crosshead states per job, checked against original evidence. Recorded observer only; no live physics, reconstructed articulation or new workflow-success claim.')
artifact('native_recorded_articulation_observer','reports/'+a.articulation_observer_check+'/qualification.json',lambda d:room_observer_bound(d,'native-room-observer-005'),
 'Original visual robot geometry driven by 480 actual recorded pose samples per world through all recorded phases, with own-world sample poses, commands/epochs and runtime dimensions. Source workflow independently passed; this gate checks correspondence, not new scientific success.')
artifact('furnished_room_model_decision_observer','reports/'+a.decision_observer_check+'/qualification.json',lambda d:room_observer_bound(d,'native-room-model-observer-001'),
 'Actual historical local-model explanations, released public observations, delivered commands and native operation results in four furnished rooms/eight contexts. Separate recorded pose/result clocks and operational/valid/invalid/unscored counts. Observer correspondence only; the original eight tasks failed unscored and no useful recovery or fresh physical agent qualification is inferred.')
range_sources={name:ROOT/'labenv'/name for name in ('native_range_audit.py','native_footprint.py','range_navigation.py','room_layout.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_support_audit.py','native_control_audit.py','spatial_fem.py','architected_geometry.py')}
range_sources['build_room_variant.py']=ROOT/'scripts/build_room_variant.py'
def native_range_bound(d,name,scene_only):
 folder=ROOT/'reports'/name
 if not bound_audit(d,folder,'range-scene-auditor' if scene_only else 'room-plan-auditor',range_sources) or d.get('scene_only')is not scene_only:return False
 q=json.loads((folder/'session/physical/qualification.json').read_text())
 for source,sha in q.get('source_sha256',{}).items():
  path=ROOT/('scripts' if source in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/source
  if hashlib.sha256(path.read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/'session/physical'/source).read_bytes()).hexdigest()!=sha:return False
 return bool(q.get('range_sensor_sdk',{}).get('scene_query_support')) and (scene_only or d.get('online_range_workflow_qualified')is True)
artifact('native_horizontal_range_sensor','reports/native-range-room-scene-013/range-scene-audit.json',lambda d:native_range_bound(d,'native-range-room-scene-013',True),
 'Actual native PhysX returns in two furnished labs, analytic unknown-cart intersections, geometry-bound actual link collision envelopes, supported explicit cart-contact filtering, strict model-property readbacks and journal-bound scans. Ideal single-plane ranging/exact odometry; no online completion or moving-object perception claim.')
artifact('native_online_unknown_obstacle_recovery','reports/native-room-spatial-range-009/room-plan-audit.json',lambda d:native_range_bound(d,'native-room-spatial-range-009',False),
 'Two complete native room workflows with an unmapped physical cart, sensor-selected occupancy, online replanning, actual sampled clearance/contact custody and valid compression/archive science. Planned routes alone cannot close this gate.')
def live_room_observer_bound(d):
 return observer_assessment_bound(ROOT,d)
artifact('native_live_room_inspection','reports/'+a.live_room_check+'/qualification.json',live_room_observer_bound,
 'Point-in-time read-only live room correspondence: frozen USD, own native link/sample/command records, independently verified coordinator/SDK identities, and native PNG transport. Pose/event/camera clocks are separate. A passed observer check does not qualify the workflow or promise a still-running worker.')
artifact('native_recorded_instrument_inspection','reports/'+a.instrument_observer_check+'/qualification.json',
 lambda d:instrument_assessment_bound(ROOT,ROOT/'reports'/a.instrument_observer_check,d),
 'Recorded read-only material inspection in each actual native room: six captured mesh/actuator readbacks, original matching PNGs, solver force/height/energy, frozen configuration and world/job/epoch identity. No interpolation, live-owner, scientific-success or empirical-material qualification is inferred.')
artifact('native_absolute_support_endpoint','reports/native-support-endpoint-003/session-audit.json',
 lambda d:native_session_bound(d,'native-support-endpoint-003') and d.get('scientific_valid_episodes')==4 and d.get('scientific_unscored_episodes')==0,
 'Two native Gym laboratories, two epochs each: actual 30 mm absolute withdrawal, repeated observed no-effect, unchanged fresh mass/assay, refused acceptance when measurements are missing and per-world resets. Reference fixture qualification; not model improvement or furnished-room success.')
def room_episodes_bound(d):
 folder=ROOT/'reports'/a.room_episode_run
 if d.get('execution_integrity_passed')is not True or not d.get('checks') or not all(c.get('passed')is True for c in d['checks']):return False
 inputs=d.get('input_sha256',{})
 if not inputs or not all((folder/name).resolve().is_relative_to(folder.resolve()) and hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in inputs.items()):return False
 root=json.loads((folder/'qualification.json').read_text());physical=json.loads((folder/'session/physical/qualification.json').read_text())
 if root.get('profile')!='room_episodes' or root.get('episode_profile')!='reset' or physical.get('num_envs')!=4 or physical.get('episodes_per_world')!=2:return False
 if d.get('scientific_valid_episodes')!=7 or d.get('scientific_invalid_episodes')!=0 or d.get('scientific_unscored_episodes')!=1:return False
 if not physical.get('world_bundle') or len({n['id'] for n in physical.get('world_networks',[])})<2:return False
 for name,sha in d.get('audit_sources_sha256',{}).items():
  current=ROOT/('scripts' if name=='audit_room_world_scene.py' else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha or hashlib.sha256((folder/'room-episode-auditor'/name).read_bytes()).hexdigest()!=sha:return False
 if not d.get('audit_sources_sha256',{}).get('room_episode_audit.py'):return False
 for name,sha in physical.get('source_sha256',{}).items():
  current=ROOT/('scripts' if name in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 for name,sha in root.get('source_sha256',{}).items():
  current=ROOT/('scripts' if name=='qualify_room_episodes.py' else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 return bool(physical.get('source_sha256')) and bool(root.get('source_sha256'))
artifact('heterogeneous_furnished_room_episode_resets','reports/'+a.room_episode_run+'/room-episode-audit.json',room_episodes_bound,
 'Four furnished GPU rooms, two layouts/architectures and two independent epochs each: one deliberate unscored refusal-budget control, seven valid complete workflows, actual own-room reset poses and concurrent sibling preservation. Reference scientific/robot controllers; no autonomous model success inferred.')
room_agent_sources={name:ROOT/'labenv'/name for name in ('room_agent_audit.py','room_agent.py','room_decision_workspace.py','native_agent.py','room_planning.py','room_episode_audit.py','room_plan_audit.py','room_scientific.py','native_scientific_plan.py','native_support_audit.py','native_control_audit.py','spatial_fem.py','architected_geometry.py','room_worlds.py','model_choice.py')}
room_agent_sources['audit_room_world_scene.py']=ROOT/'scripts/audit_room_world_scene.py'
def room_agents_bound(d,require_task_success=False):
 folder=ROOT/'reports'/a.room_agent_run
 if not bound_audit(d,folder,'room-episode-auditor',room_agent_sources,statuses=('passed','qualified_with_truncations','invalid_science')) or d.get('execution_integrity_passed')is not True:return False
 root=json.loads((folder/'qualification.json').read_text());physical=json.loads((folder/'session/physical/qualification.json').read_text())
 if root.get('controller')!='local_model_room' or root.get('local_models_only')is not True or physical.get('num_envs')!=4 or physical.get('episodes_per_world')!=2:return False
 for name,sha in physical.get('source_sha256',{}).items():
  current=ROOT/('scripts' if name in ('qualify_native_labs.py','recorded_materials.py') else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 for name,sha in root.get('source_sha256',{}).items():
  current=ROOT/('scripts' if name.startswith(('run_','serve_')) else 'labenv')/name
  if hashlib.sha256(current.read_bytes()).hexdigest()!=sha:return False
 runtime=json.loads((folder/'model/service/runtime.json').read_text())
 if runtime.get('source_sha256')!=hashlib.sha256((ROOT/'scripts/serve_local_quantized_agent.py').read_bytes()).hexdigest():return False
 if not require_task_success:return d.get('independent_model_contexts')==8
 successful=[o for o in d.get('task_outcomes',[]) if o.get('task_valid')is True]
 layouts=physical.get('world_networks',[])
 return len(successful)>=2 and len({layouts[o['world']]['id'] for o in successful})>=2
artifact('independent_furnished_room_real_model_execution','reports/'+a.room_agent_run+'/room-episode-audit.json',room_agents_bound,
 'Actual cached local model chooses every scientific/transfer command in four furnished rooms/two epochs, with separate public contexts, real HTTP prompt/response hashes, physical custody and independent scoring. Invalid conclusions/truncations may satisfy execution integrity; no fallback or rehearsal benefit claimed.')
artifact('independent_furnished_room_model_task_completion','reports/'+a.room_agent_run+'/room-episode-audit.json',lambda d:room_agents_bound(d,True),
 'At least two model-controlled archived experiments across both declared layouts must have independently valid measurements at the requested 8% compression. All eight outcomes remain reported; this bounded gate does not establish reliable general autonomy.')
def mpm_numerical_bound(d):
 folder=ROOT/'reports/mpm-cyclic-matrix-003';audit_folder=ROOT/'reports/mpm-independent-audit-003'
 return (d.get('status')=='passed' and d.get('numerically_qualified')is True and bool(d.get('checks')) and all(c.get('passed')is True for c in d['checks'])
         and d.get('integrated_native_instrument')is False and d.get('empirically_validated')is False
         and d.get('audit_sources_sha256',{}).get('mpm_compression_audit.py')==hashlib.sha256((ROOT/'labenv/mpm_compression_audit.py').read_bytes()).hexdigest()
         and hashlib.sha256((audit_folder/'mpm_compression_audit.py').read_bytes()).hexdigest()==d['audit_sources_sha256']['mpm_compression_audit.py']
         and bool(d.get('input_sha256')) and all((folder/name).resolve().is_relative_to(folder) and hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in d['input_sha256'].items()))
artifact('cyclic_mpm_numerical_matrix','reports/mpm-independent-audit-003/qualification.json',mpm_numerical_bound,
 'Independent synthetic MPM contact recovery/contrast, complete raw platen/parcel evidence, duplicate worlds and timestep/particle sensitivity. The current matrix failed five checks; no numerical qualification, empirical material validity or loaded native-device integration claimed.')
artifact('native_per_world_episode_fixture','reports/native-session-fixture-001/session-audit.json',
         lambda d:native_session_bound(d,'native-session-fixture-001') and d.get('scientific_valid_episodes')==3 and d.get('scientific_unscored_episodes')==1,
         'Actual native two-world/two-epoch balance fixture: device refusal, one deliberate budget truncation, independent terminal rewards, real per-world reset while a sibling is active. Reference policies; not a full mobile or learned-control claim.')
artifact('native_mobile_independent_episode_resets','reports/native-session-mobile-001/session-audit.json',
         lambda d:native_session_bound(d,'native-session-mobile-001') and d.get('scientific_valid_episodes')==3 and d.get('scientific_unscored_episodes')==1
             and json.loads((ROOT/'reports/native-session-mobile-001/session/physical/qualification.json').read_text()).get('requested_stage')=='workflow',
         'Two complete native mobile labs with separate Gym clients and two epochs each, including one deliberately truncated experiment, active-sibling reset and three valid archive completions. Not four successful agent episodes.')
artifact('native_episode_boundary_pose_journal','reports/native-session-boundary-trace-002/session-audit.json',
         lambda d:native_session_bound(d,'native-session-boundary-trace-002') and d.get('scientific_valid_episodes')==3 and d.get('scientific_unscored_episodes')==1
             and json.loads((ROOT/'reports/native-session-boundary-trace-002/session/physical/qualification.json').read_text()).get('session_evidence_version')==4,
         'Explicit terminal/reset pose snapshots after integration, final-step contact checks before reward closure, and replay preservation of same-step boundaries. Two-world native balance fixture, not a new complete mobile run.')
artifact('native_arena_policy_session','reports/native-session-arena-fixture-001/session-audit.json',
         lambda d:native_session_bound(d,'native-session-arena-fixture-001') and d.get('scientific_valid_episodes')==3 and d.get('scientific_unscored_episodes')==1,
         'Actual upstream PolicyBase drives typed Gym scientific observations/actions in shared native physics with asynchronous resets. This is a high-level policy interface, not the full Arena manager/stock-runner mobile task.')
artifact('native_nonlinear_command_refusal','reports/native-session-provider-refusal-001/session-audit.json',
         lambda d:native_session_bound(d,'native-session-provider-refusal-001') and d.get('scientific_valid_episodes')==2
             and json.loads((ROOT/'reports/native-session-provider-refusal-001/session/physical/qualification.json').read_text()).get('process_provider')=='hyperelastic',
         'Two contact-loaded native nonlinear jobs completed after one deliberately unsupported load was publicly refused. The sibling laboratory continued; numerical-domain and independent mass-validity scoring remain separate. Reduced constitutive provider, not 3D deformation/fracture.')
def native_model_session(d):
 return (native_session_bound(d,a.native_agent_session) and any(c.get('name')=='pinned_local_model_owned_and_stopped' and c.get('passed') is True for c in d.get('checks',[]))
         and json.loads((ROOT/'reports'/a.native_agent_session/'session/physical/qualification.json').read_text()).get('requested_stage')=='workflow')
artifact('native_local_model_episode_control','reports/'+a.native_agent_session+'/session-audit.json',
         native_model_session,
         'Actual cached local checkpoint selects every native instrument action through its own public world context. Provenance/delivery gate, separate from scientific success; no fallback or scripted repair.')
artifact('native_local_model_scientific_completion','reports/'+a.native_agent_session+'/session-audit.json',
         lambda d:native_model_session(d) and d.get('scientific_valid_episodes')==2 and d.get('scientific_invalid_episodes')==0 and d.get('scientific_unscored_episodes')==0,
         'Both local-model-controlled full mobile episodes must complete with scientifically valid measurements on the two declared development fixtures. No held-out or comparative benefit claim.')
for suffix,stage in [('fixture','balance'),('mobile','workflow')]:
 name='native-specimens-'+suffix+'-001'
 artifact('native_variable_specimens_'+suffix,'reports/'+name+'/session-audit.json',
          lambda d,name=name,stage=stage:native_session_bound(d,name) and d.get('scientific_valid_episodes')==2 and json.loads((ROOT/'reports'/name/'session/physical/qualification.json').read_text()).get('requested_stage')==stage,
          'Actual PhysX mass/inertia readback, force weighing and loaded published-compression replay for 1.5600 g and 7.4933 g rigid cuboids. '+stage+' qualification only; source curves are historical data, not simulated buckling/fracture.')
for name,stage in [('native-placement-fixture-001','balance'),('native-placement-mobile-002','workflow')]:
 artifact('native_physical_regrasp_'+stage,'reports/'+name+'/session-audit.json',
          lambda d,name=name,stage=stage:native_session_bound(d,name) and d.get('scientific_valid_episodes')==3 and d.get('scientific_unscored_episodes')==1
              and json.loads((ROOT/'reports'/name/'session/physical/qualification.json').read_text()).get('requested_stage')==stage,
          'Actual offset loading and agent-requestable IK regrasp with physical finger contact, lift and deposit checks; clear/recovered cases valid and unrecovered overhang unscored. '+stage+' qualification; supplied reference procedures, not model vision success.')
def placement_gym_bound(d):
 name='native-placement-gym-fixture-001';folder=ROOT/'reports'/name
 sources=d.get('bridge_audit_sources_sha256',{})
 return (native_session_bound(d,name) and d.get('scientific_valid_episodes')==3 and d.get('scientific_unscored_episodes')==1
         and set(sources)=={'native_placement_gym_audit.py','native_gym.py'}
         and all(hashlib.sha256((ROOT/'labenv'/name).read_bytes()).hexdigest()==sha
             and hashlib.sha256((folder/'gym-auditor'/name).read_bytes()).hexdigest()==sha for name,sha in sources.items())
         and json.loads((folder/'qualification.json').read_text()).get('interface')=='gym')
artifact('native_physical_regrasp_gym_bridge','reports/native-placement-gym-fixture-001/gym-audit.json',placement_gym_bound,
         'Ten-action opt-in scientific Gym bridge, legacy IDs preserved: every encoded observation and requested action compared against actual native client journals. Three valid/one deliberate unscored fixture outcome, not a learned policy or full mobile Arena manager qualification.')
artifact('native_live_camera_input_provenance','reports/native-live-visual-fixtures-003/control-audit.json',lambda d:bound_audit(d,ROOT/'reports/native-live-visual-fixtures-003','control-auditor',control_sources,statuses=('passed','invalid_science'))
         and d.get('controller')=='cosmos' and d.get('operation_integrity_passed') is True,
         'Actual native checkpoint, per-world image revisions/physics steps, PNG bytes and returned actions match the owned model service. This gate does not claim useful visual recovery or scientific success.')
placement_visual_folder=ROOT/'reports/native-placement-visual-001'
placement_visual_sources={name:ROOT/'labenv'/name for name in ('native_placement_model_audit.py','native_session_audit.py','native_control_audit.py','native_numeric_audit.py',
    'native_experiment_audit.py','native_scientific_plan.py','native_specimens.py','native_recorded_audit.py','native_placement.py','native_placement_audit.py',
    'native_agent.py','native_visual_agent.py','native_placement_agent.py','model_choice.py')}
placement_visual_sources['recorded_materials.py']=ROOT/'scripts/recorded_materials.py'
def placement_visual_bound(d):
 return (bound_audit(d,placement_visual_folder,'visual-auditor',placement_visual_sources,statuses=('passed','invalid_science','qualified_with_truncations'))
         and d.get('execution_integrity_passed') is True and d.get('controller')=='native_placement_visual' and d.get('full_mobile_stage') is True)
artifact('native_visual_regrasp_execution_provenance','reports/native-placement-visual-001/visual-audit.json',placement_visual_bound,
         'Actual cached Cosmos, native own-world camera bytes, uniform public observation projection and exact unmasked selected commands. Integrity is distinct from task completion and visual benefit.')
artifact('native_visual_useful_physical_recovery','reports/native-placement-visual-001/visual-audit.json',
         lambda d:placement_visual_bound(d) and d.get('useful_recovery_executed') is True,
         'At least one deliberately misplaced mobile specimen must be actually regrasped by model choice, freshly measured and validly archived. Bounded development-case recovery, not a causal visual-benefit comparison or reliable success on both worlds.')
for device in ('cpu','gpu'):
 artifact('nonlinear_numerical_'+device,'reports/hyperelastic-'+device+'-001/qualification.json',lambda d:d['status']=='passed' and len(d.get('checks',[]))==43 and all(c['passed'] for c in d['checks']),'Reduced uniaxial neo-Hookean constitutive solve: independent roots, work integral, force/volume balance and domain tests; not 3D deformable contact or empirical validation')
def nonlinear_coupling(d):
 run=ROOT/'reports/native-labs-hyperelastic-001'
 return (d.get('status')=='passed' and len(d.get('checks',[]))==17 and all(c['passed'] for c in d['checks'])
         and d.get('qualification_sha256')==hashlib.sha256((run/'qualification.json').read_bytes()).hexdigest()
         and d.get('audit_source_sha256')==hashlib.sha256((ROOT/'scripts/audit_native_process.py').read_bytes()).hexdigest())
artifact('nonlinear_native_instrument_coupling','reports/native-labs-hyperelastic-001/coupling-audit.json',nonlinear_coupling,'Four contact-loaded fixtures and nonlinear GPU microbatches with independent constitutive checks; not robot-delivered nonlinear workflow or deformable contact')
for split in ('validation','test'):
 artifact('adaptive_sourced_materials_'+split,'reports/adaptive-materials-'+split+'-001/qualification.json',lambda d:d['status']=='completed' and d['budget']==6 and d['result']['experiments_used']==6 and d['result']['operational_completions']==6 and d['result']['analysis_correct'] and d['result']['best_tested_selected'],'Budgeted GP-UCB reference selection through completed public measurement retrievals; recorded-data contract execution, not native physics or LLM acquisition')
adaptive_sources={'audit_adaptive_materials.py':ROOT/'scripts/audit_adaptive_materials.py',
                  'native_control_audit.py':ROOT/'labenv/native_control_audit.py','recorded_materials.py':ROOT/'scripts/recorded_materials.py'}
artifact('adaptive_physical_materials_test','reports/adaptive-materials-physics-test-001/campaign-audit.json',
         lambda d:bound_audit(d,ROOT/'reports/adaptive-materials-physics-test-001','campaign-auditor',adaptive_sources)
             and len(d.get('checks',[]))==42,
         'Six public-only GP-UCB selections from twelve published candidates, actual fixed-cell handling and force weighing, retrieved published compression curves and measured-score recommendation. Not native mobile acquisition, a learned scientist, fracture simulation or a discovery claim.')
scientist_sources={name:ROOT/'labenv'/name for name in ('materials_scientist_audit.py','materials_acquisition.py','materials_campaign.py','native_control_audit.py')}
scientist_sources['audit_materials_scientist.py']=ROOT/'scripts/audit_materials_scientist.py'
artifact('model_selected_physical_materials','reports/materials-scientist-physical-001/scientist-audit.json',
         lambda d:bound_audit(d,ROOT/'reports/materials-scientist-physical-001','scientist-auditor',scientist_sources),
         'Real checkpoint selects unconsumed specimens using only public geometry, prior retrieved scores and declared GP estimates; reference skills execute fixed-cell physics and analysis. Audits exact choices and calls, not explanation correctness, acquisition benefit, calibrated uncertainty or native mobile discovery.')
def materials_operator(d):
 return (d.get('status')=='passed' and len(d.get('checks',[]))==9 and all(c['passed'] for c in d['checks'])
         and d.get('source_sha256',{}).get('labenv/native_supervisor.py')==hashlib.sha256((ROOT/'labenv/native_supervisor.py').read_bytes()).hexdigest()
         and bool(d.get('input_sha256')) and all((ROOT/name).resolve().is_relative_to(ROOT)
             and hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in d['input_sha256'].items())
         and all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in d.get('browser_review_sources_sha256',{}).items()))
artifact('materials_browser_operator','reports/materials-operator-002/qualification.json',materials_operator,
         'Actual browser launch, observer restart, owned active stop and model/physics cleanup; completed campaign re-audited through the supervisor. The deliberately stopped job is interrupted evidence, not another completed scientific campaign.')
def native_scientific_campaign(d):
 if d.get('status')!='completed':return False
 run=ROOT/a.native_campaign
 audit=json.loads((run/'transfer-audit.json').read_text())
 sources={name:ROOT/'labenv'/name for name in ('native_experiment_audit.py','native_numeric_audit.py','native_scientific_plan.py','native_control_audit.py')}
 sources['audit_native_transfer.py']=ROOT/'scripts/audit_native_transfer.py'
 return (d.get('final_summary',{}).get('scientific_valid_worlds')==4
         and d['final_summary'].get('operations_completed') is True and d.get('owned_model_shutdowns')
         and all(s.get('stopped') is True for s in d['owned_model_shutdowns'])
         and audit.get('scientific_valid_worlds')==4 and bound_audit(audit,run,'transfer-auditor',sources))
artifact('native_model_scientific_plan_transfer',a.native_campaign+'/campaign.json',native_scientific_campaign,'Supplied proposal physically rehearsed; real model chooses its final plan from public observations; separate four-world mobile execution on frozen fixture variations. All four must be scientifically valid. Not an agent-chosen initial proposal or comparative benefit claim')
plan_campaign_sources={name:ROOT/'labenv'/name for name in ('native_plan_campaign_audit.py','native_campaign_audit.py','native_control_audit.py','native_session_audit.py','native_scientific_plan.py','native_numeric_audit.py','native_experiment_audit.py','native_specimens.py','native_recorded_audit.py','native_placement.py','native_placement_audit.py')}
plan_campaign_sources['plan_native_experiment.py']=ROOT/'scripts/plan_native_experiment.py'
plan_campaign_sources['recorded_materials.py']=ROOT/'scripts/recorded_materials.py'
artifact('native_model_initial_plan_and_optional_rehearsal','reports/native-plan-campaign-001/campaign-audit.json',
         lambda d:bound_audit(d,ROOT/'reports/native-plan-campaign-001','campaign-auditor',plan_campaign_sources,statuses=('passed','qualified_with_truncations','invalid_science')) and d.get('initial_proposal_model_authored') is True,
         'Pinned local checkpoint authors initial plan and chooses whether to rehearse; exact commands execute through refusal-aware sessions in frozen separate mobile cases. This gate permits declining rehearsal, invalid conclusions and truncation; branch use and scientific validity reported separately.')
native_material_sources={name:ROOT/'labenv'/name for name in ('native_material_campaign_audit.py','native_material_catalog.py','native_session_audit.py','native_recorded_audit.py','native_specimens.py','native_scientific_plan.py','native_control_audit.py','native_numeric_audit.py','materials_acquisition.py','model_choice.py','native_placement.py','native_placement_audit.py')}
native_material_sources['recorded_materials.py']=ROOT/'scripts/recorded_materials.py'
artifact('native_local_model_adaptive_materials','reports/'+a.native_materials_campaign+'/campaign-audit.json',
         lambda d:bound_audit(d,ROOT/'reports'/a.native_materials_campaign,'campaign-auditor',native_material_sources) and d.get('complete_mobile_campaign') is True and d.get('scientific_valid_trials')==6 and d.get('scientific_invalid_trials')==d.get('scientific_unscored_trials')==0,
         'Six local-model selections among twelve published candidates, three native two-world complete mobile batches, actual source-matched body masses/inertias, force weighing and completed record retrievals. Reference handling, recovery and submission. Not simulated fracture, a discovery or an acquisition-benefit comparison.')
artifact('physical_facility_external_control','reports/physical-api-001/qualification.json',lambda d:d['status']=='passed' and d['facility_scheduler']['success'] and bool(d.get('control_interface')),'Separate HTTP reference client controls actual robot and instrument jobs; not an LLM performance claim')
def current_facility_audit(d):
 return (d['status']=='passed' and len(d['checks'])>=20 and all(c['passed'] for c in d['checks'])
         and d['audit_source_sha256']==hashlib.sha256((ROOT/'scripts/audit_physical_integration.py').read_bytes()).hexdigest()
         and bool(d['input_sha256']) and all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in d['input_sha256'].items()))
artifact('physical_facility_consistency','reports/physical-facility-integration-001/qualification.json',current_facility_audit,'Twenty integration checks with current evidence and audit-source hashes')
def current_stretch_audit(d):
 return (d['status']=='passed' and len(d['checks'])==5 and all(c['status']=='passed' for c in d['checks'])
         and d['audit_source_sha256']==hashlib.sha256((ROOT/'scripts/audit_stretch_closure.py').read_bytes()).hexdigest()
         and bool(d['input_sha256']) and all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in d['input_sha256'].items()))
artifact('scientific_recovery_stretch_closure',a.stretch_audit,current_stretch_audit,'Five bounded gates: mobile diagnosis/reweigh, parallel recovery, independent API controllers, fresh simulated biology preparations and native camera-conditioned recovery; no generality claim')
checks.append(dict(name='external_reproduction',status='pending',scope='Actual execution on a second compatible machine; local replay does not satisfy this gate'))
r=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status='ready' if all(c['status']=='passed' for c in checks) else 'open_gates',checks=checks,
       definition='Named bounded integration gates, not completion of all ten project workstreams or an assertion every agent succeeds. Broader requirements remain in docs/expansion-status.md. No presentation media are generated.')
r['core_reference_and_nominal_agent_passed']=all(c['status']=='passed' for c in checks if c['name'] in ('full_cell_engineering_recovery','full_cell_real_llm_success'))
r['all_local_integration_gates_passed']=all(c['status']=='passed' for c in checks if c['name']!='external_reproduction')
r['acceptance_scope']='local' if a.local else 'including_external_reproduction'
if a.local and r['all_local_integration_gates_passed']:r['status']='ready_local'
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+'\n')
for c in checks:print(c['status'].upper(),c['name'])
if a.strict and not (r['all_local_integration_gates_passed'] if a.local else r['status']=='ready'):raise SystemExit(1)
