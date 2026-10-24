"""Independent retained HTTP/source/raw projection review; no HTTP or SDK calls."""
from datetime import datetime, timezone
from io import BytesIO
import hashlib
import json
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
BASE='reports/contact-cycle-observer-http-003'
SERVICE='reports/contact-cycle-observer-service-003'
OWNER='reports/development-owned-qualification-148'
inputs={};checks=[]
def pin(name,digest=None):
    p=Path(name);p=p if p.is_absolute() else ROOT/p
    raw=p.read_bytes();actual=hashlib.sha256(raw).hexdigest()
    assert digest is None or actual==digest,str(p)
    key=str(p.relative_to(ROOT));assert key not in inputs or inputs[key]==actual,key
    inputs[key]=actual;return raw
def read(name,digest=None):return json.loads(pin(name,digest))
def check(name,value):checks.append(dict(name=name,passed=bool(value)));assert value,name

approval_path='reports/contact-cycle-observer-v4-root-service-admission-001/approval.json'
approval=read(approval_path,'07e23e1362d7996f08dbbd7536a23d4c51c2de2f07327024cd1f2ea02e35b82f')
check('distinct_prior_root148_approval_exact_scope',approval['status']=='authorized_once_owner148_service003_port8812'
    and approval['owner']==OWNER and approval['service']==SERVICE and approval['port']==8812
    and approval['no_existing_service_changes'] is True
    and approval['SDK_calls_authorized']==approval['model_calls_authorized']==0)
for field in ('preparation_sha256','source_sha256','gate_sha256'):
    for name,digest in approval[field].items():pin(name,digest)
check('exact4_preparation11_source9_gate_memberships',len(approval['preparation_sha256'])==4
    and len(approval['source_sha256'])==11 and len(approval['gate_sha256'])==9)
preparation=read('reports/contact-cycle-observer-v4-service-preparation-independent-review-001/review.json')
check('prior_independent_preparation14checks_bound',preparation['status']=='passed'
    and preparation['preparation_sha256']==approval['preparation_sha256']
    and preparation['check_count']==14 and all(c['passed'] for c in preparation['checks']))
launch=read(OWNER+'/launch.json');life=read(OWNER+'/command/owner.json')
admission=read(OWNER+'/admission.json',launch['admission_sha256'])
check('actual148_launch_after_separate_root_serviceGO',datetime.fromisoformat(approval['utc'])
    <=datetime.fromisoformat(launch['created_utc'])<=datetime.fromisoformat(life['started_utc'])
    and admission['root_service_approval']==approval_path
    and admission['root_service_approval_sha256']==inputs[approval_path])
service=read(SERVICE+'/service.json')
check('read_only_actual_service003_zero_instrument_calls',service['status']=='bound' and service['port']==8812
    and service['read_only'] is True and service['SDK_steps']==service['model_calls']==0
    and service['renderer']=='preserved-refusal-provenance-recorded-contact-cycles-4')
for name,digest in service['source_sha256'].items():pin(name,digest);pin(SERVICE+'/sources/'+name,digest)
check('all11_current_and_frozen_child_source_catalog_bytes_exact',len(service['source_sha256'])==11)
http=read(BASE+'/assessment.json')
check('actual_HTTP0032597checks_all_pass_no_recalculation',http['status']=='passed_actual_recorded_CPU_HTTP'
    and http['error'] is None and http['check_count']==len(http['checks'])==2597
    and all(c['passed'] is True for c in http['checks'])
    and http['SDK_steps']==http['model_calls']==0 and http['independent_numerical_recalculation_by_checker'] is False)
for name,digest in http['input_sha256'].items():pin(name,digest)
catalog_raw=pin(BASE+'/actual-catalog.json',service['catalog_projection_sha256'])
catalog=json.loads(catalog_raw)
check('HTTP_public_projection_exact_current_service_epoch',catalog['input_sha256']==service['evidence_input_sha256'])
for name,digest in catalog['input_sha256'].items():pin(name,digest)
disclosure=catalog['assessment'];v5=read(disclosure['path'],disclosure['sha256'])
check('qualified_schema5_posthoc_scope_both_prior_refusals_visible',v5['schema_version']=='native-contact-short-cycle-independent-audit-5'
    and disclosure['status']==v5['status']=='qualified_bounded_cpu_short_cycle'
    and disclosure['bounded_cpu_numerical_qualified'] is v5['bounded_cpu_short_cycle_numerical_qualified'] is True
    and all(disclosure[k] is True for k in ('posthoc_operational_audit','original_refusal_preserved',
        'prior_operational_refusal_preserved','numerical_method_and_limits_unchanged'))
    and disclosure['original_assessment_status']==disclosure['prior_operational_assessment_status']=='not_qualified'
    and disclosure['prior_operational_assessment_sha256'] in disclosure['operational_audit_scope'])
for prefix in ('original','prior_operational'):
    old=read(disclosure[prefix+'_assessment_path'],disclosure[prefix+'_assessment_sha256'])
    check(prefix+'_refusal_bound_to_same145_campaign',old['status']=='not_qualified'
        and old['force_acquisition_qualified'] is old['bounded_cpu_short_cycle_numerical_qualified'] is False
        and old['input_sha256'][catalog['campaign']+'/qualification.json']==catalog['input_sha256'][catalog['campaign']+'/qualification.json'])
profiles=[f'substeps-{s}-iterations-{i}' for s,i in ((64,96),(64,192),(128,96),(128,192))]
check('exact4_case_order_and2160_recorded_steps',[c['id'] for c in catalog['cases']]==profiles
    and sum(c['recorded_steps'] for c in catalog['cases'])==2160)
