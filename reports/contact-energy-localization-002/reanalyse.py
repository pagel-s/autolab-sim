"""Report-only independent107 endpoint arithmetic; never launches physics."""
from pathlib import Path
import hashlib,json,sys,time
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
PROBE=ROOT/'reports/native-contact-protocol-probe-001'
REVIEW=ROOT/'reports/native-contact-protocol-independent-review-001/assessment.json'
INPUTS={}
def sha(path):
 with Path(path).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def capture(path):
 path=Path(path).resolve();name=str(path.relative_to(ROOT));INPUTS[name]=sha(path);return path
review=json.loads(capture(REVIEW).read_bytes())
assert review['status']=='passed' and review['raw_integrity_verified'] is True and review['force_history_acquisition_qualified'] is False and review['qualified_protocol_ids']==[]
assert len(review['checks'])==198 and all(c['passed'] for c in review['checks'])
for name in ['labenv/spatial_process_protocol_v1.py','labenv/spatial_protocol_kernels_v1.py','labenv/spatial_fem.py',
 'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/_src/solvers/vbd/particle_vbd_kernels.py',
 'vendor/IsaacLab-Arena/.venv/lib/python3.12/site-packages/newton/_src/solvers/vbd/rigid_vbd_kernels.py']:
 capture(ROOT/name)
started=time.monotonic();rows=[];checks=[]
def check(name,value):
 checks.append(dict(name=name,passed=bool(value)))
 if not value:raise ValueError(name)
def add(p):
 capture(p);check('same112_raw_pin:'+str(p.relative_to(PROBE)),INPUTS[str(p.relative_to(ROOT))]==review['raw_artifact_sha256'][str(p.relative_to(ROOT))])
def endpoint_geometry(a,w):
 q=a['node_q_m'][:,w*216:(w+1)*216];rad=a['particle_radius_m'][w*216:(w+1)*216]
 lower,upper=2*w,2*w+1
 low=(a['body_q'][:,lower,2]+np.float32(.003)).astype(np.float32)
 high=(a['body_q'][:,upper,2]-np.float32(.003)).astype(np.float32)
 dl=np.maximum(-((q[:,:,2]-low[:,None])-rad[None]),np.float32(0))
 du=np.maximum(-((high[:,None]-q[:,:,2])-rad[None]),np.float32(0))
 return dl.astype(float),du.astype(float)
def constitutive(rest,q,tets,E,nu):
 r=rest[tets];dm=np.swapaxes(r[:,1:]-r[:,:1],1,2);iv=np.linalg.inv(dm);vol=np.abs(np.linalg.det(dm))/6
 mu=E/(2*(1+nu));lam=E*nu/((1+nu)*(1-2*nu))+mu
 n=len(q);U=np.empty(n);work=np.empty(n);damp=np.empty(n);metric=np.empty(n);prev=np.broadcast_to(np.eye(3),(len(tets),3,3)).copy();total=0.;totald=0.;totalm=0.
 for start in range(0,n,64):
  pos=q[start:start+64,tets];F=np.swapaxes(pos[:,:,1:]-pos[:,:,:1],2,3)@iv[None]
  J=np.linalg.det(F);delta=J-1
  U[start:start+len(F)]=np.sum(vol[None]*(.5*mu*(np.sum(F*F,axis=(2,3))-3)-mu*delta+.5*lam*delta*delta),axis=1)
  previous=np.concatenate([prev[None],F[:-1]],axis=0);dF=F-previous
  cof=np.stack([np.cross(F[:,:,:,1],F[:,:,:,2]),np.cross(F[:,:,:,2],F[:,:,:,0]),np.cross(F[:,:,:,0],F[:,:,:,1])],axis=3)
  P=mu*F+(lam*(J-1)-mu)[:,:,None,None]*cof
  oldJ=np.linalg.det(previous)
  oldcof=np.stack([np.cross(previous[:,:,:,1],previous[:,:,:,2]),np.cross(previous[:,:,:,2],previous[:,:,:,0]),np.cross(previous[:,:,:,0],previous[:,:,:,1])],axis=3)
  oldP=mu*previous+(lam*(oldJ-1)-mu)[:,:,None,None]*oldcof
  dU=np.sum(.5*(P+oldP)*dF*vol[None,:,None,None],axis=(1,2,3))
  work[start:start+len(F)]=total+np.cumsum(dU);total=work[start+len(F)-1]
  C=np.swapaxes(F,2,3)@F;oldC=np.swapaxes(previous,2,3)@previous;dC=C-oldC
  # Explicit source-law endpoint approximation, not actual per-iteration work.
  law=2*.2*(F@dC)
  dw=np.sum(law*dF*vol[None,:,None,None],axis=(1,2,3))
  damps=np.sum(.2*dC*dC*vol[None,:,None,None],axis=(1,2,3))
  damp[start:start+len(F)]=totald+np.cumsum(dw);totald=damp[start+len(F)-1]
  metric[start:start+len(F)]=totalm+np.cumsum(damps);totalm=metric[start+len(F)-1]
  prev=F[-1].copy()
 return U,work,damp,metric
