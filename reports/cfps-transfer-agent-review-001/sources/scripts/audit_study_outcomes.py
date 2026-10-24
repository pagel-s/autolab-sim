"""Classify retained experimental outcomes without inferring a rehearsal benefit."""
import argparse, gzip, hashlib, json
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def classify(result, physical_error=None):
    if result.get('status')!='completed':return ['incomplete_or_infrastructure_failure']
    episodes=result.get('episodes',[])
    if len(episodes)!=1:return ['unsupported_episode_count']
    episode=episodes[0];score=episode.get('score') or {}
    if score.get('scientifically_valid') is True:return ['scientifically_valid']
    if not score.get('operational_success'):
        if physical_error:
            return ['physical_motion_failure' if any(x in str(physical_error) for x in ('blocked motion','IK failed','specimen did not follow','finger contact')) else 'execution_error']
        trace=episode.get('trace',[])
        if trace and trace[-1].get('feedback',{}).get('code')=='agent_stopped':return ['agent_stopped_early']
        if len(episode.get('calls',[]))>=result.get('spec',{}).get('model_call_cap',float('inf')):return ['call_budget_exhausted']
        return ['operational_failure_unclassified']
    reasons=[]
    if any(x>.05 for x in score.get('relative_mass_errors',{}).values()):reasons.append('biased_mass_accepted')
    if score.get('stale_measurement_jobs'):reasons.append('stale_measurement_accepted')
    if score.get('correct_source_ranking') is False:reasons.append('incorrect_source_ranking')
    if score.get('repeat_requests_correct') is False:reasons.append('incorrect_repeat_decision')
    if score.get('top_candidate_correct') is False:reasons.append('incorrect_biology_candidate')
    return reasons or ['scientific_failure_unclassified']

def audit(comparison):
    study=json.loads(comparison.read_text());rows=[];seen=set()
    for item in study['comparisons']:
        key=(item['case'],item['condition'])
        if key in seen:raise ValueError('Duplicate case/condition: '+str(key))
        seen.add(key);folder=ROOT/item['run'];source=folder/'results.json';result=json.loads(source.read_text())
        if result.get('episodes') and result['episodes'][0].get('score')!=item.get('score'):raise ValueError('Comparison score differs from source run: '+str(source))
        evidence=folder/'physical-evidence.json.gz';physical=json.load(gzip.open(evidence,'rt')) if evidence.exists() else {}
        rows.append(dict(case=item['case'],condition=item['condition'],run=item['run'],
                         source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                         evaluator_sha256=hashlib.sha256(evidence.read_bytes()).hexdigest() if evidence.exists() else None,
                         categories=classify(result,physical.get('error')),score=item.get('score'),
                         model_calls_total=item['model_calls_total']))
    counts={condition:dict(Counter(category for row in rows if row['condition']==condition for category in row['categories'])) for condition in study['spec']['conditions']}
    expected=len(study['spec']['cases'])*len(study['spec']['conditions'])
    return dict(status='complete' if len(rows)==expected else 'partial',source=str(comparison),
                observed_cases=len(rows),expected_cases=expected,counts=counts,rows=rows,
                interpretation='Descriptive authored-case outcomes. Categories can overlap; a correct winner does not validate biased mass or stale measurements. No statistical, causal cross-study or material-discovery claim.')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('comparison',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=audit(a.comparison);a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result['counts'],indent=2))
