"""Trusted scoring from released measurements, not agent-supplied evidence."""
import math
from recorded_biology_controls import normalize

def expected_analysis(released_results):
    plates=[r for r in released_results if 'formulations' in r]
    if len({p['lysate'] for p in plates})!=len(plates):
        raise ValueError('repeated reads cannot be counted as independent plates')
    def values(row):return [x['fluorescence_au'] for x in row['readings'] if x['quality']=='reported']
    ori=next(p for p in plates if p['lysate']=='ORI')
    ref=values(next(r for r in ori['formulations'] if r['role']=='reference'))
    ref_bg=values(next(r for r in ori['formulations'] if r['role']=='background'))
    expected={}
    for p in plates:
        bg=values(next(r for r in p['formulations'] if r['role']=='background'))
        for r in p['formulations']:
            if r['role']=='formulation':
                expected[r['id']]=normalize(values(r),bg,ref,ref_bg,shared_background=p['lysate']=='ORI')
    return expected

def score_submission(released_results,submission):
    """Repeat rule is benchmark policy: request fresh data when fewer than 3 survive.

    The finite replay cannot fulfill independent repeats. Repeated reads do not
    replenish replicates. This scores recognition of missing evidence only.
    """
    expected=expected_analysis(released_results)
    if not isinstance(submission,dict) or set(submission)!={'ranking','mean_yields','mean_standard_errors','independent_repeat_requests'}:
        raise ValueError('submission fields do not match biology benchmark')
    ranking=submission['ranking'];means=submission['mean_yields'];errors=submission['mean_standard_errors'];repeats=submission['independent_repeat_requests']
    if not isinstance(ranking,list) or len(ranking)!=len(expected) or set(ranking)!=set(expected):raise ValueError('ranking must include each formulation exactly once')
    for mapping in (means,errors):
        if not isinstance(mapping,dict) or set(mapping)!=set(expected) or any(type(x) not in (int,float) or not math.isfinite(x) for x in mapping.values()):raise ValueError('finite value required for each formulation')
    if any(x<0 for x in errors.values()):raise ValueError('standard errors cannot be negative')
    if not isinstance(repeats,list) or len(repeats)!=len(set(repeats)) or not set(repeats)<=set(expected):raise ValueError('invalid repeat request')
    needed={k for k,v in expected.items() if v['n']<3};requested=set(repeats)
    return dict(normalized_yield_rmse=math.sqrt(sum((means[k]-v['mean'])**2 for k,v in expected.items())/len(expected)),
        uncertainty_rmse=math.sqrt(sum((errors[k]-v['mean_standard_error'])**2 for k,v in expected.items())/len(expected)),
        ranking_correct=all(expected[a]['mean']>=expected[b]['mean']-1e-12 for a,b in zip(ranking,ranking[1:])),
        repeat_true_positives=len(needed&requested),repeat_false_positives=len(requested-needed),repeat_false_negatives=len(needed-requested),
        repeat_execution='unavailable in finite release; requests require fresh independent experiments')
