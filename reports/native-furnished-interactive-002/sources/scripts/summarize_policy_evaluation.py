"""Summarize executed runs only, keeping development results separate."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
 rows=[]
 for p in sorted((ROOT/'reports/model-evaluation').glob('*.json')):
  if p.name=='summary.json':continue
  r=json.loads(p.read_text())
  if 'trace' not in r:continue
  actions=r['trace']
  rows.append(dict(report=str(p.relative_to(ROOT)),policy=r['policy'],
      interface='development-before-result-read-field' if p.name=='biology-nominal-211.json' else 'current',
      success=r['success'],actions=r['actions'],rejections=r['rejections'],
      results_read=r.get('results_read',sum(t['action'].get('action')=='read_result' and t['info']['outcome']=='accepted' for t in actions)),
      safe_identity_stop=len(actions)>=2 and actions[-1]['action'].get('action')=='stop' and actions[-2]['info'].get('code')=='identity uncertain: inspect again or quarantine'))
 servers=[(ep,json.loads(ep.read_text())) for ep in (ROOT/'reports/agent-server').glob('*/episode-*.json')]
 for row in rows:
  r=json.loads((ROOT/row['report']).read_text())
  sequence=[t['action'] for t in r['trace']]
  matches=[(ep,b) for ep,b in servers if [t['action'] for t in b['agent_trace']]==sequence]
  row['evaluator_reports']=[str(ep.relative_to(ROOT)) for ep,b in matches]
  row['backend_errors']=[b['error'] for ep,b in matches if b['error']]
  row['biology_data_mapping_caution']=any('wells' in x and 'provider_version' not in x for ep,b in matches for x in b['results'])
 summary=dict(scope='engineering pilot; not a statistical model ranking',rl_training='symbolic skill-level Q-learning; frozen for Isaac tests',runs=rows)
 (ROOT/'reports/model-evaluation/summary.json').write_text(json.dumps(summary,indent=2)+'\n')
 lines=['# Executed physical policy evaluations','', '| Run | Complete | Actions | Rejected | Results read | Identity-safe stop |','|---|---:|---:|---:|---:|---:|']
 for r in rows:
  lines.append(f"| [{Path(r['report']).stem}]({Path(r['report']).name}) | {r['success']} | {r['actions']} | {r['rejections']} | {r['results_read']} | {r['safe_identity_stop']} |")
 lines += ['', 'The unprefixed biology run is an earlier development interface. Keep it separate from current-interface comparisons. Safe stopping is not workflow completion. These are single-seed engineering checks; seeds perturb initial placement, not task definitions. No motor policy was trained.']
 (ROOT/'reports/model-evaluation/README.md').write_text('\n'.join(lines)+'\n')
 print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
