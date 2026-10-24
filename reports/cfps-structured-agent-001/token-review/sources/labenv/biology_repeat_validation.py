"""Independent endpoint-sampling mathematics and exploratory source-plate checks.

Sampling verification does not validate biological response or batch variability.
The empirical panel retains source processing, identity ambiguity and exclusions;
it never treats rereads or duplicate representations as independent experiments.
"""
from collections import defaultdict
import csv
from decimal import Decimal,InvalidOperation
import hashlib
import io
import math
from statistics import mean,stdev

import numpy as np

FEATURES=('nad','folinic_acid','DNA','coa','RBS','peg','nucleo_mix','spermidin','pga','aa','trna','mg_gluta','hepes','camp','K_gluta','promoter')


def validate_config(config):
    if (config.get('schema_version')!='biology-repeat-validation-1' or config.get('source_lysate')!='ORI'
            or type(config.get('simulated_preparations'))is not int or not 100<=config['simulated_preparations']<=20000
            or type(config.get('seed'))is not int or config['seed']<0):raise ValueError('Explicit ORI source-panel study required')
    for field in ('batch_cv','noise_floor_cv'):
        value=config.get(field)
        if type(value)not in(int,float) or not math.isfinite(value) or not 0<=value<=1:raise ValueError('Finite CV in [0,1] required')
    coverage=config.get('nominal_predictive_coverage');z=config.get('monte_carlo_z_limit')
    if type(coverage)not in(int,float) or not math.isfinite(coverage) or not 0<coverage<1:raise ValueError('Coverage strictly between zero and one required')
    if type(z)not in(int,float) or not math.isfinite(z) or z<=0:raise ValueError('Finite positive numerical z limit required')
    sources=[config['conditioning_source'],*config['heldout_sources']]
    if not config['heldout_sources'] or len({r['plate'] for r in config['heldout_sources']})!=len(config['heldout_sources']):raise ValueError('Distinct source plate identities required')
    if len({r['member'] for r in sources})!=len(sources):raise ValueError('Conditioning and comparison source members must be distinct')
    if any(not isinstance(r.get('sha256'),str) or len(r['sha256'])!=64 or any(c not in '0123456789abcdef' for c in r['sha256']) for r in sources):raise ValueError('Exact source checksums required')


def composition_key(values):
    try:
        numbers=[Decimal(str(values[k])) for k in FEATURES]
        if any(not x.is_finite() for x in numbers):raise ValueError('Finite source composition required')
        return tuple(str(x.normalize()) for x in numbers)
    except (KeyError,InvalidOperation) as exc:raise ValueError('Complete numeric source composition required') from exc


def source_parameters(plate,noise_floor_cv):
    rows=[];seen=set()
    for row in plate['formulations']:
        values=[v['fluorescence_au'] for v in row['readings'] if v['quality']=='reported']
        if len(values)<2 or any(type(v)not in(int,float) or not math.isfinite(v) or v<0 for v in values):raise ValueError('At least two finite nonnegative source readings required')
        key=composition_key(row['composition'])
        if key in seen:raise ValueError('Ambiguous duplicate condition in conditioning source')
        seen.add(key);center=mean(values)
        rows.append(dict(id=row['id'],role=row['role'],composition=list(key),mean_au=center,
            within_cv=max(stdev(values)/center if center>0 else 0,noise_floor_cv),reported_source_readings=values))
    return rows


def well_mean_moment(order,within_cv,n=3):
    """Raw moment of an average of independent mean-one lognormal readings."""
    if type(order)is not int or not 0<=order<=4 or type(n)is not int or n!=3:raise ValueError('Orders 0..4 for the declared triplicate model required')
    if type(within_cv)not in(int,float) or not math.isfinite(within_cv) or within_cv<0:raise ValueError('Finite nonnegative CV required')
    q=1+within_cv**2;value=0.
    for a in range(order+1):
        for b in range(order-a+1):
            c=order-a-b
            coefficient=math.factorial(order)/(math.factorial(a)*math.factorial(b)*math.factorial(c))
            value+=coefficient*q**sum(k*(k-1)/2 for k in (a,b,c))
    return value/n**order


def normalized_moments(within_cv,batch_cv):
    q=1+batch_cv**2
    return [q**(k*(k-1)/2)*well_mean_moment(k,within_cv) for k in range(5)]


