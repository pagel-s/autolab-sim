"""Offline evaluator for the frozen three-choice probe; labels never enter inference."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
observations=json.loads((ROOT/'reports/contact-vision/public/observations.json').read_text())
selected={r['id']:r for r in observations if r['split']=='evaluation' and r['phase']=='initial'}
labels={r['id']:r for r in json.loads((ROOT/'reports/contact-vision/evaluator/labels.json').read_text())}
rows=[]
for family in ['cosmos','qwen']:
 for modality in ['instrument','vision']:
  folder=ROOT/f'reports/vision-choice-{family}-{modality}'
  result=json.loads((folder/'results.json').read_text())
  calls={r['id']:r for r in result['calls']}
  if result['status']!='completed' or set(calls)!=set(selected):raise ValueError('Incomplete or misaligned model run')
  for k in selected:
   if any(selected[k][field]!=labels[k][field] for field in ['episode_id','split','phase','simulation_step']):raise ValueError('Label alignment mismatch')
  decided=[k for k,r in calls.items() if r['diagnosis']!='uncertain']
  correct=sum((calls[k]['diagnosis']=='valid')==labels[k]['physically_valid'] for k in decided)
  score=dict(model=family,modality=modality,observations=len(calls),independent_scenes=len({r['episode_id'] for r in selected.values()}),coverage=len(decided)/len(calls),accuracy_when_decided=correct/len(decided) if decided else None,abstentions=len(calls)-len(decided),false_reassurance=sum(calls[k]['diagnosis']=='valid' and not labels[k]['physically_valid'] for k in calls),false_alarms=sum(calls[k]['diagnosis']=='invalid' and labels[k]['physically_valid'] for k in calls),inference_seconds=sum(r['seconds'] for r in calls.values()),input_tokens=sum(r['input_tokens'] for r in calls.values()))
  (folder/'score.json').write_text(json.dumps(score,indent=2)+'\n');rows.append(score)
out=ROOT/'reports/vision-choice-summary.json';out.write_text(json.dumps(dict(spec='benchmarks/vision-choice-v1.json',results=rows,interpretation_limit='Physical validity labels do not prove that a single view contains sufficient evidence. Abstention can be appropriate. No diagnostic actions executed.'),indent=2)+'\n')
print(json.dumps(rows,indent=2))
