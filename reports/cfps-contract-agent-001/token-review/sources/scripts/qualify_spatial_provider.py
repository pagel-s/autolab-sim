"""Qualify reusable batched 3D instrument jobs inside the actual Isaac runtime.

Checks coexistence with a live PhysX body, matching rectangular geometry/mass,
independent Newton worlds and a separate single-world reference. Does not qualify
robot delivery, room loading or a complete scientific workflow.
"""
import argparse
import hashlib
import json
from pathlib import Path
import signal
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=False)
    files=[Path(__file__),ROOT/'labenv/spatial_process.py',ROOT/'labenv/spatial_process_kernels.py',ROOT/'labenv/spatial_fem.py']
    for p in files:(out/p.name).write_bytes(p.read_bytes())
    report=dict(status='waiting_for_gpu_lease',scope=__doc__,checks=[],source_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files})
    def save():
        tmp=out/'qualification.tmp';tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(out/'qualification.json')
    def interrupt(*_):raise KeyboardInterrupt('Spatial provider qualification interrupted')
    signal.signal(signal.SIGINT,interrupt);signal.signal(signal.SIGTERM,interrupt);watch_owning_parent()
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock');app=None
    try:
        save();lease.acquire();report.update(status='initializing',gpu_lease=lease.metadata());save()
        from isaaclab.app import AppLauncher
        app=AppLauncher(headless=True).app
        signal.signal(signal.SIGINT,interrupt);signal.signal(signal.SIGTERM,interrupt)
        import numpy as np
        import isaaclab.sim as sim_utils
        from isaaclab.assets import RigidObject,RigidObjectCfg
        from labenv.spatial_process import solve_jobs
        sim=sim_utils.SimulationContext(sim_utils.SimulationCfg(dt=1/240,device='cuda:0'))
        body=RigidObject(RigidObjectCfg(prim_path='/World/CoexistenceBody',
            spawn=sim_utils.CuboidCfg(size=(.1,.1,.1),rigid_props=sim_utils.RigidBodyPropertiesCfg(),collision_props=sim_utils.CollisionPropertiesCfg(),mass_props=sim_utils.MassPropertiesCfg(mass=.5)),
            init_state=RigidObjectCfg.InitialStateCfg(pos=(0.,0.,1.))))
        sim.reset()
        def advance():
            for _ in range(24):body.write_data_to_sim();sim.step(render=False);body.update(1/240)
        advance();before=body.data.root_pose_w.torch.cpu().numpy().copy()
        job=dict(specimen_id='rectangular-a',dimensions_m=[.035,.03,.04],mass_kg=.008,young_pa=50000.,poisson=.3,max_strain=.25,cells=5)
        other={**job,'specimen_id':'rectangular-b','young_pa':100000.}
        report['status']='running';save()
        batch=solve_jobs([job,other],out/'batch');unchanged=body.data.root_pose_w.torch.cpu().numpy().copy()
        single=solve_jobs([job],out/'single')
        advance();after=body.data.root_pose_w.torch.cpu().numpy().copy()
        raw_batch=json.loads((out/'batch/batch.json').read_text());raw_single=json.loads((out/'single/batch.json').read_text())
        checks=[('actual_isaac_gpu_context',str(sim.device)=='cuda:0'),
            ('actual_physx_body_continues_after_newton',np.array_equal(before,unchanged) and after[0,2]<before[0,2]-.01),
            ('two_distinct_native_newton_worlds',raw_batch['newton_world_count']==2 and set(raw_batch['world_ids'])=={0,1}),
            ('all_jobs_within_bounded_numerical_domain',all(r['within_declared_domain'] for r in batch+single)),
            ('rectangular_geometry_and_identity_preserved',all(r['dimensions_m']==[.035,.03,.04] and r['specimen_id']==j['specimen_id'] for r,j in zip(batch,[job,other]))),
            ('doubled_modulus_response',abs(batch[1]['hold_reaction_N']/batch[0]['hold_reaction_N']/2-1)<.02),
            ('active_sibling_does_not_change_reference_force',abs(batch[0]['hold_reaction_N']/single[0]['hold_reaction_N']-1)<.002),
            ('active_sibling_does_not_change_reference_energy',abs(batch[0]['elastic_strain_energy_J']/single[0]['elastic_strain_energy_J']-1)<.002)]
        for label,base in [('batch',out/'batch'),('single',out/'single')]:
            data=json.loads((base/'batch.json').read_text())
            checks.append((label+'_actual_sources_frozen',all(hashlib.sha256((base/name).read_bytes()).hexdigest()==sha for name,sha in data['source_sha256'].items())))
            for i,result in enumerate(data['results']):
                path=base/f'job-{i}/spatial-trace.json';raw=path.read_bytes();trace=json.loads(raw)
                checks.append((f'{label}_{i}_trace_bound',result['trace_sha256']==hashlib.sha256(raw).hexdigest()))
                p=trace['rest_positions_m'];extents=np.ptp(np.asarray(p),axis=0)
                checks.append((f'{label}_{i}_same_physical_dimensions',np.allclose(extents,[.035,.03,.04],atol=1e-7)))
                hold=[f for f in trace['frames'] if .85<=f['time_s']<=1.05]
                checks.append((f'{label}_{i}_independent_force_equilibrium',max(abs(f['upper_reaction_N'][2]+f['lower_reaction_N'][2])/abs(f['upper_reaction_N'][2]) for f in hold)<.02))
        report.update(status='passed' if all(p for _,p in checks) else 'failed',checks=[dict(name=n,passed=bool(p)) for n,p in checks],
            results=batch,independent_reference=single,body_before=before.tolist(),body_after=after.tolist(),body_during_process=unchanged.tolist(),
            batch_sha256=hashlib.sha256((out/'batch/batch.json').read_bytes()).hexdigest(),single_sha256=hashlib.sha256((out/'single/batch.json').read_bytes()).hexdigest())
        save();print('SPATIAL NATIVE PROVIDER',report['status'],len(checks),flush=True)
        if report['status']!='passed':raise RuntimeError('Spatial provider qualification failed')
    except BaseException as exc:report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save();raise
    finally:
        save()
        if app is not None:app.close(exit_code=0 if report['status']=='passed' else 1)
        lease.close()


if __name__=='__main__':main()