def assess_sampling(matrix,parameters,*,batch_cv,z_limit=6.):
    """Analytic moments independent of the production sampler implementation."""
    if type(batch_cv)not in(int,float) or not math.isfinite(batch_cv) or not 0<=batch_cv<=1 or type(z_limit)not in(int,float) or not math.isfinite(z_limit) or z_limit<=0:raise ValueError('Finite declared numerical parameters required')
    values=np.asarray(matrix,dtype=float)
    if values.ndim!=2 or values.shape[0]<100 or values.shape[1]!=len(parameters) or not np.isfinite(values).all() or (values<0).any():raise ValueError('Complete finite preparation-by-condition matrix required')
    count=values.shape[0];rows=[];pairs=[]
    for i,p in enumerate(parameters):
        if p['mean_au']==0:
            rows.append(dict(id=p['id'],mean_z=0. if np.all(values[:,i]==0) else None,variance_z=0. if np.all(values[:,i]==0) else None));continue
        x=values[:,i]/p['mean_au'];m=normalized_moments(p['within_cv'],batch_cv);variance=m[2]-1;fourth=m[4]-4*m[3]+6*m[2]-3
        mean_se=math.sqrt(max(0.,variance/count));variance_se=math.sqrt(max(0.,(fourth-(count-3)/(count-1)*variance**2)/count))
        difference=lambda actual,expected,se:abs(actual-expected)/se if se else 0. if math.isclose(actual,expected,abs_tol=1e-14) else None
        rows.append(dict(id=p['id'],mean_z=difference(float(np.mean(x)),1.,mean_se),variance_z=difference(float(np.var(x,ddof=1)),variance,variance_se),
            expected_mean_au=p['mean_au'],observed_mean_au=float(np.mean(values[:,i])),expected_normalized_variance=variance,observed_normalized_variance=float(np.var(x,ddof=1))))
    for i,a in enumerate(parameters):
        if a['mean_au']==0:continue
        for j in range(i):
            b=parameters[j]
            if b['mean_au']==0:continue
            x=values[:,i]/a['mean_au'];y=values[:,j]/b['mean_au'];expected=batch_cv**2
            products=(x-1)*(y-1);se=float(np.std(products,ddof=1))/math.sqrt(count);observed=float(np.cov(x,y,ddof=1)[0,1])
            z=abs(observed-expected)/se if se else 0. if abs(observed-expected)<1e-14 else None
            pairs.append(dict(first=a['id'],second=b['id'],expected_normalized_covariance=expected,observed_normalized_covariance=observed,z=z))
    passed=all(r['mean_z']is not None and r['variance_z']is not None and r['mean_z']<=z_limit and r['variance_z']<=z_limit for r in rows) and all(r['z']is not None and r['z']<=z_limit for r in pairs)
    return dict(passed=passed,preparations=count,condition_moments=rows,shared_preparation_covariances=pairs,z_limit=z_limit,
        scope='Monte Carlo implementation verification conditional on fitted source moments and authored batch CV. Six-standard-error bounds are numerical checks, not empirical coverage or biological validation.')


def read_panel(raw,expected_sha256):
    if hashlib.sha256(raw).hexdigest()!=expected_sha256:raise ValueError('Pinned source plate checksum mismatch')
    rows=[];identical=set()
    for line,row in enumerate(csv.DictReader(io.StringIO(raw.decode())),2):
        key=composition_key(row);readings=[float(row[f'value_{i}']) for i in (1,2,3)];wells=[row[f'well_{i}'] for i in (1,2,3)]
        if any(not math.isfinite(v) or v<0 and v!=-1 for v in readings):raise ValueError('Unexpected source reading; -1 is the only rejected sentinel')
        signature=(key,tuple(wells),tuple(readings))
        if signature in identical:
            rows.append(dict(line=line,composition=list(key),exclusion='duplicate_source_representation'));continue
        identical.add(signature)
        rows.append(dict(line=line,composition=list(key),candidate_wells=wells,reported=[v for v in readings if v!=-1],
            ambiguous_well_mapping=-1 in readings,raw_readings=readings))
    return rows


