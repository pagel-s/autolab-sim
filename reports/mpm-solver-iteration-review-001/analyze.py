"""Read-only iteration-budget diagnostic; not a numerical qualification."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]
sys.path.insert(0,str(ROOT))
from labenv.mpm_compression_audit import measured_cycle

inputs={};checks=[];results=[];processes=[];sources=[]
def read(path):
    raw=path.read_bytes();inputs[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest();return raw
def check(name,value):checks.append(dict(name=name,passed=bool(value)))
for folder in ('mpm-solver-diagnostics-001','mpm-solver-diagnostics-iterations-5000-001'):
    base=ROOT/'reports'/folder;q=json.loads(read(base/'qualification.json'));raw=read(base/'process/process.json');p=json.loads(raw)
    check(folder+'-complete_diagnostic_bytes',q['status']=='diagnostics_executed_unqualified' and hashlib.sha256(raw).hexdigest()==q['process_sha256'] and q['all_step_reports_present']is True)
    for name,sha in q['source_sha256'].items():check(folder+'-captured-'+name,hashlib.sha256(read(base/name)).hexdigest()==sha)
    for name,meta in {**p['sdk_sources'],**p['sdk_diagnostic_sources']}.items():check(folder+'-sdk-'+name,hashlib.sha256(read(base/'process/mpm-sdk-sources'/name)).hexdigest()==meta['sha256'])
    diag=[json.loads(line) for line in read(base/'process/solver-diagnostics.jsonl').decode().splitlines()]
    check(folder+'-every_original_solver_report',diag==p['solver_diagnostics'] and len(diag)==p['steps']==960 and all(d['reports'] for d in diag))
    worlds=[]
    for world in p['worlds']:
        for snap in world['snapshots']:check(folder+'-'+snap['path'],hashlib.sha256(read(base/'process'/snap['path'])).hexdigest()==snap['sha256'])
        m=measured_cycle(world['frames'],p['dt_s']);worlds.append(dict(world=world['world'],material=world['job']['id'],**m))
        check(folder+f"-world-{world['world']}-independently_recomputed_original_cycle",all(abs(m[k]-world['work'][k])<1e-10 for k in ('loading_work_J','returned_work_J','net_platen_work_J')) and abs(m['residual_height_strain']-world['residual_height_strain'])<1e-10)
    processes.append(p);sources.append(read(base/'process/mpm_compression.py').decode());results.append(dict(run=folder,max_iterations=p['config']['max_iterations'],at_iteration_budget=q['at_iteration_budget'],largest_reported_l2=q['largest_reported_l2'],largest_reported_linf=q['largest_reported_linf'],worlds=worlds))
a,b=processes
check('sole_changed_recorded_solver_setting_is_iteration_budget',[k for k in a['config'] if a['config'][k]!=b['config'][k]]==['max_iterations'] and (a['config']['max_iterations'],b['config']['max_iterations'])==(1000,5000))
for field in ('inputs','dt_s','particle_mass_kg','particle_radius_m','model_particle_world','model_body_world','actual_material_readbacks'):
    check('same_'+field,a[field]==b[field])
check('same_installed_solver_implementation',{k:v['sha256'] for k,v in a['sdk_sources'].items()}=={k:v['sha256'] for k,v in b['sdk_sources'].items()})
# The implementation changed to expose a validated optional parameter. Preserve
# that distinction rather than claiming identical source bytes across runs.
old,new=sources
normalized=new.replace("collider_basis='S2',solver_iterations=1000):","collider_basis='S2'):").replace("    if type(solver_iterations)is not int or solver_iterations not in (1000,5000,10000):raise ValueError('Declared MPM solver budget must be 1000, 5000 or 10000 iterations')\n",'').replace('max_iterations=solver_iterations,','max_iterations=1000,')
check('production_source_difference_only_exposes_and_validates_iteration_option',normalized==old)
auditor=ROOT/'labenv/mpm_compression_audit.py';read(auditor);(OUT/auditor.name).write_bytes(auditor.read_bytes())
report=dict(status='diagnostic_review_complete' if all(c['passed'] for c in checks) else 'failed_evidence_checks',recorded_utc=datetime.now(timezone.utc).isoformat(),checks=checks,input_sha256=inputs,results=results,
    numerically_qualified=False,integrated_native_instrument=False,empirically_validated=False,
    interpretation='Reported residuals decreased at the higher iteration budget, while the elastic residual height error increased in magnitude. Increasing this budget did not restore the predeclared elastic control. This is not a timestep/resolution matrix or an empirical calibration.',
    source_limitation='Production bytes differ only by the exposed optional iteration parameter and its validation, as checked textually. This is not an identical-source paired experiment.',
    scope=__doc__,source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (Path(__file__),auditor)})
(OUT/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['status'],len(checks),'checks',[(r['max_iterations'],r['worlds'][0]['residual_height_strain']) for r in results])
if report['status']!='diagnostic_review_complete':raise SystemExit(1)
