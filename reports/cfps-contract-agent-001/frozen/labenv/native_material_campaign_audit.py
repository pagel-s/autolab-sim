"""Audit native adaptive campaigns without granting acquisition private outcomes.

Recomputes per-world custody/source/mass evidence, batched causal contexts,
actual local replies and costs, and a separately scored recommendation.
"""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from .native_control_audit import contains_private_fields,source_snapshots_intact
from .native_material_catalog import NativeMaterialCatalog
from .native_session_audit import audit_run
from .materials_acquisition import propose
from .model_choice import parse_model_choice


def audit_campaign(folder):
    folder=Path(folder).resolve();checks=[];files=set();counts=dict(scientific_valid_trials=0,scientific_invalid_trials=0,scientific_unscored_trials=0)
    def read(name,lines=False):
        file=folder/name;files.add(file);raw=file.read_text()
        return [json.loads(s) for s in raw.splitlines() if s.strip()] if lines else json.loads(raw)
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    def snapshots(base,manifest):
        files.update(folder/base/name for name in manifest)
        return source_snapshots_intact(folder/base,manifest)
    try:
        root=read('qualification.json');catalog=NativeMaterialCatalog(root['split'],root['seed'],root['candidate_count'])
        check('completed_campaign_and_executed_sources',root.get('status')=='completed' and snapshots(Path('.'),root['source_sha256']))
        check('frozen_public_and_private_catalog',read('catalog-private.json')==catalog.rows and read('catalog-public.json')==catalog.public())
        budget=root['budget'];decisions=root['decisions'];trials=root['completed_trials'];batches=root['batches']
        check('budget_and_actual_trial_count',len(decisions)==len(trials)==budget and len({d['candidate'] for d in decisions})==budget and len(batches)==math.ceil(budget/root['batch_size']))
        scientist=read('scientist.json') if root['acquisition']=='model' else None
        check('controller_role_explicit',root.get('local_models_only') is True and root.get('roles')==('Model' if root['acquisition']=='model' else 'GP-UCB reference')+' chooses specimens; public-sensor reference policy operates equipment and performs analysis/submission.')
        if scientist:check('actual_scientist_decision_count',len(scientist['decisions'])==budget)
        consumed=set();scores={};position=0;mobile=root.get('stage')=='workflow';all_calls=[]
        for batch_index,batch in enumerate(batches):
            name=f'batch-{batch_index:03d}';prefix=Path('batches')/name;pending=[];batch_rows=[]
            check(name+'_ordered_completed_phase',batch.get('name')==name and batch.get('index')==batch_index and batch.get('status')=='completed')
            width=min(root['batch_size'],budget-position)
            for _ in range(width):
                decision=decisions[position];public=catalog.public(consumed);remaining=budget-position
                check(f'decision_{position}_batch_budget',decision.get('batch')==batch_index and decision.get('experiments_remaining')==remaining and decision.get('pending_candidates')==pending and decision['candidate'] not in consumed|set(pending))
                if scientist:
                    row=scientist['decisions'][position];context=row['public_context'];reference=propose(public,scores)
                    fields={'goal','remaining_experiment_budget','public_geometry_units','candidates','completed_retrieved_scores_J_per_kg','predictions','prediction_method','model_scope','resource_scope','source_scope','previous_decisions','choices'}
                    if pending:fields|={'pending_selected_candidates','batch_scope'}
                    history=[dict(candidate=r.get('candidate'),rationale=r.get('rationale')) for r in scientist['decisions'][:position]]
                    check(f'decision_{position}_strict_public_context_and_actual_history',set(context)==fields and context['previous_decisions']==history and context['public_geometry_units']==dict(n='dimensionless',theta='degrees',r='mm',t='mm'))
                    menu=sorted(c['id'] for c in public if not c['tested'] and c['id'] not in pending and c['id'] not in scores)
                    offset=position%len(menu);menu=menu[offset:]+menu[:offset]
                    check(f'decision_{position}_only_past_completed_measurements',context['candidates']==public and context['completed_retrieved_scores_J_per_kg']==scores and context['remaining_experiment_budget']==remaining and context.get('pending_selected_candidates',[])==pending and not contains_private_fields(context))
                    check(f'decision_{position}_public_gp_and_all_available_choices',context['predictions']==reference['predictions'] and context['prediction_method']==reference['method'] and context['choices']=={str(k):v for k,v in enumerate(menu)} and decision['observations_used']==len(scores) and decision['predictions']==reference['predictions'])
                    calls=row['calls'];raw=parse_model_choice(calls[-1]['inference']['text'],range(len(menu)))
                    check(f'decision_{position}_real_choice_not_replaced',len(calls)==2 and row['status']=='selected' and set(raw)=={'choice'} and row['candidate']==menu[raw['choice']]==decision['candidate'] and row['rationale']==calls[0]['inference']['text']==decision['rationale'])
                    check(f'decision_{position}_actual_public_prompts_and_grammar',all(json.loads(c['messages'][1]['content'])==context for c in calls) and calls[-1]['messages'][-2]==dict(role='assistant',content=row['rationale']) and calls[-1]['settings']['allowed_outputs']==[json.dumps(dict(choice=k)) for k in range(len(menu))])
                    batch_rows.extend(calls);all_calls.extend(calls)
                else:
                    available=[dict(c,tested=c['tested'] or c['id'] in pending) for c in public]
                    check(f'decision_{position}_public_reference_selection',decision['candidate']==propose(available,scores)['candidate'])
                pending.append(decision['candidate']);position+=1
            check(name+'_exact_selected_batch',batch.get('candidates')==pending)
            physical_audit=audit_run(folder/prefix)
            for entry in physical_audit['checks']:check(name+'_'+entry['name'],entry['passed'])
            files.update(folder/prefix/file for file in physical_audit['input_sha256'])
            for key in counts:counts[key]+=physical_audit[key.replace('_trials','_episodes')]
            physical=read(str(prefix/'session/physical/qualification.json'));owner=read(str(prefix/'qualification.json'))
            mobile=mobile and physical.get('requested_stage')=='workflow'
            check(name+'_specimens_have_selected_source_mass_and_identity',physical.get('specimens')==catalog.specimens(pending))
            controllers={r['world']:r for r in owner['controllers']}
            for world,candidate in enumerate(pending):
                trial=trials[position-width+world];trace=read(str(prefix/f'session/client-world-{world}.json'))
                action_rows=[e for e in trace['events'] if e.get('kind')=='action'];public=action_rows[-1]['next_observation']
                check(name+f'_world_{world}_public_retrieval_is_actual_client_output',controllers[world].get('public_observation')==public and trial['candidate']==candidate and trial['batch']==batch_index and trial['world']==world)
                if public['status'] in ('archived','science_completed'):
                    state=next(r for r in public['observations'] if r['type']=='instrument_state')
                    mass=next(r['mass_kg'] for r in reversed(public['observations']) if r['type']=='balance');assay=next(r for r in reversed(public['observations']) if r['type']=='assay')
                    check(name+f'_world_{world}_score_uses_actual_contact_mass',state['mass_current'] and state['assay_current'] and trial.get('success') is True and trial['mass_kg']==mass and trial['author_reported_energy_J']==assay['energy_J'] and trial['score_J_per_kg']==assay['energy_J']/mass and trial['recorded_measurement']==assay['recorded_measurement'])
                    scores[candidate]=assay['energy_J']/mass
                else:check(name+f'_world_{world}_failed_trial_has_no_phantom_measurement',trial.get('success') is False and 'score_J_per_kg' not in trial)
                consumed.add(candidate)
            if scientist:
                service=Path('models')/name/'service';runtime=read(str(service/'runtime.json'));owner=read(str(Path('models')/name/'owner.json'));served=read(str(service/'calls.jsonl'),lines=True)
                check(name+'_owned_pinned_local_model_stopped',runtime.get('model')==owner.get('model')==root['model'] and runtime.get('revision')==owner.get('revision')==root['model_revision'] and str(runtime.get('path','')).endswith('/snapshots/'+root['model_revision']) and runtime.get('status')=='stopped' and runtime.get('allocated_bytes',0)>0 and runtime.get('gpu_lease',{}).get('inherited') is True and owner.get('shutdown',{}).get('stopped') is True)
                check(name+'_model_executed_sources',snapshots(service,{'source.py':runtime['source_sha256'],'gpu_lease.py':runtime['gpu_lease_source_sha256'],'choice_reasoning.py':runtime['reasoning_helper_sha256']}))
                actual=Counter((r['response'],r['usage'].get('prompt_tokens'),r['usage'].get('completion_tokens')) for r in served)
                expected=Counter((r['inference']['text'],r['inference'].get('input_tokens'),r['inference'].get('output_tokens')) for r in batch_rows)
                check(name+'_actual_service_replies_and_costs',bool(served) and actual==expected and runtime.get('calls')==len(served))
        check('released_scores_are_only_completed_public_retrievals',root['released_scores']==scores)
        result=root['result'];best=max(scores,key=scores.get)
        regret=max(0.,1-catalog.truth_score(best)/max(catalog.truth_score(k) for k in catalog.rows))
        check('reference_recommendation_and_independent_regret',result['candidate']==best and result['score_J_per_kg']==scores[best] and result['experiments_used']==budget and result['operational_completions']==len(scores) and result['relative_simple_regret']==regret and result['selected_best_tested_by_source_truth']==(catalog.truth_score(best)==max(catalog.truth_score(k) for k in scores)))
        if scientist:
            costs=scientist['costs'];check('actual_total_inference_token_costs',costs['calls']==len(all_calls) and all(costs[k]==sum(c['inference'][k] for c in all_calls) for k in ('input_tokens','output_tokens')))
    except (OSError,ValueError,KeyError,TypeError,IndexError,ZeroDivisionError) as exc:
        check('readable_complete_evidence',False);error=repr(exc);mobile=False
    else:error=None
    integrity=all(c['passed'] for c in checks)
    return dict(status='failed' if not integrity else 'qualified_with_truncations' if counts['scientific_unscored_trials'] else 'invalid_science' if counts['scientific_invalid_trials'] else 'passed',execution_integrity_passed=integrity,
        complete_mobile_campaign=mobile and integrity,**counts,checks=checks,error=error,scope=__doc__,
        input_sha256={str(p.relative_to(folder)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files) if p.is_file()})


def write_audit(folder):
    folder=Path(folder).resolve();result=audit_campaign(folder);root=Path(__file__).resolve().parents[1]
    names=('native_material_campaign_audit.py','native_material_catalog.py','native_session_audit.py','native_recorded_audit.py','native_specimens.py','native_scientific_plan.py','native_control_audit.py','native_numeric_audit.py','materials_acquisition.py','model_choice.py','native_placement.py','native_placement_audit.py')
    sources=[*(root/'labenv'/name for name in names),root/'scripts/recorded_materials.py']
    directory=folder/'campaign-auditor';directory.mkdir(exist_ok=True)
    result['audit_sources_sha256']={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources}
    for source in sources:
        file=directory/source.name;file.write_bytes(source.read_bytes());result['input_sha256'][str(file.relative_to(folder))]=hashlib.sha256(file.read_bytes()).hexdigest()
    (folder/'campaign-audit.json').write_text(json.dumps(result,indent=2)+'\n');return result
