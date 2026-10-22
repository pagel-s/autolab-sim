"""Read-only integration comparison; no numerical or empirical qualification."""
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from labenv.mpm_compression_audit import measured_cycle

out=Path(__file__).resolve().parent;files={};runs=[]
for name in ('mpm-solver-diagnostics-001','mpm-solver-diagnostics-gimp-001'):
    folder=ROOT/'reports'/name
    def read(path):
        raw=path.read_bytes();files[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
    q=read(folder/'qualification.json');r=read(folder/'process/process.json')
    if q['status']!='diagnostics_executed_unqualified' or files[str((folder/'process/process.json').relative_to(ROOT))]!=q['process_sha256']:raise ValueError('Incomplete or changed diagnostic')
    if r['status']!='executed_unqualified' or r['steps']!=960 or len(r['solver_diagnostics'])!=960:raise ValueError('Incomplete physical cycle')
    for source,sha in q['source_sha256'].items():
        path=folder/source;raw=path.read_bytes();files[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
        if files[str(path.relative_to(ROOT))]!=sha:raise ValueError('Changed diagnostic source')
    for source,record in r['sdk_sources'].items():
        path=folder/'process/mpm-sdk-sources'/source;raw=path.read_bytes();files[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest()
        if files[str(path.relative_to(ROOT))]!=record['sha256']:raise ValueError('Changed SDK source')
    summaries=[]
    for world in r['worlds']:
        m=measured_cycle(world['frames'],r['dt_s'])
        if abs(m['residual_height_strain']-world['residual_height_strain'])>1e-10:raise ValueError('Changed height summary')
        if any(abs(m[k]-world['work'][k])>1e-10 for k in ('loading_work_J','returned_work_J','net_platen_work_J')):raise ValueError('Changed work summary')
        summaries.append(dict(world=world['world'],specimen=world['job']['id'],**m))
    reports=[row for d in r['solver_diagnostics'] for row in d['reports']]
    if len(reports)!=960 or any(not d['reports'] for d in r['solver_diagnostics']):raise ValueError('Missing native solver reports')
    runs.append(dict(name=name,configuration=r['config'],inputs=r['inputs'],dt_s=r['dt_s'],particle_mass_kg=r['particle_mass_kg'],
        sdk_sha256={k:v['sha256'] for k,v in r['sdk_sources'].items()},production_sources=r['source_sha256'],measurements=summaries,
        iteration_budget_reports=sum(v['iterations']>=r['config']['max_iterations'] for v in reports),
        largest_l2=max(v['residual_l2'] for v in reports),largest_linf=max(v['residual_linf'] for v in reports)))
a,b=runs;different=[k for k in set(a['configuration'])|set(b['configuration']) if a['configuration'].get(k)!=b['configuration'].get(k)]
if different!=['integration_scheme'] or any(a[k]!=b[k] for k in ('inputs','dt_s','particle_mass_kg','sdk_sha256','production_sources')):raise ValueError('Comparison changed more than the declared integration scheme')
for r in runs:r.pop('particle_mass_kg')
(out/'mpm_compression_audit.py').write_bytes((ROOT/'labenv/mpm_compression_audit.py').read_bytes())
result=dict(status='diagnostic_comparison_executed',scope=__doc__,runs=runs,changed_configuration_fields=different,
    conclusion='GIMP did not resolve the convergence concern: every solve reached the iteration budget and elastic residual height error increased. No new matrix or laboratory process is qualified.',
    numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,input_sha256=files,
    analysis_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    independent_measurement_source_sha256=hashlib.sha256((ROOT/'labenv/mpm_compression_audit.py').read_bytes()).hexdigest())
(out/'qualification.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('INTEGRATION DIAGNOSTIC',result['status'],[(r['name'],r['iteration_budget_reports'],r['measurements'][0]['residual_height_strain']) for r in runs])
