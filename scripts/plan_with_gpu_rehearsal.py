"""Agent-chosen, physically executed diagnostic rehearsals before robot execution.

Run in its own process before the fixed-arm cell, so rehearsal physics cannot
modify final evaluation state. This probes balance-contact diagnostics, not a
whole-robot trajectory rollout. Public output has no evaluator force audits.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import time
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.run_events import publish_progress
from labenv.contact_replay import DIAGNOSTIC_TOOLS
from labenv.planning_controls import (PLANNING_CONDITIONS, MODEL_PLANNING_CONDITIONS, REHEARSAL_CONDITIONS,
                                      AGENT_REHEARSAL_CONDITIONS, ORACLE_REHEARSAL_PLAN, FIXED_BRIEFS, PUBLIC_LABELS)
from labenv.guards import GUARD_FORMAT, GuardError, parse_guards

p=argparse.ArgumentParser()
p.add_argument('--model-path')
p.add_argument('--model-endpoint')
p.add_argument('--remote-model')
p.add_argument('--remote-model-revision')
p.add_argument('--condition',choices=PLANNING_CONDITIONS,required=True)
p.add_argument('--output',type=Path,required=True)
p.add_argument('--max-calls',type=int,default=3)
p.add_argument('--temperature',type=float,default=0.,help='0 is greedy; sampled planning requires --sample-seed')
p.add_argument('--sample-seed',type=int)
a=p.parse_args()
if bool(a.model_path)==bool(a.model_endpoint):p.error('Select exactly one local model path or remote endpoint')
if a.model_endpoint and not (a.remote_model and a.remote_model_revision):p.error('Remote model and pinned revision required')
if not 1<=a.max_calls<=8:p.error('max-calls must be 1..8')
if a.temperature and a.sample_seed is None:p.error('--temperature requires --sample-seed')
a.output.mkdir(parents=True,exist_ok=True)
# The execution agent reads this record, so control arms carry blinded public labels.
public=dict(schema='autolab.public-planning.v1',domain='materials',condition=PUBLIC_LABELS.get(a.condition,a.condition),
            task='Compare two prepared specimens using measured mass and reported compression energy; protect the validity of the energy-per-mass conclusion.',
            evidence=[],execution_brief='',rehearsal_scope='Independent balance-support fixtures; no robot trajectories or final specimens',
            tool_semantics=DIAGNOSTIC_TOOLS)
report=dict(status='running',started_at_utc=datetime.now(timezone.utc).isoformat(),calls=[],
            condition=a.condition,call_cap=a.max_calls,output_token_cap=384,
            decoding=dict(temperature=a.temperature,sample_seed=a.sample_seed),
            brief_source='model' if a.condition in MODEL_PLANNING_CONDITIONS else ('fixed' if a.condition in FIXED_BRIEFS else 'none'),
            distribution='development-contact-v1',source_sha256={})
for file in [Path(__file__),ROOT/'labenv/gpu_rehearsal.py',ROOT/'labenv/local_model.py',ROOT/'labenv/remote_model.py',ROOT/'labenv/planning_controls.py']:
    report['source_sha256'][str(file.relative_to(ROOT))]=hashlib.sha256(file.read_bytes()).hexdigest()
app=None; rehearsal=None; started=time.monotonic()
try:
    if a.condition in FIXED_BRIEFS:
        public['execution_brief']=FIXED_BRIEFS[a.condition]
    elif a.condition!='direct':
        if a.condition in REHEARSAL_CONDITIONS:
            from isaacsim import SimulationApp
            from labenv.isaac_gpu import simulation_app_config
            app=SimulationApp(simulation_app_config({'headless':True}))
            from labenv.gpu_rehearsal import GPUContactRehearsal
            # Authored development distribution, fixed independently of evaluation.
            rehearsal=GPUContactRehearsal([dict(offset_m=o,mass_kg=.008,supported=s)
                                         for o in (-.002,.002) for s in (True,False)],max_batches=2)
        if a.condition=='oracle_rehearsal':
            command=dict(action='rehearse',plan=list(ORACLE_REHEARSAL_PLAN))
            publish_progress(a.output,phase='gpu_rehearsal',command=command,model_calls=0)
            public['evidence'].append(dict(request=command,result=rehearsal.run(command['plan'])))
        if a.model_endpoint:
            from labenv.remote_model import RemoteTextModel
            model=RemoteTextModel(a.model_endpoint,a.remote_model,temperature=a.temperature,seed=a.sample_seed)
            report['model_deployment']=dict(endpoint=a.model_endpoint,model=a.remote_model,revision=a.remote_model_revision)
        else:
            from labenv.local_model import LocalTextModel
            model=LocalTextModel(a.model_path,temperature=a.temperature,seed=a.sample_seed)
        if a.condition=='oracle_rehearsal':
            tool=('Harness-run rehearsal evidence from separate live GPU contact fixtures is in evidence; you cannot request further rehearsals. '
                  'Interpret what it shows and write the brief. ')
        elif rehearsal:
            tool='You may choose {"action":"rehearse","plan":[...]} where plan is an array of action NAME STRINGS (never objects), e.g. ["inspect_support","accept"]. Allowed strings: inspect_support, withdraw_support, reweigh, accept. This tests 1–4 diagnostic actions on separate live GPU contact fixtures, at most twice. Use this only if it answers a useful uncertainty. '
        else:tool='You can reason about the plan but have no simulation tool. '
        if a.condition=='rehearsal_guard':tool+=GUARD_FORMAT
        messages=[dict(role='system',content=(
            'Prepare a laboratory execution brief. Return one JSON object each turn. '
            'Use {"action":"finish","brief":"..."} when ready. '
            'Your brief is advice, not an executable controller; the execution agent chooses commands. '
            'Do not assume an observation proves more than it measures. '+tool)),
                  dict(role='user',content=json.dumps(public))]
        for turn in range(a.max_calls):
            publish_progress(a.output,phase='planning_inference',model_calls=turn)
            call=model.infer(messages,max_tokens=384);call['messages']=list(messages);report['calls'].append(call)
            messages.append(dict(role='assistant',content=call['text']))
            try:
                text=call['text'].strip()
                if text.startswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
                command=json.loads(text)
                if not isinstance(command,dict):raise ValueError('JSON object required')
                if command.get('action')=='finish' and isinstance(command.get('brief'),str):
                    if a.condition=='rehearsal_guard':
                        # Invalid guards are returned to the planner; the brief is kept only with valid guards.
                        public['execution_guards']=parse_guards(command.get('guards'))
                    public['execution_brief']=command['brief'][:8000];break
                if command.get('action')=='rehearse' and rehearsal and a.condition in AGENT_REHEARSAL_CONDITIONS:
                    publish_progress(a.output,phase='gpu_rehearsal',command=command,model_calls=turn+1)
                    result=rehearsal.run(command.get('plan'))
                    public['evidence'].append(dict(request=command,result=result))
                else:result={'rejected':'Select an available action.'}
            except GuardError as exc:
                result={'rejected':'Invalid guards: '+str(exc)}
            except (ValueError,TypeError,IndexError):
                result={'rejected':'Return one valid JSON action.'}
            messages.append(dict(role='user',content=json.dumps(result)))
    report.update(status='completed',brief_submitted=bool(public['execution_brief']),guards=public.get('execution_guards'),
                  rehearsal_batches=len(rehearsal.audit) if rehearsal else 0,
                  evaluator_only_audit=rehearsal.audit if rehearsal else [])
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    report.update(wall_seconds=time.monotonic()-started,finished_at_utc=datetime.now(timezone.utc).isoformat())
    (a.output/'public-planning.json').write_text(json.dumps(public,indent=2)+'\n')
    (a.output/'planning-evaluation.json').write_text(json.dumps(report,indent=2)+'\n')
    publish_progress(a.output,phase=report['status'],model_calls=len(report['calls']))
    print('PLANNING',a.output,report['status'],flush=True)
    if app:app.close()
