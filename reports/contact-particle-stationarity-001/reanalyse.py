"""Bounded endpoint stationarity diagnostic from frozen107 original64 world0.

No native runtime import, new physics, solver-call, source/input mutation or force
qualification. Float64 declared-law gradients are not retained VBD iteration
forces. Geometry-only contact membership and unobserved flags/history are limits.
"""
from pathlib import Path
import hashlib,json,math,time
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
CASE=ROOT/'reports/native-contact-protocol-probe-001/original-linear-substeps-64-iterations-96'
inputs={};checks=[]
def sha(path):
 with Path(path).open('rb')as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def capture(path):
 path=Path(path).resolve();inputs[str(path.relative_to(ROOT))]=sha(path);return path
def check(name,value):
 checks.append(dict(name=name,passed=bool(value)))
 if not value:raise ValueError(name)
started=time.monotonic();batch=json.loads(capture(CASE/'batch.json').read_bytes());job=batch['inputs'][0]
for name in ['labenv/spatial_process_protocol_v1.py','labenv/spatial_protocol_kernels_v1.py',
 'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/_src/sim/builder.py',
 'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/_src/solvers/vbd/solver_vbd.py',
 'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/_src/solvers/vbd/particle_vbd_kernels.py',
 'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/_src/solvers/vbd/rigid_vbd_kernels.py']:
 capture(ROOT/name)
with np.load(capture(CASE/'substep-states.npz'),allow_pickle=False)as data:a={k:data[k]for k in data.files}
dt=1/(60*64);end=round(1.05/dt);s=end+1
q=a['node_q_m'][:s,:216].astype(float);v=a['node_qd_m_s'][:s,:216].astype(float);initial=a['initial_node_q_m'][:216].astype(float)
previous=np.concatenate([initial[None],q[:-1]]);oldv=np.concatenate([a['initial_node_qd_m_s'][None,:216],v[:-1]])
mass=a['particle_mass_kg'][:216].astype(float);rest=a['rest_positions_m'][:216].astype(float);tet=a['tetrahedra'][:625]
check('all216_actual_nodal_masses_positive',mass.shape==(216,) and np.isfinite(mass).all() and np.all(mass>0))
check('actual_nodal_BDF1_history',np.allclose(v,(q-previous)/dt,rtol=2e-5,atol=2e-8))
check('no_node_geometrically_pinned_over_whole_observed_interval',np.all(np.linalg.norm(q-initial[None],axis=2).max(axis=0)>1e-6))
R=rest[tet];Dm=np.stack([R[:,i]-R[:,0]for i in (1,2,3)],axis=2);inv=np.linalg.inv(Dm);volume=np.abs(np.linalg.det(Dm))/6
mu=job['young_pa']/(2*(1+job['poisson']));lam=job['young_pa']*job['poisson']/((1+job['poisson'])*(1-2*job['poisson']))+mu

def law(positions):
 p=positions[tet];Ds=np.stack([p[:,i]-p[:,0]for i in (1,2,3)],axis=2);F=Ds@inv;J=np.linalg.det(F)
 cof=np.stack([np.cross(F[:,:,1],F[:,:,2]),np.cross(F[:,:,2],F[:,:,0]),np.cross(F[:,:,0],F[:,:,1])],axis=2)
 P=mu*F+(lam*(J-1)-mu)[:,None,None]*cof
 G=(P@np.swapaxes(inv,1,2))*volume[:,None,None]
 force=np.zeros((216,3))
 for c,val in enumerate([G.sum(axis=2),-G[:,:,0],-G[:,:,1],-G[:,:,2]]):np.add.at(force,tet[:,c],val)
 density=.5*mu*(np.sum(F*F,axis=(1,2))-3)-mu*(J-1)+.5*lam*(J-1)**2
 return force,float(np.dot(volume,density)),F

elastic=np.empty_like(q);damping=np.empty_like(q);energy=np.empty(s)
lastF=np.broadcast_to(np.eye(3),(625,3,3)).copy()
for i in range(s):
 fel,U,F=law(q[i]);elastic[i]=fel;energy[i]=U
 Cdot=(np.swapaxes(F,1,2)@F-np.swapaxes(lastF,1,2)@lastF)/dt
 Pdamp=2*.2*(F@Cdot)
 G=(Pdamp@np.swapaxes(inv,1,2))*volume[:,None,None];fd=np.zeros((216,3))
 for c,val in enumerate([G.sum(axis=2),-G[:,:,0],-G[:,:,1],-G[:,:,2]]):np.add.at(fd,tet[:,c],val)
 damping[i]=fd;lastF=F
 check('translation_invariance_elastic' if i==0 else 'elastic_net_force_roundoff:'+str(i),np.linalg.norm(fel.sum(axis=0))<1e-9)

