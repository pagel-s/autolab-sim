"""Summarize completed cases without converting missing runs to successes."""
import argparse,csv,json
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('status',type=Path);a=p.parse_args()
data=json.loads(a.status.read_text());rows=data['comparisons'];out=a.status.parent
columns=['case','condition','sample_seed','status','scientifically_valid','operational_success','model_calls_total','input_tokens_total','output_tokens_total','inference_seconds_total','rehearsal_batches','rehearsal_wall_seconds','execution_wall_seconds']
with (out/'comparison.csv').open('w') as stream:
    writer=csv.DictWriter(stream,fieldnames=columns);writer.writeheader()
    for row in rows:writer.writerow({k:row.get(k,(row.get('score') or {}).get(k)) for k in columns})
summary=[]
for condition in data['spec']['conditions']:
    selected=[r for r in rows if r['condition']==condition]
    summary.append(dict(condition=condition,recorded=len(selected),planned=len(data['spec']['cases'])*len(data['spec'].get('sample_seeds',[None])),valid=sum(bool((r.get('score') or {}).get('scientifically_valid')) for r in selected),rehearsal_batches=sum(r['rehearsal_batches'] for r in selected),inference_seconds=sum(r['inference_seconds_total'] for r in selected)))
(out/'summary.json').write_text(json.dumps(dict(status=data['status'],conditions=summary,limitations=data['spec']['limitations']),indent=2)+'\n')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
fig,axes=plt.subplots(1,2,figsize=(max(10,2*len(summary)),4),layout='constrained')
colors=['#355C7D','#6C5B7B','#23967F','#C06C84','#F8B195','#99B898'][:len(summary)]
names=[r['condition'].replace('_','\n') for r in summary]
axes[0].bar(names,[r['valid'] for r in summary],color=colors);axes[0].set_ylabel('Scientifically valid episodes');axes[0].set_ylim(0,max(r['planned'] for r in summary)+.5)
for i,r in enumerate(summary):axes[0].text(i,r['valid']+.08,f"{r['recorded']}/{r['planned']} recorded",ha='center',fontsize=8)
axes[1].bar(names,[r['inference_seconds'] for r in summary],color=colors);axes[1].set_ylabel('Total model inference seconds')
fig.suptitle('Exploratory planning transfer — same source pair, four cases')
fig.savefig(out/'comparison.png',dpi=180);fig.savefig(out/'comparison.svg')
print(json.dumps(summary,indent=2))

# Audit physical recordings independently of the agent's success score.
import imageio_ffmpeg
root=Path(__file__).resolve().parents[1]
audit=[]
for row in rows:
    directory=root/row['run']
    result=json.loads((directory/'results.json').read_text())
    item=dict(run=row['run'],status='not_available')
    try:
        frames,seconds=imageio_ffmpeg.count_frames_and_secs(str(directory/'execution.mp4'))
        declared=result['video']['frames']
        if frames!=declared:raise ValueError('Decoded frame count does not match recorder')
        trace=result['episodes'][0]['trace']
        for before,after in zip(trace,trace[1:]):
            if before['video_end_s']>after['video_start_s']+.000001:raise ValueError('Trace video intervals overlap')
        if trace and trace[-1]['video_end_s']>seconds+.11:raise ValueError('Trace extends past video')
        item.update(status='passed',decoded_frames=frames,duration_s=seconds)
    except Exception as exc:item.update(status='failed',error=repr(exc))
    audit.append(item)
(out/'video-audit.json').write_text(json.dumps(audit,indent=2)+'\n')
