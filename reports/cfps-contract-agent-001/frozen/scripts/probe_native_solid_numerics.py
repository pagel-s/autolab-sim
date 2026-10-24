"""Predeclared temporal/iteration refinement for the refused 8% solid assay.

The actual native loaded inputs, contact stiffness, material, geometry, strain,
damping and validity gates stay fixed. No lab replay or scientific-agent run is
performed. A passing numerical probe alone does not qualify a full laboratory.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner

PROFILES=((8,12),(16,12),(16,48),(16,96),(32,48),(32,96),(64,96))


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input-batch',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--after-owner-record',type=Path);args=p.parse_args();out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    raw=args.input_batch.read_bytes();original=json.loads(raw);jobs=original['inputs']
    runtime={name:importlib.metadata.version(name)for name in ('newton','warp-lang')}
    if runtime!=original['runtime']:raise ValueError('Numerical probe must use the exact failed native solver runtime')
    if len(jobs)!=2 or any(j['max_strain']!=.08 or j['young_pa']!=50000. or j['poisson']!=.3 or j['cells']!=5 for j in jobs):raise ValueError('Exact refused native solid profile required')
    (out/'loaded-inputs.json').write_bytes(raw)
    names=('scripts/probe_native_solid_numerics.py','labenv/spatial_process_refined_v1.py','labenv/spatial_process_kernels.py','labenv/spatial_fem.py','labenv/gpu_lease.py','labenv/owned_command.py','labenv/owned_job_dependency.py')
    hashes={}
    for name in names:
        data=(ROOT/name).read_bytes();hashes[name]=hashlib.sha256(data).hexdigest();path=out/'sources'/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(data)
    admission=dict(scope=__doc__,profiles=[dict(substeps=s,iterations=i)for s,i in PROFILES],input_batch_sha256=hashlib.sha256(raw).hexdigest(),source_sha256=hashes,runtime=runtime,
        fixed_contact_stiffness_N_per_m=1e6,acceptance=dict(provider_work_energy_ratio=[.8,1.2],max_hold_force_imbalance=.05,min_deformation_determinant=.1,
        finest_two_energy_relative_change_lt=.02,finest_two_reaction_relative_change_lt=.02,finest_two_work_relative_change_lt=.02),created_utc=datetime.now(timezone.utc).isoformat())
    (out/'admission.json').write_text(json.dumps(admission,indent=2)+'\n')
    result=dict(status='failed',scope=__doc__,profiles=[],full_lab_qualified=False,physical_model_changed=False,source_sha256=hashes)
    try:
        if args.after_owner_record:wait_for_owner(args.after_owner_record,on_observation=lambda value:(out/'dependency.json').write_text(json.dumps(value,indent=2)+'\n'))
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=digest for name,digest in hashes.items()):raise ValueError('Numerical probe sources changed while queued')
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock'):
            from labenv.spatial_process_refined_v1 import solve_jobs
            for substeps,iterations in PROFILES:
                target=out/f'substeps-{substeps:02d}-iterations-{iterations:02d}'
                values=solve_jobs(jobs,target,substeps=substeps,solver_iterations=iterations,contact_penalty=1e6)
                rows=[]
                for value in values:
                    trace=json.loads(Path(value['trace_artifact']).read_text());hold=[f for f in trace['frames']if .85<=f['time_s']<=1.05]
                    imbalance=max(abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/max(abs(f['upper_reaction_N'][2]),1e-12)for f in hold)
                    rows.append(dict(specimen_id=value['specimen_id'],energy_J=value['elastic_strain_energy_J'],reaction_N=value['hold_reaction_N'],work_J=value['external_platen_work_J'],
                        work_energy_ratio=value['external_platen_work_J']/value['elastic_strain_energy_J'],minimum_J=value['min_volume_ratio'],force_imbalance=imbalance,
                        accepted=value['within_declared_domain']and imbalance<=.05,trace_sha256=value['trace_sha256']))
                result['profiles'].append(dict(substeps=substeps,iterations=iterations,worlds=rows))
                (out/'progress.json').write_text(json.dumps(result,indent=2)+'\n')
        coarse=next(x for x in result['profiles']if x['substeps']==32 and x['iterations']==96)
        fine=next(x for x in result['profiles']if x['substeps']==64 and x['iterations']==96)
        checks={f'finest_profiles_pass_unchanged_gates:world-{i}':coarse['worlds'][i]['accepted']and fine['worlds'][i]['accepted']for i in range(2)}
        changes={}
        for i in range(2):
            for key in ('energy_J','reaction_N','work_J'):
                delta=abs(coarse['worlds'][i][key]/fine['worlds'][i][key]-1);changes[f'world-{i}:{key}']=delta;checks[f'finest_two_converge:{i}:{key}']=delta<.02
        result.update(status='passed'if all(checks.values())else'failed_checks',checks=checks,finest_relative_changes=changes,
            sources_unchanged=all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==digest for name,digest in hashes.items()),
            original_inputs_unchanged=hashlib.sha256(args.input_batch.read_bytes()).hexdigest()==admission['input_batch_sha256'])
    except BaseException as exc:result['error']=repr(exc);raise
    finally:(out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2));return 0 if result['status']=='passed'else 1


if __name__=='__main__':raise SystemExit(main())
