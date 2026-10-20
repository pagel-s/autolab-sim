"""Public calculator for released control-bearing measurements, not new data."""
from recorded_biology_controls import normalize


def analyze_released_plates(results):
    plates=[r for r in results if 'formulations' in r]
    lysates=[p['lysate'] for p in plates]
    if len(set(lysates))!=len(lysates):
        raise ValueError('Repeated reads are not independent plates')
    def values(row):
        return [r['fluorescence_au'] for r in row['readings'] if r['quality']=='reported']
    def control(plate, role):
        rows=[r for r in plate['formulations'] if r['role']==role]
        if len(rows)!=1:raise ValueError('One '+role+' group required per plate')
        return values(rows[0])
    ori=next((p for p in plates if p['lysate']=='ORI'),None)
    if ori is None:raise ValueError('ORI reference plate is missing')
    reference, ref_bg=control(ori,'reference'),control(ori,'background')
    rows=[]
    for plate in plates:
        background=control(plate,'background')
        for row in plate['formulations']:
            if row['role']=='formulation':
                rows.append(dict(formulation=row['id'],lysate=plate['lysate'],**normalize(
                    values(row),background,reference,ref_bg,shared_background=plate['lysate']=='ORI')))
    if not rows:raise ValueError('No formulations released')
    return dict(rows=rows,normalization='local background; global ORI reference denominator',
                independent_repeat_policy='Request new independent observations for any formulation with fewer than 3 surviving replicates. A reread is not a repeat.',
                limitation='Descriptive source-table comparison; no new biological experiment or validated confidence guarantee.')


def interpretation_choices(analysis):
    # The numerical calculator is explicit assistance; the agent chooses a
    # candidate and whether missing replicates require independent experiments.
    rows=sorted(analysis['rows'],key=lambda r:r['mean'],reverse=True)[:10]
    repeats=[r['formulation'] for r in analysis['rows'] if r['n']<3]
    return [dict(action='submit_biology',candidate=r['formulation'],independent_repeat_requests=q)
            for r in rows for q in ([[],repeats] if repeats else [[]])]
