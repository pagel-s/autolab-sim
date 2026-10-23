"""Audit the declared timestep/contact/reference matrix, preserving earlier failures."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);checks=[];inputs={};cases={}
    def read(path):
        raw=path.read_bytes();inputs[str(path.relative_to(ROOT))]=hashlib.sha256(raw).hexdigest();return json.loads(raw)
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    for label,number in [('baseline',11),('coarser_timestep',12),('doubled_penalty',13),('single_world_reference',14)]:
        folder=ROOT/f'reports/architected-spatial-process-{number:03d}';q=read(folder/'qualification.json');batch=read(folder/'batch/batch.json')
        check(label+'_completed_numeric_checks',q['status']=='passed' and bool(q['checks']) and all(c['passed'] for c in q['checks']))
        check(label+'_source_snapshots_intact',all(hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in q['source_sha256'].items()))
        for name,sha in q['source_sha256'].items():
            target=ROOT/('scripts' if name=='qualify_architected_process.py' else 'labenv')/name
            check(label+'_'+name+'_current_source',hashlib.sha256(target.read_bytes()).hexdigest()==sha)
        for i,result in enumerate(q['results']):
            trace=read(folder/'batch'/f'job-{i}/spatial-trace.json')
            check(label+'_'+result['specimen_id']+'_trace_bound',inputs[str((folder/'batch'/f'job-{i}/spatial-trace.json').relative_to(ROOT))]==result['trace_sha256'])
            hold=[f for f in trace['frames'] if .85<=f['time_s']<=1.05]
            residual=max(abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/abs(f['upper_reaction_N'][2]) for f in hold)
            check(label+'_'+result['specimen_id']+'_every_hold_snapshot_in_equilibrium',residual<=.05)
        cases[label]=dict(artifact=str(folder.relative_to(ROOT)),report=q,batch=batch)
    b=cases['baseline']['report'];c=cases['coarser_timestep']['report'];d=cases['doubled_penalty']['report'];s=cases['single_world_reference']['report']
    check('exact_geometry_material_strain_across_sensitivity_cases',b['jobs']==c['jobs']==d['jobs'] and s['jobs']==b['jobs'][:1])
    check('declared_backend_matrix',b['backend_settings']==dict(substeps=16,contact_penalty=None) and c['backend_settings']==dict(substeps=8,contact_penalty=None) and d['backend_settings']==dict(substeps=16,contact_penalty=2000.) and s['backend_settings']==dict(substeps=16,contact_penalty=None))
    comparisons=[]
    for label,q in [('timestep',c),('penalty',d),('independent_world',s)]:
        for i,r in enumerate(q['results']):
            ratios={field:r[field]/b['results'][i][field] for field in ('hold_reaction_N','elastic_strain_energy_J')}
            tolerance=.002 if label=='independent_world' else .02
            check(label+'_'+r['specimen_id']+'_bounded_sensitivity',all(abs(v-1)<=tolerance for v in ratios.values()))
            comparisons.append(dict(case=label,specimen=r['specimen_id'],ratios=ratios,relative_tolerance=tolerance))
    record=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,comparisons=comparisons,input_sha256=inputs,
        scope='Fixed authored capped BCC/Schwarz-P voxel meshes, 8% strain, 50 kPa synthetic elasticity. Timestep/contact and one independent-world reference only. No continuum mesh convergence, self-contact, empirical calibration, plasticity or fracture qualification.',
        failed_attempts_retained=[f'reports/architected-spatial-process-{i:03d}' for i in [1,2,3,7,9]])
    source=Path(__file__).read_bytes();(out/Path(__file__).name).write_bytes(source);record['audit_source_sha256']=hashlib.sha256(source).hexdigest()
    (out/'qualification.json').write_text(json.dumps(record,indent=2)+'\n');print(record['status'],len(checks),comparisons)
    if record['status']!='passed':raise RuntimeError('Architected sensitivity qualification did not pass')


if __name__=='__main__':main()