radius=a['particle_radius_m'][None,:216].astype(float)
upper=(a['body_q'][:s,1,2]-np.float32(.003)).astype(float);lower=(a['body_q'][:s,0,2]+np.float32(.003)).astype(float)
old_upper=np.r_[float(np.float32(a['initial_body_q'][1,2]-np.float32(.003))),upper[:-1]]
old_lower=np.r_[float(np.float32(a['initial_body_q'][0,2]+np.float32(.003))),lower[:-1]]
dlower=np.maximum(radius-(q[:,:,2]-lower[:,None]),0.);dupper=np.maximum(radius-(upper[:,None]-q[:,:,2]),0.)
normal=np.zeros_like(q);normal[:,:,2]=1e6*(dlower-dupper)
dq=q-previous
# Exact regularized tangential law under the declared flat-normal/all-node model.
tangent=dq[:,:,:2];mag=np.linalg.norm(tangent,axis=2);epsilon=.01*dt;scale=np.zeros_like(mag)
slip=mag>epsilon;stick=(mag>0)&~slip;scale[slip]=1/mag[slip];scale[stick]=(2-mag[stick]/epsilon)/epsilon
friction=np.zeros_like(q);friction[:,:,:2]=-tangent*(.05*1e6*(dlower+dupper)*scale)[:,:,None]
legacy_damping=np.zeros_like(q);legacy_damping[:,:,2]=np.where(dlower>0,-.001/dt*np.minimum(dq[:,:,2],0),0)+np.where(dupper>0,.001/dt*np.minimum(-dq[:,:,2],0),0)
# Alternative history uses retained preceding platen poses. This is a hypothesis,
# not an assertion that every VBD iteration consumed this missing107 history.
pre_damping=np.zeros_like(q)
pre_damping[:,:,2]=np.where(dlower>0,-.001/dt*np.minimum(dq[:,:,2]-(lower-old_lower)[:,None],0),0)+np.where(dupper>0,.001/dt*np.minimum(-(dq[:,:,2]-(upper-old_upper)[:,None]),0),0)
inertia=mass[None,:,None]*(v-oldv)/dt
r_normal=normal+elastic+damping-inertia
r_legacy=r_normal+friction+legacy_damping
r_prepose=r_normal+friction+pre_damping
# Upper-only reconstruction compares sign-consistent normal+damping against
# raw107 body reaction. No force/channel qualification follows.
rawF=a['body_f'][:s,1,2].astype(float)
recovered_upper=np.sum(1e6*dupper+np.where(dupper>0,-.001/dt*np.minimum(-dq[:,:,2],0),0),axis=1)
upper_error=float(np.max(abs(rawF-recovered_upper)))
first=int(np.flatnonzero(rawF>.01)[0]);peak=int(np.argmax(rawF[:round(.515/dt)]));quarter=round(.5052083333333334/dt)-1
sample_ids=sorted(set([first-1,first,peak,round(.45/dt)-1,round(.48/dt)-1,quarter,round(.7/dt),end]))
finite_differences=[]
for i in [peak,end]:
 for node in [14,122,194]:
  for axis in range(3):
   eps=1e-7;plus=q[i].copy();minus=q[i].copy();plus[node,axis]+=eps;minus[node,axis]-=eps
   numerical=-(law(plus)[1]-law(minus)[1])/(2*eps);analytic=elastic[i,node,axis]
   error=abs(numerical-analytic);finite_differences.append(dict(step=i,node=node,axis=axis,numerical_force_N=numerical,analytic_force_N=float(analytic),absolute_error_N=float(error)))
   check(f'finite_difference_elastic_gradient:{i}:{node}:{axis}',error<2e-6)

terms=dict(elastic=elastic,metric_damping=damping,normal_contact=normal,legacy_contact_damping=legacy_damping,
 retained_prepose_contact_damping=pre_damping,regularized_friction=friction,BDF1_inertia=inertia,
 residual_normal=r_normal,residual_legacy=r_legacy,residual_retained_prepose=r_prepose)