total_rows=total_frames=0
for item in catalog['cases']:
    label=item['id'];case=read(BASE+'/'+label+'.json',item['sha256'])
    q=read(case['original_case_path'],case['original_case_sha256']);cfg=q['profile']
    model_path=catalog['campaign']+'/'+label+'/'+q['actual_model_artifact']['path']
    with np.load(BytesIO(pin(model_path,q['actual_model_artifact']['sha256'])),allow_pickle=False) as arrays:
        mass=float(arrays['particle_mass'].astype(float).sum()*1000)
        check(label+'_raw8g_and_rest_geometry_exact',case['actual_mass_g']==item['actual_mass_g']==mass
            and abs(mass/8.-1.)<1e-5 and case['rest_positions_m']==arrays['rest_positions_m'].tolist())
    check(label+'_all_curves_and97_exact_selected_frames',len(case['curve'])==cfg['steps']
        and len(case['frames'])==97 and [f['step'] for f in case['frames']]
        ==np.linspace(0,cfg['steps']-1,97,dtype=int).tolist())
    for step,(curve,row) in enumerate(zip(case['curve'],q['steps'],strict=True)):
        assert curve['step']==row['step']==step and curve['time_s']==row['acquisition_time_s']
        assert abs(curve['time_s']-(step+1)*cfg['dt_s'])<1e-12
        assert curve['phase']==row['phase'] and curve['force_N']==row['public_wrench'][1][2]
        assert curve['energy_J']==row['elastic_J'] and curve['work_J']==row['work_trapezoid_J']
        total_rows+=1
    for frame in case['frames']:
        with np.load(BytesIO(pin(frame['raw_path'],frame['raw_sha256'])),allow_pickle=False) as arrays:
            assert frame['positions_m']==arrays['output_q_m'].tolist()
            assert frame['body_positions_m']==arrays['output_body_q'][:,:3].tolist()
            assert frame['force_N']==float(arrays['public_wrench'][1][2])
            assert frame['time_s']==case['curve'][frame['step']]['time_s']
        total_frames+=1
    check(label+'_every_clock_producer_scalar_and_raw_node_platen_force_exact',True)
check('independently_compared2160_rows388_frames_without_solver',total_rows==2160 and total_frames==388)
host=read(OUT/'actual-host.json')
check('fresh_genuine_host_two_live_readonly_generations',host['observer_pid']>1
    and host['observer_raw_stat'].startswith(str(host['observer_pid'])+' ')
    and len(host['live_readonly_service_generations'])==2)
job=launch['jobs'][0];top,child=host['live_readonly_service_generations']
check('exact148_live_identity_commands_parent_runtime',top['pid']==job['pid']==3114428
    and top['start_ticks']==job['start_ticks'] and top['argv']==job['command']
    and child['pid']==life['owned_pid']==3114429 and child['start_ticks']==life['owned_start_ticks']
    and child['argv']==life['command'] and life['coordinator_pid']==top['pid']
    and int(child['raw_stat_after'].rsplit(')',1)[1].split()[1])==top['pid']
    and life['status']=='running')
env=read(OWNER+'/actual-environment.json')
for role in host['live_readonly_service_generations']:
    check(role['role']+'_genuine_CPU_environment_and_interpreter',role['environment']==env
        and role['executable_sha256']=='87835382d3750b86dd9a014e527e0d1720875934b21053447e0fe0602d383d82')
    maps=pin(role['maps_path'],role['maps_sha256']).decode()
    check(role['role']+'_no_SDK_GPU_or_model_mappings',not any(x in maps for x in ('/newton/','/warp/','libcuda','/torch/')))
    if role is child:check('actual_child_CPU_numpy_mapping',str(ROOT/'vendor/IsaacLab/.venv/lib/python3.12/site-packages/numpy') in maps)
check('six_old_physics_generations_inactive_distinct_from_two_live_services',len(host['completed_physics_generations'])==6
    and all(r['original_generation_active'] is False for r in host['completed_physics_generations'])
    and not {r['pid'] for r in host['completed_physics_generations']}&{top['pid'],child['pid']})
check('scope_remains_human_CPU_replay_not_empirical_GPU_or_agent_success',
    'Synthetic' in catalog['scope'] and 'no GPU, empirical, full-room or agent-success claim' in catalog['scope']
    and all(http[k] is False for k in ('empirical_qualification','GPU_qualification','full_room_qualification','agent_success_qualification')))
for name,digest in list(inputs.items()):pin(name,digest)
check('all_retained_service_HTTP_raw_source_and_approval_inputs_unchanged',True)
pin(__file__);pin(OUT/'observe-host.py')
result=dict(status='passed',schema_version='contact-cycle-observer-v4-independent-service-review-1',
    reviewed_utc=datetime.now(timezone.utc).isoformat(),checks=checks,check_count=len(checks),input_sha256=inputs,
    actual_HTTP_check_count=2597,independently_compared_curves=total_rows,independently_compared_frames=total_frames,
    live_readonly_service_generations=2,inactive_prior_physics_generations=6,
    HTTP_requests_by_reviewer=0,SDK_calls=0,model_calls=0,physical_calls=0,V5_or_V3_replays=0,
    actual_readonly_service_verified=True,empirical_qualification=False,GPU_qualification=False,
    full_room_qualification=False,agent_success_qualification=False,
    scope='Independent retained HTTP/source/input/provenance/raw projection validation plus fresh genuine host observation. New two-role human-only service is separate from completed six-role145 physics; bounded numerical qualification comes only from exact V5. No HTTP/solver/model calls or owner/service changes by reviewer.')
with (OUT/'review.json').open('x') as stream:stream.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(json.dumps(dict(status='passed',checks=len(checks),curves=total_rows,frames=total_frames,inputs=len(inputs))))