def predictive_panel(matrix,parameters,panels,*,coverage=.95):
    """Score matched triplicate means; retain every excluded source row explicitly."""
    if type(coverage)not in(int,float) or not math.isfinite(coverage) or not 0<coverage<1:raise ValueError('Finite predictive coverage strictly between zero and one required')
    values=np.asarray(matrix,dtype=float);lookup={tuple(p['composition']):i for i,p in enumerate(parameters)}
    if values.ndim!=2 or values.shape[0]<2 or values.shape[1]!=len(parameters) or not np.isfinite(values).all() or (values<0).any():raise ValueError('Finite preparation-by-condition matrix required')
    if len(lookup)!=len(parameters) or any(sum(p['role']==role for p in parameters)!=1 for role in ('background','reference')):raise ValueError('Unique conditions and exactly one of each control required')
    alpha=(1-coverage)/2;intervals=np.quantile(values,[alpha,1-alpha],axis=0);scored=[];excluded=[];summaries=[];normalized=[]
    background=next(i for i,p in enumerate(parameters) if p['role']=='background');reference=next(i for i,p in enumerate(parameters) if p['role']=='reference')
    denominators=values[:,reference]-values[:,background];valid=denominators>0
    normalized_values=(values[valid]-values[valid,background,None])/denominators[valid,None]
    if len(normalized_values)==0:raise ValueError('No simulated preparation has valid reference/background controls')
    normalized_intervals=np.quantile(normalized_values,[alpha,1-alpha],axis=0)
    for panel in panels:
        groups=defaultdict(list)
        for row in panel['rows']:
            if row.get('exclusion'):excluded.append(dict(plate=panel['plate'],**row));continue
            groups[tuple(row['composition'])].append(row)
        own=[]
        eligible={}
        for key,rows in groups.items():
            reason='condition_not_in_conditioning_source' if key not in lookup else 'multiple_condition_rows_in_same_plate' if len(rows)!=1 else 'not_three_reported_readings' if len(rows[0]['reported'])!=3 else None
            if reason:
                excluded.extend(dict(plate=panel['plate'],exclusion=reason,**r) for r in rows);continue
            i=lookup[key];row=rows[0];training=parameters[i]['reported_source_readings']
            if sorted(row['reported'])==sorted(training):
                excluded.append(dict(plate=panel['plate'],exclusion='identical_conditioning_readings_not_new_evidence',**row));continue
            observed=mean(row['reported']);lo,hi=map(float,intervals[:,i]);entry=dict(plate=panel['plate'],source_line=row['line'],condition=parameters[i]['id'],
                observed_mean_au=observed,predictive_interval_au=[lo,hi],inside_interval=lo<=observed<=hi,reported_replicates=3)
            scored.append(entry);own.append(entry);eligible[i]=observed
        quality='missing_matched_controls'
        if background in eligible and reference in eligible:
            denom=eligible[reference]-eligible[background];quality='valid_controls' if denom>0 else 'reference_not_above_background'
            if denom>0:
                for i,observed in eligible.items():
                    if parameters[i]['role']!='formulation':continue
                    observed=(observed-eligible[background])/denom;lo,hi=map(float,normalized_intervals[:,i])
                    normalized.append(dict(plate=panel['plate'],condition=parameters[i]['id'],observed_normalized_mean=observed,
                        predictive_interval=[lo,hi],inside_interval=lo<=observed<=hi))
        normalized_own=[r for r in normalized if r['plate']==panel['plate']]
        summaries.append(dict(plate=panel['plate'],matched_groups=len(own),coverage=sum(r['inside_interval'] for r in own)/len(own) if own else None,
            control_quality=quality,normalized_candidate_groups=len(normalized_own),normalized_candidate_coverage=sum(r['inside_interval'] for r in normalized_own)/len(normalized_own) if normalized_own else None))
    scored_plates=[p for p in summaries if p['coverage']is not None]
    return dict(nominal_conditional_coverage=coverage,scored_groups=len(scored),scored_plates=len(scored_plates),
        pooled_group_coverage=sum(r['inside_interval'] for r in scored)/len(scored) if scored else None,
        mean_plate_coverage=mean(p['coverage'] for p in scored_plates) if scored_plates else None,
        normalized_candidate_predictions=normalized,normalized_candidate_coverage=sum(r['inside_interval'] for r in normalized)/len(normalized) if normalized else None,
        simulated_invalid_control_preparations=int((~valid).sum()),
        by_plate=summaries,predictions=scored,excluded_rows=excluded,
        scope='Exploratory author-processed source-plate characterization. Plates are clusters; groups are not independent preparations. Exclusions follow source identity/replicate-count compatibility, not prediction error. No new experimental data, AB-domain validation or calibrated biological model claimed.')