work={name:np.cumsum(np.sum(force*dq,axis=(1,2)))for name,force in terms.items()}
# Trapezoidal nodal normal work and endpoint internal work have different
# discretizations. Report both; do not force them into an equality.
oldnormal=np.concatenate([np.zeros((1,216,3)),normal[:-1]],axis=0)
work['normal_contact_trapezoid']=np.cumsum(np.sum(.5*(normal+oldnormal)*dq,axis=(1,2)))
rows=[]
for i in sample_ids:
 residual=r_legacy[i];rms=float(np.sqrt(np.mean(residual[:,2]**2)));top=np.argsort(abs(residual[:,2]))[-8:][::-1]
 row=dict(index=i,drive_time_s=i*dt,acquisition_time_s=(i+1)*dt,raw_upper_reaction_N=float(rawF[i]),
  elastic_energy_J=float(energy[i]),z_residual_RMS_N=rms,z_residual_max_N=float(abs(residual[:,2]).max()),
  z_residual_sum_N=float(residual[:,2].sum()),vector_residual_l2_N=float(np.linalg.norm(residual)),
  force_norms_N={name:dict(maximum_particle_vector=float(np.linalg.norm(force[i],axis=1).max()),vector_l2=float(np.linalg.norm(force[i])),z_sum=float(force[i,:,2].sum()))for name,force in terms.items()},
  cumulative_endpoint_work_J={name:float(series[i])for name,series in work.items()},
  largest_z_residual_particles=[dict(node=int(node),rest_position_m=rest[node].tolist(),position_m=q[i,node].tolist(),mass_kg=float(mass[node]),
   z_forces_N={name:float(force[i,node,2])for name,force in terms.items()})for node in top])
 rows.append(row)
window=np.arange(round(.43/dt),round(.515/dt)+1)
np.savez_compressed(OUT/'endpoint-forces.npz',indices=window,drive_time_s=window*dt,q_m=q[window],qd_m_s=v[window],mass_kg=mass,rest_positions_m=rest,
 **{name+'_N':force[window]for name,force in terms.items()})
np.savez_compressed(OUT/'work-series.npz',drive_time_s=np.arange(s)*dt,elastic_energy_J=energy,
 **{name+'_J':series for name,series in work.items()},z_residual_RMS_N=np.sqrt(np.mean(r_legacy[:,:,2]**2,axis=1)))
check('all_original_bytes_unchanged',all(sha(ROOT/name)==expected for name,expected in inputs.items()))
result=dict(schema_version='contact-particle-stationarity-1',status='endpoint_diagnostic_complete',case='original-linear-substeps-64-iterations-96',world=0,steps_observed=s,dt_s=dt,
 rows=rows,checks=checks,input_sha256=inputs,source_sha256=sha(Path(__file__)),wall_seconds=time.monotonic()-started,
 finite_difference_checks=finite_differences,reconstructed_upper_force_max_difference_N=upper_error,
 observed_masses=dict(count=len(mass),minimum_kg=float(mass.min()),maximum_kg=float(mass.max()),sum_kg=float(mass.sum()),zero_count=int(np.count_nonzero(mass==0))),
 inverse_mass=dict(actual_readback_retained=False,source_assignment='model.particle_inv_mass.assign(1/masses)',source_implied_zero_count=0,
  limitation='Actual107 inverse-mass array and particle flags were not retained. All216 observed masses are positive and all216 nodes move; source uses default unfixed active particles.'),
 constraints=dict(actual_particle_flags_retained=False,builder_grid_fix_left=False,builder_grid_fix_right=False,builder_grid_fix_top=False,builder_grid_fix_bottom=False,
  source_self_contact_enabled=False,source_truncation_when_self_contact_false='truncation_ts=1, max_displacement=inf',
  material_surface_skin_and_bending='Builder defaults zero; no extra membrane/edge stiffness assigned by107 source',actual_per_iteration_constraints_retained=False),
 differences='Declared-law endpoint force residuals use float64 rest geometry and material parameters. They are not direct SDK per-iteration residuals; actual rest-inverse/material/flags/contact-membership histories are not in107.',
 new_physics_steps=0,new_model_calls=0,GPU_used=False,force_acquisition_qualified=False,qualified_protocol_ids=[],causal_explanation_qualified=False)
result['artifact_sha256']={p.name:sha(p)for p in OUT.glob('*.npz')}
(OUT/'assessment.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print(result['status'],len(checks),upper_error,result['wall_seconds'])
for row in rows:print(row['drive_time_s'],row['raw_upper_reaction_N'],row['z_residual_RMS_N'],row['z_residual_max_N'],row['cumulative_endpoint_work_J']['residual_legacy'])
