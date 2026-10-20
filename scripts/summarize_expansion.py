"""Summarize completed cases without converting missing runs to successes."""
import argparse,csv,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('status',type=Path);a=p.parse_args()
data=json.loads(a.status.read_text());rows=data['comparisons'];out=a.status.parent
columns=['case','condition','status','scientifically_valid','operational_success','model_calls_total','input_tokens_total','output_tokens_total','inference_seconds_total','rehearsal_batches','rehearsal_wall_seconds','execution_wall_seconds']
with (out/'comparison.csv').open('w') as stream:
    writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader()
    for row in rows:writer.writerow({k:row.get(k,(row.get('score') or {}).get(k)) for k in columns})
summary=[]
for condition in data['spec']['conditions']:
    selected=[r for r in rows if r['condition']==condition]
    summary.append(dict(condition=condition,recorded=len(selected),planned=len(data['spec']['cases']),valid=sum(bool((r.get('score') or {}).get('scientifically_valid')) for r in selected),rehearsal_batches=sum(r['rehearsal_batches'] for r in selected),inference_seconds=sum(r['inference_seconds_total'] for r in selected)))
(out/'summary.json').write_text(json.dumps(dict(status=data['status'],conditions=summary,limitations=data['spec']['limitations']),indent=2)+'\n')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(1,2,figsize=(10,4),layout='constrained')
names=[r['condition'].replace('_','\n') for r in summary]
axes[0].bar(names,[r['valid'] for r in summary],color=['#355C7D','#6C5B7B','#23967F']);axes[0].set_ylabel('Scientifically valid episodes');axes[0].set_ylim(0,len(data['spec']['cases'])+.5)
for i,r in enumerate(summary):axes[0].text(i,r['valid']+.08,f"{r['recorded']}/{r['planned']} recorded",ha='center',fontsize=8)
axes[1].bar(names,[r['inference_seconds'] for r in summary],color=['#355C7D','#6C5B7B','#23967F']);axes[1].set_ylabel('Total model inference seconds')
fig.suptitle('Exploratory planning transfer — same source pair, four cases')
fig.savefig(out/'comparison.png',dpi=180);fig.savefig(out/'comparison.svg')
print(json.dumps(summary,indent=2))
