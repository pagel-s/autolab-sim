"""Run the frozen baseline matrix. Contract evidence never implies physics."""
import json, subprocess, sys, tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def run(script,args,report):
 p=ROOT/'reports/campaigns'/report
 p.parent.mkdir(parents=True,exist_ok=True)
 # Move old evidence out of the expected path so a successful process that
 # writes nothing cannot accidentally pass using yesterday's report.
 with tempfile.TemporaryDirectory(prefix='.campaign-report-',dir=p.parent) as directory:
  backup=Path(directory)/p.name
  if p.exists():p.replace(backup)
  try:
   subprocess.run([sys.executable,str(ROOT/'scripts'/script),*args],cwd=ROOT,check=True,timeout=300)
   if not p.is_file():raise RuntimeError(f'{report}: current run produced no report')
   data=json.loads(p.read_text())
   if data.get('error'):raise RuntimeError(f'{report}: {data["error"]}')
   return data
  finally:
   if not p.exists() and backup.exists():backup.replace(p)

def run_matrix():
 rows=[]
 spec=json.loads((ROOT/'benchmarks/materials-discovery.json').read_text())
 for split,case in spec['splits'].items():
  for seed in case['seeds']:
   name=f'materials-{split}-{seed}-contract.json'
   d=run('run_materials_campaign.py',['--split',split,'--seed',str(seed)],name)['result']
   passed=d['outcome']=='accepted' and d['operational_completions']==8 and d['analysis_correct'] and d['curve_analysis_correct'] and d['best_tested_selected']
   rows.append(dict(task='materials',split=split,seed=seed,report=name,contract_passed=passed,score=d))
 spec=json.loads((ROOT/'benchmarks/biology-rescue.json').read_text())
 for split,case in spec['splits'].items():
  for seed in case['seeds']:
   variant='' if split=='development' else '-'+Path(case['configuration']).stem
   name=f'biology-{seed}{variant}-contract.json'
   d=run('run_biology_campaign.py',['--config',case['configuration'],'--seed',str(seed)],name)
   s=d['scientific_score'];passed=d['success'] and s['ranking_correct'] and s['normalized_yield_rmse']<1e-12 and s['uncertainty_rmse']<1e-12 and not s['repeat_false_positives'] and not s['repeat_false_negatives']
   rows.append(dict(task='biology',split=split,seed=seed,report=name,contract_passed=passed,score=s,wait_actions=d['wait_actions']))
 spec=json.loads((ROOT/'benchmarks/semiconductor-mapping.json').read_text())
 for split in ('development','evaluation'):
  for seed in spec[split+'_seeds']:
   name=f'semiconductor-{seed}-recovery-contract.json'
   d=run('run_semiconductor_campaign.py',['--seed',str(seed),'--contact-fault'],name)
   passed=d.get('outcome')=='accepted' and d['measurements']==18 and d['held_out_count']>0
   rows.append(dict(task='semiconductor',split=split,seed=seed,report=name,contract_passed=passed,score=d))
 report=dict(evidence_mode='contract_only',policy='deterministic public-observation baselines; not LLM evaluation',passed=all(r['contract_passed'] for r in rows),cases=rows)
 return report

def main():
 path=ROOT/'reports/campaigns/contract-matrix.json'
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_text(json.dumps(dict(status='running',passed=False))+'\n')
 try:
  report=run_matrix();report['status']='completed'
 except Exception as exc:
  path.write_text(json.dumps(dict(status='failed',passed=False,error=repr(exc)),indent=2)+'\n')
  raise
 path.write_text(json.dumps(report,indent=2)+'\n')
 print('CONTRACT MATRIX',len(report['cases']),'cases',report['passed'])
 if not report['passed']:raise SystemExit(1)
if __name__=='__main__':main()
