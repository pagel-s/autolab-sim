"""Generate an evidence figure from immutable completed reports, not forecasts."""
import json,hashlib
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'reports/expansion-figure';out.mkdir(exist_ok=True)
paths=['reports/cell-support/qualification.json','reports/expansion/validity-20261020-v1/summary.json','reports/parallel-arms-001/qualification.json','reports/parallel-arms-16/qualification.json']
data=[json.loads((ROOT/p).read_text()) for p in paths];contact,comparison,arms4,arms16=data
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(1,3,figsize=(13,4.7),layout='constrained')
axes[0].bar(['Shared\nsupport','Support\nwithdrawn'],[contact['before']['mass_kg']*1000,contact['after']['mass_kg']*1000],color=['#ce704a','#297c78'])
axes[0].axhline(contact['true_mass_kg']*1000,color='#263547',ls='--',label='Ground truth')
axes[0].set(ylabel='Balance reading (g)',title='A  Physically consequential error',ylim=(0,3.1));axes[0].legend(frameon=False,fontsize=9)
axes[0].text(.5,-.23,'Direct-reset contact qualification; no agent.',ha='center',transform=axes[0].transAxes,fontsize=9)
cs=comparison['conditions'];labels=['Direct','Extra\nreasoning','Rehearsal']
axes[1].bar(labels,[r['valid'] for r in cs],color=['#355c7d','#6c5b7b','#297c78'])
axes[1].set(ylabel='Scientifically valid completions',ylim=(0,4.7),title='B  Frozen 4B agent comparison')
for i,r in enumerate(cs):axes[1].text(i,.15,f"{r['valid']}/{r['recorded']}",ha='center',fontsize=13)
axes[1].text(.5,-.23,'Four authored cases; same source pair. No benefit shown.',ha='center',transform=axes[1].transAxes,fontsize=9)
axes[2].bar(['4 arms','16 arms'],[arms4['environment_steps_per_second'],arms16['environment_steps_per_second']],color='#355c7d')
axes[2].set(ylabel='Environment-steps / second',title='C  Parallel physical robot rollouts')
for i,r in enumerate((arms4,arms16)):axes[2].text(i,r['environment_steps_per_second']+200,f"{r['environment_steps_per_second']:,.0f}",ha='center')
axes[2].set_ylim(0,11000)
axes[2].text(.5,-.23,'Bounded joint paths, not full laboratory workflows.',ha='center',transform=axes[2].transAxes,fontsize=9)
fig.suptitle('Rehearse before you experiment — qualified components and an unresolved agent challenge',fontsize=14)
fig.savefig(out/'evidence.png',dpi=180);fig.savefig(out/'evidence.svg')
(out/'provenance.json').write_text(json.dumps(dict(inputs={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},limitations=['No new materials discovered.','GPU rate excludes startup and is not an LLM or laboratory throughput measurement.','No larger-model result is included.']),indent=2)+'\n')
print(out)
