"""Tabular Q-learning over public skill actions. No motion policy is trained."""
import argparse
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.symbolic_backend import SymbolicBackend
from labenv.agents import action_menu,key,state,QPolicy,rollout

def potential(obs):
 s=obs['samples'][0]
 score=.2*len(s['completed_steps'])
 if not s['identity_verified']:return score
 step=next((x for x in obs['task']['steps'] if x['id'] not in s['completed_steps']),None)
 if not step:return score
 targets=obs['task']['capability_bindings'].get(step.get('capability'),[step.get('destination')])
 # Public progress shaping, not a supplied action plan or private physics state.
 if s['reported_location']=='gripper':score+=.04
 elif s['reported_location'] in targets and s['placement_status']=='accepted':score+=.10
 return score

def main():
 p=argparse.ArgumentParser();p.add_argument('--episodes',type=int,default=12000);p.add_argument('--seed',type=int,default=731);a=p.parse_args()
 rng=random.Random(a.seed);table={};history=[]
 configs=[load_scenario(ROOT/'configs'/f'{d}.environment.json') for d in ('materials','biology')]
 for episode in range(a.episodes):
  env=LabEnvironment(configs[episode%2],SymbolicBackend())
  fault=rng.choice(['nominal','nominal','misaligned_load','identity_uncertain'])
  obs,_=env.reset(seed=episode,options={'fault':fault});info={};total=0
  for n in range(obs['actions_remaining']):
   s=state(obs,info);menu=action_menu(obs);q=table.setdefault(s,{})
   epsilon=max(.08,1-episode/(a.episodes*.8))
   action=rng.choice(menu) if rng.random()<epsilon else max(menu,key=lambda x:q.get(key(x),0.))
   new,reward,done,truncated,result=env.step(action)
   # Published shaping: cost per action; explicit safe stop after failed identity earns .2.
   reward-=.01
   reward+=(0. if done or truncated else .97*potential(new))-potential(obs)
   if action['action']=='stop' and info.get('code')=='identity uncertain: inspect again or quarantine':reward+=.2
   nxt=table.get(state(new,result),{})
   target=reward if done or truncated else reward+.97*max((nxt.get(key(x),0.) for x in action_menu(new)),default=0.)
   k=key(action);q[k]=q.get(k,0.)+.3*(target-q.get(k,0.))
   obs,info=new,result;total+=reward
   if done or truncated:break
  history.append(dict(episode=episode,return_=total,success=env.evaluator_report()['success']))
 out=ROOT/'reports/skill-q';out.mkdir(parents=True,exist_ok=True)
 (out/'policy.json').write_text(json.dumps(table,sort_keys=True)+'\n')
 evaluation=[]
 for c in configs:
  for fault in ['nominal','misaligned_load','identity_uncertain']:
   env=LabEnvironment(c,SymbolicBackend());env.reset(seed=9001,options={'fault':fault})
   r=rollout(env,QPolicy(table));evaluation.append(dict(config=c['id'],fault=fault,**r))
 (out/'training.json').write_text(json.dumps(dict(algorithm='tabular Q-learning',backend='symbolic contract; no physical training',seed=a.seed,episodes=a.episodes,alpha=.3,gamma=.97,step_cost=.01,potential_shaping='gamma*Phi(next)-Phi(current); terminal Phi=0; completed .2, held .04, next device accepted .10',safe_stop_reward=.2,states=len(table),history=history,evaluation=evaluation),indent=2)+'\n')
 print(json.dumps([{k:v for k,v in r.items() if k!='trace'} for r in evaluation],indent=2))
if __name__=='__main__':main()
