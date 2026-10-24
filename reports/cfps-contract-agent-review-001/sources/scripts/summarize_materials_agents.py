"""Summarize immutable development runs without hiding unsuccessful versions."""
import csv
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
rows = []
for path in sorted((ROOT/'reports/runs').glob('materials-agent-*/results.json')):
    report = json.loads(path.read_text())
    for e in report['episodes']:
        row = dict(run=path.parent.name, interface=report['spec']['interface_version'],
                   condition=e['condition'], fixture=e['fixture'], split=report['spec']['split'], **{k: e['score'][k] for k in (
                       'finished','correct_ranking','arithmetic_correct',
                       'all_measurements_valid','scientifically_valid')})
        row.update(model_calls=len(e['calls']),
                   rehearsal_requests=sum(t['action']=='rehearse' for t in e['trace']),
                   calculator_requests=sum(t['action']=='analyze' for t in e['trace']))
        for k in ('input_tokens','output_tokens','seconds'):
            row[k] = sum(c[k] for c in e['calls'])
        rows.append(row)
if rows:
    with (ROOT/'reports/materials-agent-comparison.csv').open('w') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
print(f'{len(rows)} episode summaries; development only, not independent trials.')
