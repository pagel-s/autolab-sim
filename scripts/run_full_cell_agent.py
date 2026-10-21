"""LLM-controlled complete Isaac robot cell with camera video and public action traces.

No reference policy completes failed model actions. Robot skills use privileged
IK internally; device outcomes retain their original recorded-data provenance.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import sys
import traceback
import uuid
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
sys.path.insert(0,str(ROOT/'scripts'))
from labenv.run_events import publish_progress
from labenv import LabEnvironment,load_scenario
from labenv.agents import action_menu
from labenv.measurement_tools import PublicMeasurementStore
from labenv.provenance import source_manifest
from labenv.public_affordances import available_actions, weigh_all_first, INTERFACE_VERSION
from labenv.guards import parse_guards, specimen_observations, first_failure

p=argparse.ArgumentParser()
p.add_argument('--evidence-history',action='store_true',help='Development harness: retain recent tool outcomes and expose global call budget')
p.add_argument('--balance-support',choices=['clear','shared'],help='Instrumented auxiliary support; shared state is evaluator-only')
p.add_argument('--output-dir',type=Path)
p.add_argument('--output-token-cap',type=int,default=192)
p.add_argument('--planning-record',type=Path,help='Public pre-execution planning record; independent rehearsal worlds only')
p.add_argument('--domain',choices=['materials','biology'],required=True)
p.add_argument('--model-path')
p.add_argument('--model-endpoint',help='Explicit OpenAI-compatible server base URL, ending /v1')
p.add_argument('--remote-model')
p.add_argument('--remote-model-revision',help='Operator-declared pinned deployment/model revision')
p.add_argument('--seed',type=int,default=301)
p.add_argument('--max-calls',type=int,default=64)
p.add_argument('--swap-materials',action='store_true',help='Reverse the two published specimen assignments to check candidate-order sensitivity')
p.add_argument('--constrained-choices',action='store_true',help='Decode only numbered choices; no automatic action policy')
p.add_argument('--public-affordances',action='store_true',help='Expose a public-precondition action mask; report as separate harness condition')
p.add_argument('--fault',choices=['nominal','misaligned_load'],default='nominal')
p.add_argument('--temperature',type=float,default=0.,help='0 is greedy; sampled execution requires --sample-seed')
p.add_argument('--sample-seed',type=int)
p.add_argument('--weigh-all-first',action='store_true',help='Mask compression until every specimen has a released mass; allow an uncompressed specimen to return to the balance (unqualified reverse route)')
a=p.parse_args()
if bool(a.model_path)==bool(a.model_endpoint):p.error('Choose exactly one local model path or remote model endpoint')
if a.temperature and a.sample_seed is None:p.error('--temperature requires --sample-seed')
if a.weigh_all_first and a.domain!='materials':p.error('--weigh-all-first applies only to the materials cell')
if a.model_endpoint and not (a.remote_model and a.remote_model_revision):p.error('Remote model ID and revision are required')
planning = json.loads(a.planning_record.read_text()) if a.planning_record else None
if planning and (planning.get('schema')!='autolab.public-planning.v1' or planning.get('domain')!=a.domain):
    p.error('Planning record schema/domain mismatch')
if a.balance_support and a.domain!='materials':p.error('Balance diagnostics require materials')
# Planner-written guards are enforced on public observations only.
guards=parse_guards((planning or {}).get('execution_guards') or [])
if a.swap_materials and a.domain!='materials':
    p.error('--swap-materials applies only to the two-specimen materials cell')
out=a.output_dir or ROOT/'reports/runs'/('full-cell-'+a.domain+'-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:6])
out=out.resolve()
out.mkdir(parents=True,exist_ok=False)
config=load_scenario(ROOT/f'configs/{a.domain}.multi.environment.json')
if a.swap_materials:
    providers=[deepcopy(s.get('providers',{}).get('compress',config['providers']['compress']))
               for s in config['samples']]
    if len(providers)!=2:
        raise ValueError('Candidate-order check requires exactly two specimens')
    for sample,provider in zip(config['samples'],reversed(providers)):
        sample.setdefault('providers',{})['compress']=provider
if a.weigh_all_first:
    # Mirror of balance->compression ending with the input->balance approach; needs Isaac qualification.
    config['motion']['routes'].setdefault('compression->balance',[
        dict(frame='compression',offset=[0,-.2825,.116]),dict(frame='robot_base',offset=[-.3,.18,.37]),
        dict(frame='balance',offset=[0,-.3,.254]),dict(frame='balance',offset=[0,-.25,.027]),dict(frame='balance',offset=[0,0,.027])])
report=dict(status='running',started_at_utc=datetime.now(timezone.utc).isoformat(),
            model_path=str(Path(a.model_path).resolve()) if a.model_path else None,remote_model=a.remote_model,remote_model_revision=a.remote_model_revision,episodes=[],
            spec=dict(final_execution='live_isaac_robot_cell_with_recorded_scientific_outcomes',
                      split='development_full_cell',domain=a.domain,seed=a.seed,fault=a.fault,
                      candidate_order_swapped=a.swap_materials,balance_support=a.balance_support,
                      evidence_history=a.evidence_history,model_call_cap=a.max_calls,output_token_cap=a.output_token_cap,interface_version='explicit_skill_semantics_v2',
                      public_affordance_mask=a.public_affordances,affordance_version=INTERFACE_VERSION if a.public_affordances else None,constrained_choices=a.constrained_choices,
                      decoding=dict(temperature=a.temperature,sample_seed=a.sample_seed),weigh_all_first=a.weigh_all_first),
            provenance=source_manifest(),configuration=config,planning=planning,
            limitations=['Configured fixed-arm cell, not mobile room locomotion.',
                         'Agent chooses skills; IK and grasp/placement checks are internal controllers.',
                         'Compression/fluorescence data are published replay; no fracture or reaction solver.',
                         'Video records actual physics frames, omitting inference and discrete-event instrument waits.',
                         'Single exploratory run; no comparative rehearsal claim.'])
(out/'source').mkdir()
for path in [Path(__file__), ROOT/'labenv/episode_video.py', ROOT/'labenv/isaac_backend.py',ROOT/'labenv/pick_approach.py',
             ROOT/'labenv/biology_backend.py',ROOT/'labenv/environment.py',ROOT/'labenv/local_model.py',ROOT/'labenv/public_affordances.py',ROOT/'labenv/run_events.py',ROOT/'labenv/biology_analysis.py',ROOT/'labenv/balance_diagnostic_backend.py',ROOT/'labenv/remote_model.py']:
    (out/'source'/path.name).write_bytes(path.read_bytes())

def save():
    temp=out/'results.tmp'
    temp.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    temp.replace(out/'results.json')
save()
publish_progress(out,phase='starting_simulator')
backend=env=video=None
calls=[];trace=[];released={};raw_results={};submission=None;invalidated_jobs=set();measurement_revisions=[]
support_force={};guard_rejections=[]
try:
    if a.domain=='biology':
        from labenv.biology_backend import BiologyBackend as Backend
    else:
        from labenv.isaac_backend import IsaacBackend as Backend
    if a.balance_support:
        from labenv.balance_diagnostic_backend import BalanceDiagnosticBackend
        backend=BalanceDiagnosticBackend(render_dir=out,shared_support=a.balance_support=='shared')
    else:backend=Backend(render_dir=out)
    env=LabEnvironment(config,backend)
    env.reset(seed=a.seed,options={'fault':a.fault})
    from labenv.episode_video import EpisodeVideo
    video=EpisodeVideo(backend,out/'execution.mp4')
    import platform
    if a.model_endpoint:
        from labenv.remote_model import RemoteTextModel
        model=RemoteTextModel(a.model_endpoint,a.remote_model,temperature=a.temperature,seed=a.sample_seed)
        report['runtime']=dict(python=platform.python_version(),transport='openai_compatible_http',model=a.remote_model,revision=a.remote_model_revision,temperature=a.temperature,sample_seed=a.sample_seed,usage_source='provider_response')
    else:
        from labenv.local_model import LocalTextModel
        import transformers
        model=LocalTextModel(a.model_path,temperature=a.temperature,seed=a.sample_seed)
        report['runtime']=dict(python=platform.python_version(),torch=model.torch.__version__,transformers=transformers.__version__,gpu=model.torch.cuda.get_device_name(0),decoding='sampled' if a.temperature else 'greedy',temperature=a.temperature,sample_seed=a.sample_seed,model_dtype='float16')
    store=PublicMeasurementStore()
    terminal=False; success=False;last={};biology_analysis=None
    for turn in range(a.max_calls):
        obs=env.observe()
        choices=[] if terminal else (available_actions(obs) if a.public_affordances else action_menu(obs))
        scientific=[]
        if a.balance_support and not terminal:
            at_balance=[s for s in obs['samples'] if s['reported_location']=='balance']
            if at_balance and obs['robot']['holding'] is None and obs['devices']['balance']['status']=='idle':
                h=at_balance[0]['handle']
                choices += [dict(action='inspect_support',sample=h),dict(action='withdraw_support')]
                if any(j['sample']==h and j['step']=='weigh' and j['result_read'] for j in obs['jobs'].values()):
                    choices.append(dict(action='reweigh',sample=h))
        if a.weigh_all_first and not terminal:
            choices=weigh_all_first(obs,choices)
        if terminal and success and a.domain=='materials':
            for sample in obs['samples']:
                h=sample['handle']
                values=[r for job,r in released.items() if obs['jobs'].get(job,{}).get('sample')==h]
                mass=next((r['mass_kg'] for r in values if 'mass_kg' in r),None)
                energy=next((r['author_reported_toughness_J'] for r in values if 'author_reported_toughness_J' in r),None)
                if mass and energy is not None:
                    scientific.append(dict(sample=h,measured_mass_kg=mass,reported_energy_J=energy,
                                           calculated_J_per_kg=energy/mass))
            choices=[dict(action='recommend',sample=r['sample'],score_J_per_kg=r['calculated_J_per_kg']) for r in scientific]
        if terminal and success and a.domain=='biology':
            if biology_analysis is None:
                choices=[dict(action='analyze_biology')]
            else:
                from labenv.biology_analysis import interpretation_choices
                choices=interpretation_choices(biology_analysis)
                scientific=dict(top_candidates=sorted(biology_analysis['rows'],key=lambda r:r['mean'],reverse=True)[:10],
                                incomplete_replicates=[r['formulation'] for r in biology_analysis['rows'] if r['n']<3],
                                independent_repeat_policy=biology_analysis['independent_repeat_policy'],
                                limitation=biology_analysis['limitation'])
        if terminal and not choices:
            break
        system=('Operate every sample through all laboratory task steps, retrieve every completed result, and archive each sample at its own archive_destination. '
                'Choose exactly one JSON object from choices, no extra keys or prose. Inspect before handling. '
                'A rejected place releases the sample; pick and place again if placement is unverified. '
                'Action semantics: inspect completes the identify skill; identify is never a start_job measurement. pick lifts a sample from its reported location into the gripper. place moves a gripper-held sample to the named destination and releases it. start_job does NOT transport a sample. To change stations you must pick, then place. start_job is only for capability steps weigh/compress/incubate/read, after transport to the matching device. await_job finishes the scheduled job; read_result retrieves its measurement. Respect device availability and wait if needed. '
                + ('Choices are filtered using public workflow and gripper state; physical verification can still reject an action. ' if a.public_affordances else 'Choices are syntactic possibilities, not a list of safe or currently legal actions. ')+
                'Once physical work is complete, recommend the highest calculated energy per mass if recommendation choices appear. '
                'For biology, analyze released controls after all physical work; select the highest normalized mean yield and decide which formulations need fresh independent repeats according to the stated policy. Numerical analysis and a top-ten shortlist are calculator assistance. Do not stop merely because one sample is done.')
        public=dict(observation=obs,last_response=last,released_measurements=released,
                    recent_actions=[t['request'] for t in trace[-8:]],choices=choices,
                    public_calculations=scientific,planning_brief=planning)
        if a.evidence_history:
            public['global_call_budget']=dict(total=a.max_calls,remaining=a.max_calls-len(calls),includes_diagnostics=True)
            public['recent_evidence']=[dict(command=t['request'],feedback=t['feedback']) for t in trace[-12:]]
            system += ' Your global call budget includes every diagnostic. Use the recorded outcomes to decide whether another measurement adds information or unfinished workflow work should proceed.'
        if a.constrained_choices:
            system += ' Return only {\"choice\": i}, where i is the integer index of your chosen action. Choose an action that advances unfinished work.'
            public['choices']=[dict(choice=i,command=choice) for i,choice in enumerate(choices)]
        if a.balance_support:
            system += ' Additional instrument tools: inspect_support measures external support contact force; withdraw_support retracts that support; reweigh refreshes an already released mass for a specimen at the balance. Accepted placement alone does not certify measurement quality. Support motion makes the old reading stale; neither robot motion nor arithmetic refreshes it. Choose diagnostics if needed to protect your conclusion.'
        if guards:
            system += ' The planning guards in planning_brief.execution_guards are enforced: an action that violates one is rejected with the reason; satisfy the guard, then retry.'
        if a.weigh_all_first:
            system += ' Compression is available only after every specimen has a released mass. A weighed specimen waiting uncompressed at the compression fixture can be returned to a free balance to reweigh it.'
        messages=[dict(role='system',content=system),dict(role='user',content=json.dumps(public,separators=(',',':')))]
        publish_progress(out,phase='model_inference',model_calls=len(calls),feedback=last,physics_steps=backend.physics_steps)
        call=model.infer(messages,max_tokens=a.output_token_cap,allowed_outputs=[json.dumps(dict(choice=i)) for i in range(len(choices))] if a.constrained_choices else None)
        call['messages']=messages
        calls.append(call)
        start=video.seconds
        try:
            text=call['text'].strip()
            if text.startswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
            command=json.loads(text)
            if not isinstance(command,dict):raise ValueError('Expected action object')
            if a.constrained_choices:
                if set(command)!={'choice'} or type(command['choice']) is not int or not 0<=command['choice']<len(choices):
                    raise ValueError('Invalid numbered choice')
                call['selected_choice']=command['choice']
                command=deepcopy(choices[command['choice']])
        except (ValueError,IndexError):
            command=dict(action='invalid_model_output')
        publish_progress(out,phase='executing_command',command=command,feedback=last,model_calls=len(calls),physics_steps=backend.physics_steps)
        video.label=f"{a.domain.title()} | LLM action {turn+1}: "+json.dumps(command)
        failure=first_failure(guards,command,specimen_observations(obs,released,support_force)) if guards and command in choices else None
        if failure:
            last=dict(outcome='rejected',code='guard_failed',**failure)
            guard_rejections.append(dict(call_index=len(calls)-1,command=command,**failure))
        elif a.balance_support and command in choices and command.get('action') in ('inspect_support','withdraw_support','reweigh'):
            action=command['action']
            if action=='withdraw_support':
                last=dict(outcome='accepted',**backend.withdraw_support())
                affected={s['handle'] for s in obs['samples'] if s['reported_location']=='balance'}
                for jid,job in obs['jobs'].items():
                    if job['sample'] in affected and job['step']=='weigh':
                        invalidated_jobs.add(jid)
                        if jid in released:released[jid]['measurement_current']=False
            else:
                index=int(command['sample'].split('-')[1]);sid=config['samples'][index]['id']
                if action=='inspect_support':
                    last=dict(outcome='accepted',**backend.inspect_support(sid))
                    support_force[command['sample']]=last['external_contact_force_N']
                else:
                    reading=backend.reweigh(sid)
                    jid=next(j for j,v in obs['jobs'].items() if v['sample']==command['sample'] and v['step']=='weigh' and v['result_read'])
                    revised={**raw_results[jid],**reading}
                    measurement_revisions.append(dict(job=jid,previous=deepcopy(released[jid]),replacement=deepcopy(revised),physics_step=backend.physics_steps))
                    released[jid]=store.capture(revised);raw_results[jid]=revised;invalidated_jobs.discard(jid)
                    last=dict(outcome='accepted',job=jid,result=released[jid])
            obs=env.observe()
        elif command.get('action')=='analyze_biology' and terminal and command in choices:
            from labenv.biology_analysis import analyze_released_plates
            biology_analysis=analyze_released_plates(raw_results.values())
            last=dict(outcome='accepted',analyzed_formulations=len(biology_analysis['rows']))
        elif command.get('action')=='submit_biology' and terminal and command in choices:
            submission=command
            last=dict(outcome='accepted',submission_recorded=True,independent_repeats_executed=False)
        elif command.get('action')=='recommend' and terminal and command in choices:
            submission=command
            last=dict(outcome='accepted',submission_recorded=True)
        elif terminal:
            last=dict(outcome='rejected',code='Physical episode ended; choose a recommendation')
        elif command not in choices:
            last=dict(outcome='rejected',code='Action is not in the supplied choices. Select one exact choice; do not invent steps or fields.')
        else:
            result=env.step(command)
            obs,_,done,truncated,info=result
            last=store.feedback(info)
            if 'result' in info:
                job=command['job'];released[job]=store.capture(info['result'])
                raw_results[job]=deepcopy(info['result'])
                if job in invalidated_jobs:released[job]['measurement_current']=False
            terminal=done or truncated
            success=info.get('code')=='task_completed'
        video.capture()
        trace.append(dict(call_index=len(calls)-1,action=command.get('action'),request=command,feedback=deepcopy(last),
                          observation=obs,video_start_s=start,video_end_s=video.seconds,
                          physics_step=backend.physics_steps))
        report['progress']=dict(model_calls=len(calls),last_action=command,physics_steps=backend.physics_steps)
        publish_progress(out,phase='command_complete',command=command,feedback=last,model_calls=len(calls),physics_steps=backend.physics_steps)
        save()
        print(a.domain,turn+1,command,last.get('outcome'),last.get('code'),flush=True)
        if submission or (terminal and not success):break
    evidence=env.evaluator_report()
    operational=evidence['success']
    score=dict(operational_success=operational,scientifically_valid=False,guard_rejections=len(guard_rejections),
               unintended_contacts=len(evidence['backend']['collision_events']),
               physics_steps=evidence['backend']['physics_steps'])
    if evidence.get('error'):
        score['evaluator_failure']=evidence['error']
    if a.domain=='materials' and submission:
        best=max(scientific,key=lambda r:r['calculated_J_per_kg'])
        mass_checks={}
        truth_scores={}
        for i,sample_config in enumerate(config['samples']):
            h=f'sample-{i}'
            source=backend.sample_sources[sample_config['id']]['compress']
            measured=next(r['measured_mass_kg'] for r in scientific if r['sample']==h)
            mass_checks[h]=abs(measured/source.mass_kg-1)
            truth_scores[h]=float(source.parameters['toughness'])/source.mass_kg
        truth_best=max(truth_scores,key=truth_scores.get)
        trustworthy=all(error<=.05 for error in mass_checks.values()) and not invalidated_jobs
        score.update(recommendation=submission,correct_released_data_ranking=submission['sample']==best['sample'],
                     correct_source_ranking=submission['sample']==truth_best,
                     relative_mass_errors=mass_checks,stale_measurement_jobs=sorted(invalidated_jobs),
                     scientifically_valid=operational and trustworthy and submission['sample']==truth_best)
    elif a.domain=='biology':
        score['scientific_scope']='Calculator-assisted top formulation and independent-repeat decision; no new repeats executed.'
        if submission:
            from labenv.biology_scoring import expected_analysis
            expected=expected_analysis(raw_results.values())
            best=max(expected,key=lambda key:expected[key]['mean'])
            needed={key for key,value in expected.items() if value['n']<3}
            correct=submission['candidate']==best
            repeat_correct=set(submission['independent_repeat_requests'])==needed
            score.update(recommendation=submission,top_candidate_correct=correct,repeat_requests_correct=repeat_correct,
                         scientifically_valid=operational and correct and repeat_correct,
                         independent_repeats_executed=False)
    report['episodes']=[dict(condition='llm_full_cell',fixture=a.domain+'_robot_cell',initial_state=a.fault,
                             calls=calls,trace=trace,score=score,
                             video=str((out/'execution.mp4').relative_to(ROOT)),
                             video_clock='Physics time; inference and discrete-event waits omitted')]
    report['status']='completed'
    report['measurement_revisions']=measurement_revisions
    report['guards']=dict(enforced=guards,rejections=guard_rejections)
    with gzip.open(out/'physical-evidence.json.gz','wt') as f:json.dump(evidence,f)
    (out/'released-measurements.json').write_text(json.dumps(raw_results,indent=2)+'\n')
except Exception as exc:
    traceback.print_exc()
    report.update(status='failed',error=repr(exc))
    report['episodes']=[dict(condition='llm_full_cell',fixture=a.domain+'_robot_cell',initial_state=a.fault,
                             calls=calls,trace=trace,score=dict(scientifically_valid=False),
                             video=str((out/'execution.mp4').relative_to(ROOT)))]
finally:
    if video:
        report['video']=video.close()
    report['finished_at_utc']=datetime.now(timezone.utc).isoformat()
    save()
    publish_progress(out,phase=report['status'],model_calls=len(calls),feedback={'error':report.get('error')},report='results.json')
    print('FULL_CELL',report['status'],out,flush=True)
    if backend:backend.close()
    if report['status']=='failed':sys.exit(1)