for protocol in ('original-linear','slower-linear','slowest-linear','seated-smooth'):
 for substeps in (32,64):
  folder=PROBE/f'{protocol}-substeps-{substeps}-iterations-96';add(folder/'batch.json');add(folder/'substep-states.npz');add(folder/'initial-states.npz')
  batch=json.loads((folder/'batch.json').read_bytes());dt=1/(60*substeps);spec=batch['loading_protocol']
  with np.load(folder/'substep-states.npz',allow_pickle=False)as saved:a={k:saved[k]for k in saved.files}
  n=len(a['node_q_m']);t=(np.arange(n)+1)*dt;drive_t=np.arange(n)*dt
  check('fixed_penalty:'+folder.name,np.all(a['penalty_min_N_m'][a['contact_count']>0]==1e6) and np.all(a['penalty_max_N_m'][a['contact_count']>0]==1e6))
  check('axis_aligned_stationary_lower_and_fixed_margins:'+folder.name,np.all(a['shape_margin_m']==0) and np.all(a['body_q'][:,:,3:]==[0,0,0,1]))
  savedseries={}
  for w,job in enumerate(batch['inputs']):
   lo,hi=w*216,(w+1)*216;upper=2*w+1
   add(folder/f'job-{w}/spatial-trace.json');add(folder/f'job-{w}/substep-accounting.json')
   trace=json.loads((folder/f'job-{w}/spatial-trace.json').read_bytes())
   q=a['node_q_m'][:,lo:hi].astype(float);v=a['node_qd_m_s'][:,lo:hi].astype(float);m=a['particle_mass_kg'][lo:hi].astype(float);rest=a['rest_positions_m'][lo:hi].astype(float);tets=a['tetrahedra'][w*625:(w+1)*625]-lo
   U,internal,damping,metric=constitutive(rest,q,tets,job['young_pa'],job['poisson']);damping/=dt;metric/=dt
   K=.5*np.einsum('n,snc,snc->s',m,v,v);oldv=np.concatenate([a['initial_node_qd_m_s'][None,lo:hi].astype(float),v[:-1]],axis=0)
   inertia=np.cumsum(.5*np.einsum('n,snc,snc->s',m,v-oldv,v-oldv))
   z=a['body_q'][:,upper,2].astype(float);oldz=np.r_[a['initial_body_q'][upper,2],z[:-1]];dz=oldz-z
   F=a['body_f'][:,upper,2].astype(float);oldF=np.r_[0,F[:-1]]
   W=np.cumsum(.5*(F+oldF)*dz);left=np.cumsum(oldF*dz);right=np.cumsum(F*dz)
   dl,du=endpoint_geometry(a,w);Fn=1e6*du.sum(1);geoU=.5e6*np.sum(dl*dl+du*du,axis=1)
   geoW=np.cumsum(.5*(Fn+np.r_[0,Fn[:-1]])*dz)
   savedU=a['contact_potential_J'][:,w].astype(float)
   sparse=np.asarray([(frame['frame']+1)*substeps-1 for frame in trace['frames']],dtype=int)
   check(f'independent_elastic_matches_sparse:{folder.name}:{w}',np.allclose(U[sparse],[f['energy_J']for f in trace['frames']],rtol=2e-8,atol=1e-11))
   check(f'independent_work_matches_raw:{folder.name}:{w}',np.allclose(W,a['work_J'][:,w],rtol=2e-5,atol=2e-8))
   hold=np.flatnonzero((drive_t>=spec['hold_sample_window_s'][0])&(drive_t<=spec['hold_sample_window_s'][1]));h=int(hold[-1])
   first=int(np.flatnonzero(F>.01)[0]);load_end=int(np.flatnonzero(drive_t>=spec['hold_start_s'])[0]);endhold=int(np.flatnonzero(drive_t>=spec['hold_end_s'])[0]);R=W-U-K-savedU
   oldq=np.concatenate([a['initial_node_q_m'][None,lo:hi].astype(float),q[:-1]],axis=0);dxy=np.linalg.norm(q[:,:,:2]-oldq[:,:,:2],axis=2)
   # Geometric all-node endpoint Coulomb bound. Membership/history incomplete.
   friction=np.cumsum(.05*1e6*np.sum((dl+du)*dxy,axis=1))
   actual_height=np.ptp(q[:,:,2],axis=1);strain=(np.ptp(rest[:,2])-actual_height)/np.ptp(rest[:,2])
   maxforce=int(np.argmax(F));sparse_trace=json.loads((folder/f'job-{w}/substep-accounting.json').read_bytes())
   holdrow=review['per_protocol'][protocol]['profiles'][0 if substeps==32 else 1]['worlds'][w]
   checkpoints=[]
   for name,index in [('before_contact',max(first-1,0)),('first_contact',first),('load_end',load_end),('hold_scored',h),('return_start',endhold),('final',n-1)]:
    checkpoints.append(dict(name=name,index=index,acquisition_time_s=float(t[index]),drive_time_s=float(drive_t[index]),platen_z_m=float(z[index]),force_N=float(F[index]),elastic_J=float(U[index]),work_J=float(W[index]),kinetic_J=float(K[index]),contact_potential_J=float(savedU[index]),unaccounted_J=float(R[index])))
   trajectory_phase=[]
   for lower,upper_fraction in zip([0.,.25,.5,.75],[.25,.5,.75,1.]):
    # Fractions of observed contact-to-final platen travel, not edited integration start.
    travel=z[first]-z;target=z[first]-z[load_end];mask=(np.arange(n)>=first)&(np.arange(n)<=load_end)&(travel>=lower*target)&(travel<=upper_fraction*target)
    if not mask.any():continue
    ids=np.flatnonzero(mask);a0=max(int(ids[0])-1,0);b0=int(ids[-1])
    trajectory_phase.append(dict(contact_to_final_travel_fraction=[lower,upper_fraction],start_time_s=float(t[a0]),end_time_s=float(t[b0]),delta_work_J=float(W[b0]-W[a0]),delta_elastic_J=float(U[b0]-U[a0]),delta_unaccounted_J=float(R[b0]-R[a0])))
   row=dict(protocol=protocol,substeps=substeps,world=w,specimen_id=job['specimen_id'],hold=dict(
    elapsed_drive_s=float(drive_t[h]),energy_J=float(U[h]),work_J=float(W[h]),work_energy_ratio=float(W[h]/U[h]),previous112_energy_J=holdrow['energy_J'],previous112_work_J=holdrow['work_J'],
    contact_potential_J=float(savedU[h]),kinetic_J=float(K[h]),unaccounted_J=float(R[h]),
    left_quadrature_work_J=float(left[h]),right_quadrature_work_J=float(right[h]),quadrature_span_over_gap=float(abs(right[h]-left[h])/abs(R[h])),
    geometric_normal_work_J=float(geoW[h]),geometric_normal_work_difference_J=float(geoW[h]-W[h]),
    internal_trapezoid_virtual_work_J=float(internal[h]),internal_minus_elastic_J=float(internal[h]-U[h]),
    endpoint_material_damping_law_work_J=float(damping[h]),positive_metric_damping_surrogate_J=float(metric[h]),
    endpoint_bdf1_inertial_numerical_term_J=float(inertia[h]),geometric_Coulomb_endpoint_upper_bound_J=float(friction[h]),
    actual_specimen_strain=float(strain[h]),radius_inclusive_control_strain=.08,
    actual_specimen_com_change_m=float(np.dot(m,q[h,:,2]-rest[:,2])/m.sum()),
    earth_gravity_counterfactual_potential_change_J=float(9.81*np.dot(m,q[h,:,2]-rest[:,2])),actual_gravity_potential_change_J=0.),
    maximum_kinetic_J=float(K.max()),maximum_contact_potential_J=float(savedU.max()),
    geometric_contact_potential_max_disagreement_J=float(abs(geoU-savedU).max()),
    geometric_normal_force_max_difference_N=float(abs(Fn-F).max()),geometric_normal_force_RMS_difference_N=float(np.sqrt(np.mean((Fn-F)**2))),
    maximum_internal_work_energy_disagreement_J=float(abs(internal-U).max()),
    maximum_force_N=float(F[maxforce]),maximum_force_time_s=float(t[maxforce]),checkpoints=checkpoints,load_travel_quarters=trajectory_phase,
    final_net_work_J=float(W[-1]),final_energy_J=float(U[-1]),final_unaccounted_J=float(R[-1]),legacy_force_history_qualified=False,qualified=False)
   rows.append(row)
   for name,value in [('time_s',t),('drive_time_s',drive_t),('elastic_J',U),('work_J',W),('kinetic_J',K),('contact_potential_J',savedU),('normal_geometric_force_N',Fn),('normal_geometric_work_J',geoW),('unaccounted_J',R),('internal_virtual_work_J',internal),('endpoint_material_damping_work_J',damping),('BDF1_inertial_endpoint_term_J',inertia)]:savedseries[f'world{w}_{name}']=value
  np.savez_compressed(OUT/(folder.name+'-derived.npz'),**savedseries)
  print(folder.name,'done',flush=True)
unchanged=all(sha(ROOT/name)==value for name,value in INPUTS.items());check('all_consumed_originals_unchanged',unchanged)
result=dict(schema_version='contact-energy-localization-1',status='diagnostic_complete',raw_integrity_reference=str(REVIEW.relative_to(ROOT)),rows=rows,checks=checks,input_sha256=INPUTS,
 cpu_runtime=dict(python=sys.version,numpy=np.__version__),wall_seconds=time.monotonic()-started,
 new_physics_steps=0,new_model_calls=0,GPU_used=False,qualified_protocol_ids=[],force_acquisition_qualified=False,material_fidelity_qualified=False,
 limits=json.loads((OUT/'analysis-spec.json').read_bytes())['limits'])
result['analysis_source_sha256']=sha(Path(__file__));result['analysis_spec_sha256']=sha(OUT/'analysis-spec.json')
result['derived_artifact_sha256']={p.name:sha(p)for p in OUT.glob('*-derived.npz')}
(OUT/'assessment.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
print('DONE',len(rows),len(checks),result['wall_seconds'])
