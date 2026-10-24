"""Qualify actual Gymnasium calls on pinned historical CFPS records.

Authored protocol fixtures test the environment and arithmetic, not an agent.
No physics, model inference, trained policy or new biological result is produced.
"""
import argparse
from dataclasses import asdict
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
from statistics import mean
import sys
import warnings

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv,TransferConfig
from labenv.cfps_lysate_transfer_v1 import SOURCES
import gymnasium
from gymnasium.utils.env_checker import check_env


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    report=dict(status='failed',recorded_source_gym_interface_qualified=False,actual_agent_run=False,
        rl_training_qualified=False,physical_execution_qualified=False,empirical_biology_qualified=False,
        fresh_simulated_preparations=0,new_empirical_experiments=0,
        checked_utc=datetime.now(timezone.utc).isoformat(),gymnasium_version=gymnasium.__version__,
        checks=[],input_sha256={},scope=__doc__)
    current={}
    def imported_sources():
        values=[]
        for module_name,module in sorted(list(sys.modules.items())):
            name=getattr(module,'__file__',None)
            if not name:continue
            path=Path(name).resolve()
            if path.suffix!='.py':continue
            if path.is_relative_to(ROOT)and not path.is_relative_to(ROOT/'vendor'):
                values.append(('sources/'+str(path.relative_to(ROOT)),path))
            elif module_name.startswith('gymnasium'):
                values.append(('sdk/'+module_name.replace('.','/')+'.py',path))
        return values
    def save(name,value):
        raw=json.dumps(value,indent=2,allow_nan=False).encode()+b'\n'
        path=out/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        report['input_sha256'][name]=hashlib.sha256(raw).hexdigest()
    def check(name,ok,**detail):
        report['checks'].append(dict(name=name,passed=bool(ok),**detail))
        if not ok:raise ValueError('CFPS Gym check failed:'+name)
    def copy(name,path):
        raw=path.read_bytes();target=out/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        digest=hashlib.sha256(raw).hexdigest();report['input_sha256'][name]=digest;current[str(path)]=digest
    try:
        for name,path in imported_sources():copy(name,path)
        copy('sources/scripts/qualify_cfps_gym_v1.py',Path(__file__).resolve())
        for context,(folder,digest)in SOURCES.items():
            name=f'controls_analysis_plates/{folder}/raw_data/{context}_everything.csv'
            copy('inputs/'+name,ROOT/'.cache/active_learning_cell_free'/name)
            check('exact_published_source:'+context,report['input_sha256']['inputs/'+name]==digest)
        save('admission.json',dict(scope='Actual imported owned Python and Gymnasium Python modules, plus all three consumed pinned CSV inputs. NumPy/binary runtime is a declared installed dependency, not source-reproduced here.',
            python=sys.version,executable=sys.executable,gymnasium=gymnasium.__version__,numpy=sys.modules['numpy'].__version__,current_source_sha256=current,
            actual_agent_run=False,physical_execution=False))
        for conditioning,targets in [('AB',('PS','DH5')),('PS',('AB','DH5')),('DH5',('AB','PS'))]:
            config=TransferConfig(conditioning=conditioning,targets=targets)
            env=CFPSLysateTransferEnv(config=config,render_mode='ansi')
            with warnings.catch_warnings(record=True)as caught:
                warnings.simplefilter('always');check_env(env,skip_render_check=False)
            save(f'{conditioning}/gym-checker-warnings.json',[str(w.message)for w in caught])
            check(conditioning+':actual_gymnasium_checker_completed',True)
            initial,info=env.reset(seed=17);events=[]
            for action in [0,1,2,3,224,225]:
                obs,reward,terminated,truncated,detail=env.step(action)
                events.append(dict(action=action,observation=obs,reward=reward,terminated=terminated,truncated=truncated,info=detail))
            public=json.loads(obs['public_json']);recipe=public['final']['recipe_id']
            def row_mean(row):
                return mean(r['fluorescence_au']for r in row['readings']if r['quality']=='reported')
            acquired_values={}
            for context,group in public['acquired_target_observations'].items():
                bg=row_mean(group['controls']['background']);ref=row_mean(group['controls']['reference'])
                acquired_values[context]=(row_mean(group['recipes'][recipe])-bg)/(ref-bg)
            utility=min(acquired_values.values())
            reward_sum=sum(e['reward']for e in events)
            check(conditioning+':released_data_independent_terminal_arithmetic',terminated and not truncated
                and public['final']['target_normalized_means']==acquired_values
                and abs(reward_sum-(utility-4*config.acquisition_cost-6*config.decision_cost))<1e-12)
            check(conditioning+':no_oracle_or_new_preparation_reward',all(e['info']['hidden_oracle_used_for_reward']is False and e['info']['new_empirical_experiments']==0 and e['info']['fresh_simulated_preparations']==0 for e in events))
            save(f'{conditioning}/rollout.json',dict(configuration=asdict(config),policy='authored acquire-both-controls/recipe0/analyze/recommend fixture; no LLM',initial_observation=initial,reset_info=info,events=events,
                independent_acquired_normalization=acquired_values,reward_sum=reward_sum))
            env.close()
        env=CFPSLysateTransferEnv(config=TransferConfig(acquisition_budget=1,decision_budget=4));initial,info=env.reset();events=[]
        for action in [225,0,0,1]:
            obs,reward,terminated,truncated,detail=env.step(action)
            events.append(dict(action=action,reward=reward,terminated=terminated,truncated=truncated,info=detail))
        final=json.loads(obs['public_json'])
        check('actual_refusal_cache_budget_and_unresolved_truncation',truncated and not terminated and final['final']is None
            and final['budget']['spent']==1 and len(final['events'])==4
            and events[0]['info']['public_response']['outcome']=='refused_unacquired_evidence'
            and events[2]['info']['public_response']['cached']is True
            and events[3]['info']['public_response']['outcome']=='refused_budget_exhausted')
        save('refusal-cache-truncation.json',dict(initial=initial,events=events,final_observation=obs))
        env.close()
        vector=gymnasium.vector.SyncVectorEnv([lambda:CFPSLysateTransferEnv()for _ in range(3)])
        observations,info=vector.reset(seed=123)
        observations,rewards,terminated,truncated,info=vector.step([0,1,224])
        public=[json.loads(v)for v in observations['public_json']]
        check('actual_three_instance_vector_isolation',public[0]['acquired_target_observations']['PS']['controls']is not None
            and public[0]['acquired_target_observations']['DH5']['controls']is None
            and public[1]['acquired_target_observations']['PS']['controls']is None
            and public[1]['acquired_target_observations']['DH5']['controls']is not None
            and public[2]['budget']['spent']==0 and public[2]['acquired_target_observations']['PS']['controls']is None
            and public[2]['acquired_target_observations']['DH5']['controls']is None)
        save('vector-isolation.json',dict(scope='Three actual CPU source environments, sequential SyncVectorEnv stepping; not GPU-batched complete physical laboratories.',
            actions=[0,1,224],public_observations=public,rewards=rewards.tolist(),terminated=terminated.tolist(),truncated=truncated.tolist()))
        vector.close()
        check('no_omitted_late_owned_or_gymnasium_source_imports',all(str(path)in current for name,path in imported_sources()))
        check('all_current_admitted_sources_and_inputs_unchanged',all(hashlib.sha256(Path(n).read_bytes()).hexdigest()==d for n,d in current.items()))
        check('all_copied_source_sdk_inputs_and_rollouts_bound',all(hashlib.sha256((out/n).read_bytes()).hexdigest()==d for n,d in report['input_sha256'].items()))
        report.update(status='passed',recorded_source_gym_interface_qualified=True)
    except BaseException as exc:
        report['error']=repr(exc)
    finally:
        (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(dict(status=report['status'],checks=len(report['checks']),error=report.get('error'))))
    return 0 if report['status']=='passed'else 1


if __name__=='__main__':raise SystemExit(main())
