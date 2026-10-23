"""Predeclared loading-control diagnostic with unchanged material and quality gates.

Four machine protocols, each at 32/96 and 64/96, run in separate owned native
workers. Every failure remains in the final assessment. The original-motion
workers must reproduce the actual graph2 numerical probe. No selected protocol
qualifies the mobile workflow without a fresh full native execution and review.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.contact_protocol_v1 import PROTOCOL_IDS,protocol_spec
from labenv.graph_replay_equivalence_v1 import compare_trace_replay,TOLERANCES
from labenv.gpu_lease import GpuLease
from labenv.owned_command import watch_parent
from labenv.owned_lease_command_v1 import run_owned
from labenv.owned_job_dependency import wait_for_owner
from labenv.contact_baseline_closure_v1 import freeze_completed_baseline,verify_frozen_baseline

PROFILES=((32,96),(64,96))
SOURCES=('scripts/probe_native_contact_protocols_v1.py','labenv/spatial_process_protocol_v1.py',
    'labenv/spatial_protocol_kernels_v1.py','labenv/contact_protocol_v1.py','labenv/contact_microstate_evidence_v1.py',
    'labenv/spatial_process_kernels.py','labenv/spatial_fem.py','labenv/owned_lease_command_v1.py',
    'labenv/graph_replay_equivalence_v1.py','labenv/gpu_lease.py','labenv/owned_command.py','labenv/owned_job_dependency.py',
    'labenv/contact_baseline_closure_v1.py','labenv/native_spatial_profile_v1.py','labenv/spatial_process_refined_v2.py')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path,value):
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(value,indent=2)+'\n');temporary.replace(path)


def verify(out):
    admission=json.loads((out/'admission.json').read_bytes())
    for name,expected in admission['source_sha256'].items():
        if sha(ROOT/name)!=expected or sha(out/'sources'/name)!=expected:raise ValueError('Original or retained diagnostic source changed')
    if sha(out/'loaded-inputs.json')!=admission['input_batch_sha256']:raise ValueError('Actual loaded inputs changed')
    verify_frozen_baseline(ROOT,out,admission['baseline_prerequisite_sha256'])
    for item in admission['baseline_traces']:
        if sha(ROOT/item['original_path'])!=item['sha256'] or sha(out/item['copied_path'])!=item['sha256']:
            raise ValueError('Actual graph2 baseline or its retained copy changed')
    for name,expected in admission['runtime_source_sha256'].items():
        if sha(ROOT/name)!=expected or sha(out/'runtime-sources'/name)!=expected:raise ValueError('Pinned Newton implementation changed')
    runtime={name:importlib.metadata.version(name) for name in ('newton','warp-lang')}
    if runtime!=admission['runtime'] or runtime!={'newton':'1.5.2','warp-lang':'1.16.0'}:raise ValueError('Exact native runtime required')
    return admission


def worker_name(protocol_id,substeps,iterations):return f'{protocol_id}-substeps-{substeps:02d}-iterations-{iterations:02d}'


def summarize_world(value,trace,accounting):
    start,end=trace['loading_protocol']['hold_sample_window_s']
    hold=[f for f in trace['frames'] if start<=f['time_s']<=end]
    if not hold:raise ValueError('Declared hold has no actual sampled frames')
    imbalance=max(abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/max(abs(f['upper_reaction_N'][2]),1e-12) for f in hold)
    summary=accounting['summary']
    acquisition=summary['all_states_finite'] and summary['all_substep_work_matches'] and summary['unsupported_nonvertex_contact_records']==0
    accepted=(value['within_declared_domain'] and imbalance<=.05 and min(accounting['min_volume_ratio'])>.1 and acquisition)
    times=accounting['time_s'];last=max(i for i,t in enumerate(times) if t<=end+1e-9)
    first=next((i for i,f in enumerate(accounting['upper_reaction_N']) if abs(f[2])>.01),None)
    return dict(specimen_id=value['specimen_id'],energy_J=value['elastic_strain_energy_J'],reaction_N=value['hold_reaction_N'],
        work_J=value['external_platen_work_J'],work_energy_ratio=value['external_platen_work_J']/value['elastic_strain_energy_J'],
        minimum_J=min(accounting['min_volume_ratio']),force_imbalance=imbalance,accepted=bool(accepted),
        substep_acquisition_verified=bool(acquisition),trace_sha256=value['trace_sha256'],accounting_sha256=value['substep_accounting_sha256'],
        substep_state_sha256=trace['substep_state_artifact']['sha256'],actual_substeps=accounting['actual_substeps'],
        hold_end_kinetic_J=accounting['kinetic_energy_J'][last],hold_end_contact_potential_J=accounting['contact_penalty_potential_J'][last],
        hold_end_unexplained_energy_residual_J=accounting['unexplained_energy_residual_J'][last],
        first_detected_contact_time_s=times[first] if first is not None else None,substep_summary=summary)


def main():
    watch_parent();parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-batch',type=Path);parser.add_argument('--baseline-probe',type=Path)
    parser.add_argument('--after-owner-record',type=Path);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--worker',action='store_true',help=argparse.SUPPRESS)
    parser.add_argument('--protocol',choices=PROTOCOL_IDS,help=argparse.SUPPRESS)
    parser.add_argument('--substeps',type=int,help=argparse.SUPPRESS);parser.add_argument('--iterations',type=int,help=argparse.SUPPRESS)
    args=parser.parse_args();out=args.output.resolve()
    if args.worker:
        if (args.substeps,args.iterations)not in PROFILES or args.protocol not in PROTOCOL_IDS:raise ValueError('Unknown declared diagnostic worker')
        verify(out)
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock') as lease:
            if lease.inherited_fd is None:raise ValueError('Isolated worker must inherit the exact coordinator GPU lease')
            from labenv.spatial_process_protocol_v1 import solve_jobs
            jobs=json.loads((out/'loaded-inputs.json').read_bytes())['inputs']
            solve_jobs(jobs,out/worker_name(args.protocol,args.substeps,args.iterations),protocol_id=args.protocol,
                substeps=args.substeps,solver_iterations=args.iterations,contact_penalty=1e6)
        return 0
    if args.input_batch is None or args.baseline_probe is None or args.after_owner_record is None:
        parser.error('Explicit actual input batch, terminal graph2 baseline and owned prerequisite are required')
    out.mkdir(parents=True,exist_ok=False)
    raw=args.input_batch.read_bytes();original=json.loads(raw);jobs=original['inputs']
    runtime={name:importlib.metadata.version(name) for name in ('newton','warp-lang')}
    if runtime!=original['runtime'] or runtime!={'newton':'1.5.2','warp-lang':'1.16.0'}:raise ValueError('Actual native runtime required')
    if len(jobs)!=2 or len({j['specimen_id'] for j in jobs})!=2 or any(j['max_strain']!=.08 or j['young_pa']!=50000. or j['poisson']!=.3 or j['cells']!=5 for j in jobs):
        raise ValueError('Distinct exact refused native solid input jobs required')
    from labenv.spatial_process_protocol_v1 import validate_job
    for job in jobs:validate_job(job)
    (out/'loaded-inputs.json').write_bytes(raw)
    baseline_root=args.baseline_probe.resolve();baseline=[]
    freeze_completed_baseline(ROOT,baseline_root,args.after_owner_record,out,runtime=runtime)
    for s,i in PROFILES:
        for world in range(2):
            source=baseline_root/f'substeps-{s:02d}-iterations-{i:02d}'/f'job-{world}'/'spatial-trace.json'
            target=out/'baseline-traces'/f'substeps-{s:02d}-iterations-{i:02d}-job-{world}.json'
            target.parent.mkdir(exist_ok=True);target.write_bytes(source.read_bytes())
            baseline.append(dict(substeps=s,iterations=i,world=world,original_path=str(source.relative_to(ROOT)),
                copied_path=str(target.relative_to(out)),sha256=sha(source)))
    hashes={}
    for name in SOURCES:
        data=(ROOT/name).read_bytes();hashes[name]=hashlib.sha256(data).hexdigest()
        target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
    from newton._src.solvers.vbd import solver_vbd,rigid_vbd_kernels,vbd_coupling_kernels,particle_vbd_kernels
    from newton._src.sim import builder
    runtime_hashes={}
    for module in (solver_vbd,rigid_vbd_kernels,vbd_coupling_kernels,particle_vbd_kernels,builder):
        source=Path(module.__file__).resolve();name=str(source.relative_to(ROOT));runtime_hashes[name]=sha(source)
        target=out/'runtime-sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(source.read_bytes())
    acceptance=dict(provider_work_energy_ratio=[.8,1.2],max_hold_force_imbalance=.05,min_deformation_determinant=.1,
        finest_two_energy_relative_change_lt=.02,finest_two_reaction_relative_change_lt=.02,finest_two_work_relative_change_lt=.02)
    admission=dict(schema_version='native-contact-probe-1',scope=__doc__,execution_mode='isolated_owned_worker_per_protocol_and_profile',
        graph_capture_substeps=2,protocols=[protocol_spec(p) for p in PROTOCOL_IDS],profiles=[dict(substeps=s,iterations=i) for s,i in PROFILES],
        input_batch_sha256=hashlib.sha256(raw).hexdigest(),source_sha256=hashes,runtime=runtime,runtime_source_sha256=runtime_hashes,
        baseline_prerequisite_sha256=sha(out/'baseline-prerequisite.json'),
        baseline_probe=str(baseline_root.relative_to(ROOT)),baseline_traces=baseline,baseline_replay_tolerances=dict(TOLERANCES),
        fixed_contact_stiffness_N_per_m=1e6,acceptance=acceptance,created_utc=datetime.now(timezone.utc).isoformat(),
        physical_motion_changed_explicitly=True,material_contact_unchanged=True,all_initial_contact_work_retained=True)
    save(out/'admission.json',admission)
    result=dict(status='failed_incomplete',scope=__doc__,protocol_profiles=[],source_sha256=hashes,
        full_native_lab_qualified=False,qualified_protocol_ids=[],material_empirically_validated=False)
    try:
        wait_for_owner(args.after_owner_record,on_observation=lambda v:save(out/'dependency.json',v))
        prior=json.loads((baseline_root/'qualification.json').read_bytes())
        if not prior.get('checks',{}).get('all_seven_isolated_workers_completed_cleanly') or not prior['checks'].get('actual_eight_substep_baseline_replay_equivalent'):
            raise ValueError('Graph2 software/runtime baseline must complete and reproduce actual prior traces before changing physical control')
        if sha(baseline_root/'loaded-inputs.json')!=admission['input_batch_sha256']:raise ValueError('Graph2 baseline used different loaded physical inputs')
        verify(out)
        with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock') as lease:
            save(out/'gpu-lease.json',lease.metadata())
            for pid in PROTOCOL_IDS:
                for s,i in PROFILES:
                    name=worker_name(pid,s,i)
                    command=[sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),'--worker','--output',str(out),
                        '--protocol',pid,'--substeps',str(s),'--iterations',str(i)]
                    owner=run_owned(command,out/'owned-workers'/name,cwd=ROOT,lease=lease)
                    owner_path=out/'owned-workers'/name/'owner.json'
                    clean=owner.get('status')=='exited' and owner.get('returncode')==0 and not owner.get('termination_signal') and not owner.get('interruption_signal')
                    row=dict(protocol_id=pid,substeps=s,iterations=i,worlds=[],worker_receipt=str(owner_path.relative_to(out)),
                        worker_sha256=sha(owner_path),worker_clean_exit=bool(clean))
                    result['protocol_profiles'].append(row)
                    if owner.get('interruption_signal'):raise KeyboardInterrupt('Owned diagnostic explicitly interrupted')
                    if clean:
                        batch=json.loads((out/name/'batch.json').read_bytes())
                        for value in batch['results']:
                            trace_path=Path(value['trace_artifact']);trace=json.loads(trace_path.read_bytes())
                            account_path=trace_path.with_name('substep-accounting.json');account=json.loads(account_path.read_bytes())
                            if sha(trace_path)!=value['trace_sha256'] or sha(account_path)!=value['substep_accounting_sha256']:
                                raise ValueError('Raw acquisition trace binding failed')
                            if sha(Path(trace['substep_state_artifact']['path']))!=trace['substep_state_artifact']['sha256']:
                                raise ValueError('Retained every-substep native state bytes changed')
                            row['worlds'].append(summarize_world(value,trace,account))
                    else:row.update(status='failed_runtime',returncode=owner.get('returncode'),termination_signal=owner.get('termination_signal'))
                    save(out/'progress.json',result)
        checks=dict(all_eight_isolated_workers_completed_cleanly=len(result['protocol_profiles'])==len(PROTOCOL_IDS)*len(PROFILES)
            and all(r['worker_clean_exit'] and len(r['worlds'])==2 for r in result['protocol_profiles']))
        baseline_replay=[]
        for item in baseline:
            current=out/worker_name('original-linear',item['substeps'],item['iterations'])/f"job-{item['world']}"/'spatial-trace.json'
            comparison=compare_trace_replay(json.loads((out/item['copied_path']).read_bytes()),json.loads(current.read_bytes()))
            baseline_replay.append(dict(substeps=item['substeps'],iterations=item['iterations'],world=item['world'],comparison=comparison))
        result['baseline_replay']=baseline_replay
        checks['original_motion_reproduces_graph2_baselines']=all(r['comparison']['status']=='passed' for r in baseline_replay)
        checks['sources_unchanged']=all(sha(ROOT/n)==h for n,h in hashes.items())
        checks['original_inputs_unchanged']=sha(args.input_batch)==admission['input_batch_sha256']
        protocol_checks={}
        if checks['all_eight_isolated_workers_completed_cleanly']:
            for pid in PROTOCOL_IDS:
                coarse,fine=[r for r in result['protocol_profiles'] if r['protocol_id']==pid]
                gates={}
                for world in range(2):
                    gates[f'both_profiles_pass_unchanged_gates:world-{world}']=coarse['worlds'][world]['accepted'] and fine['worlds'][world]['accepted']
                    for key in ('energy_J','reaction_N','work_J'):
                        gates[f'finest_pair_converges:world-{world}:{key}']=abs(coarse['worlds'][world][key]/fine['worlds'][world][key]-1)<.02
                protocol_checks[pid]=gates
        prerequisite_ok=all(checks.values())
        qualified=[pid for pid in PROTOCOL_IDS if prerequisite_ok and protocol_checks.get(pid) and all(protocol_checks[pid].values())]
        result.update(status='passed' if qualified else 'failed_checks',checks=checks,protocol_checks=protocol_checks,qualified_protocol_ids=qualified,
            sources_unchanged=all(sha(ROOT/n)==h for n,h in hashes.items()),original_inputs_unchanged=sha(args.input_batch)==admission['input_batch_sha256'])
        verify(out)
    except BaseException as exc:
        result.update(status='failed_runtime',error=repr(exc),qualified_protocol_ids=[]);raise
    finally:save(out/'qualification.json',result)
    print(json.dumps(result,indent=2));return 0 if result['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
