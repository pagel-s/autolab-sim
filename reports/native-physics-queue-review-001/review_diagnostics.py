"""Separate reports-only raw review; never imports producer energy/contact helpers."""
from pathlib import Path
import hashlib,json,math
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent
LOC=ROOT/'reports/contact-energy-localization-002';NOR=ROOT/'reports/contact-normal-work-diagnostic-002';PROBE=ROOT/'reports/native-contact-protocol-probe-001'
inputs={};checks=[];rows=[]
def sha(path):
 with Path(path).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
def capture(path):
 path=Path(path).resolve();inputs[str(path.relative_to(ROOT))]=sha(path);return path
def read(path):return json.loads(capture(path).read_bytes())
def check(name,value):
 checks.append(dict(name=name,passed=bool(value)))
 if not value:raise ValueError(name)
a=read(LOC/'assessment.json');b=read(NOR/'assessment.json');old=read(ROOT/'reports/native-contact-protocol-independent-review-001/assessment.json')
check('expected_complete_diagnostic_scope',len(a['rows'])==len(b['rows'])==16 and len(a['checks'])==105 and all(c['passed']for c in a['checks'])
    and a['new_physics_steps']==b['new_physics_steps']==0 and a['force_acquisition_qualified']is False
    and b['force_acquisition_qualified']is False and a['qualified_protocol_ids']==b['qualified_protocol_ids']==[])
check('112_raw_integrity_did_not_qualify_history',old['raw_integrity_verified']is True and old['force_history_acquisition_qualified']is False
    and len(old['checks'])==198 and all(c['passed']for c in old['checks']))
for name,expected in a['input_sha256'].items():check('closed_original:'+name,sha(capture(ROOT/name))==expected)
for name,expected in a['derived_artifact_sha256'].items():check('closed_derived:'+name,sha(capture(LOC/name))==expected)
check('closed_analysis_script',sha(capture(LOC/'reanalyse.py'))==a['analysis_source_sha256'])
check('closed_declared_analysis_spec',sha(capture(LOC/'analysis-spec.json'))==a['analysis_spec_sha256'])
check('closed_normal_identity_script',sha(capture(NOR/'reanalyse.py'))==b['analysis_source_sha256'])
for name,expected in b['input_sha256'].items():check('normal_original:'+name,sha(capture(ROOT/name))==expected)
for index,(summary,normal)in enumerate(zip(a['rows'],b['rows'])):
 key=(summary['protocol'],summary['substeps'],summary['world']);check('own16_identity:'+str(index),key==(normal['protocol'],normal['substeps'],normal['world']))
 protocol,substeps,w=key;folder=PROBE/f'{protocol}-substeps-{substeps}-iterations-96';batch=read(folder/'batch.json');job=batch['inputs'][w]
 with np.load(capture(folder/'substep-states.npz'),allow_pickle=False)as r:
  lo,hi=w*216,(w+1)*216;n=len(r['node_q_m']);dt=1/(60*substeps);t=np.arange(n)*dt
  h=int(np.flatnonzero(t<=batch['loading_protocol']['hold_sample_window_s'][1])[-1]);F=r['body_f'][:,2*w+1,2].astype(float);z=r['body_q'][:,2*w+1,2].astype(float)
  previous_z=np.r_[r['initial_body_q'][2*w+1,2],z[:-1]];previous_F=np.r_[0,F[:-1]]
  increments=.5*(F+previous_F)*(previous_z-z);W=math.fsum(increments[:h+1].tolist())
  q=r['node_q_m'][:,lo:hi].astype(float);v=r['node_qd_m_s'][:,lo:hi].astype(float);mass=r['particle_mass_kg'][lo:hi].astype(float)
  K=.5*math.fsum((mass[:,None]*v[h]**2).ravel().tolist());V=float(r['contact_potential_J'][h,w]);held=summary['hold']
  check('independent_fsum_work:'+str(key),math.isclose(W,held['work_J'],rel_tol=1e-11,abs_tol=1e-12))
  check('independent_hold_kinetic:'+str(key),math.isclose(K,held['kinetic_J'],rel_tol=1e-11,abs_tol=1e-16))
  # Fresh SVD invariant energy at every retained sparse-frame index, plus held sample.
  trace=read(folder/f'job-{w}/spatial-trace.json');ids=sorted({h,*[(f['frame']+1)*substeps-1 for f in trace['frames']]})
  tet=r['tetrahedra'][w*625:(w+1)*625]-lo;rest=r['rest_positions_m'][lo:hi].astype(float);rpos=rest[tet]
  D=np.stack([rpos[:,i]-rpos[:,0]for i in (1,2,3)],axis=2);inverse=np.linalg.inv(D);volume=np.abs(np.linalg.det(D))/6
  mu=job['young_pa']/(2*(1+job['poisson']));lamNH=job['young_pa']*job['poisson']/((1+job['poisson'])*(1-2*job['poisson']))+mu
  energies=[]
  for sample in ids:
   actual=q[sample,tet];ds=np.stack([actual[:,i]-actual[:,0]for i in (1,2,3)],axis=2);grad=ds@inverse
   stretches=np.linalg.svd(grad,compute_uv=False);J=np.linalg.det(grad);density=.5*mu*(np.sum(stretches**2,axis=1)-3)-mu*(J-1)+.5*lamNH*(J-1)**2
   energies.append(math.fsum((volume*density).tolist()))
  with np.load(capture(LOC/(folder.name+'-derived.npz')),allow_pickle=False)as d:
   recorded=d[f'world{w}_elastic_J'][ids];check('independent_SVD_energy_all_sparse:'+str(key),np.allclose(energies,recorded,rtol=1e-8,atol=1e-11))
   check('rest_reference_exact_no_constant_adjustment:'+str(key),np.array_equal(r['initial_node_q_m'][lo:hi],r['rest_positions_m'][lo:hi]) and abs(float(energies[ids.index(h)])-held['energy_J'])<1e-11)
  check('exact_storage_residual:'+str(key),math.isclose(W-held['energy_J']-K-V,held['unaccounted_J'],rel_tol=1e-10,abs_tol=1e-12))
  check('no_history_or_protocol_promotion:'+str(key),summary['legacy_force_history_qualified']is False and summary['qualified']is False and normal['qualified']is False)
  # Reconstruct exact all-node field identity with actual float32-transformed faces.
  qz=q[:,:,2];priorq=np.concatenate([r['initial_node_q_m'][None,lo:hi,2],qz[:-1]])
  radius=r['particle_radius_m'][None,lo:hi].astype(float)
  top=(r['body_q'][:,2*w+1,2]-np.float32(.003)).astype(float);bottom=(r['body_q'][:,2*w,2]+np.float32(.003)).astype(float)
  oldtop=np.r_[float(np.float32(r['initial_body_q'][2*w+1,2]-np.float32(.003))),top[:-1]]
  oldbottom=np.r_[float(np.float32(r['initial_body_q'][2*w,2]+np.float32(.003))),bottom[:-1]]
  d0=radius+bottom[:,None]-qz;d1=radius+qz-top[:,None];p0=radius+oldbottom[:,None]-priorq;p1=radius+priorq-oldtop[:,None]
  l0=np.maximum(d0,0);l1=np.maximum(d1,0);p0p=np.maximum(p0,0);p1p=np.maximum(p1,0)
  nodal=.5e6*np.sum((l0+p0p-l1-p1p)*(qz-priorq),axis=1)
  external=.5e6*(np.sum(l1+p1p,axis=1)*(oldtop-top)+np.sum(l0+p0p,axis=1)*(bottom-oldbottom))
  field=.5e6*np.sum(l0*l0+l1*l1,axis=1);initialfield=.5e6*np.sum(p0p[0]**2+p1p[0]**2)
  correction=.5e6*np.sum((l0+p0p)*(d0-p0)+(l1+p1p)*(d1-p1)-(l0*l0-p0p*p0p+l1*l1-p1p*p1p),axis=1)
  ext=math.fsum(external[:h+1].tolist());node=math.fsum(nodal[:h+1].tolist());cross=math.fsum(correction[:h+1].tolist())
  nh=normal['hold'];check('independent_normal_field_identity:'+str(key),abs(ext-node-(field[h]-initialfield)-cross)<1e-10
    and math.isclose(ext,nh['external_normal_work_J'],rel_tol=1e-10,abs_tol=1e-11)
    and math.isclose(node,nh['nodal_normal_work_J'],rel_tol=1e-10,abs_tol=1e-11)
    and math.isclose(cross,nh['exact_trapezoid_contact_activation_crossing_residual_J'],rel_tol=1e-8,abs_tol=1e-11))
  rows.append(dict(protocol=protocol,substeps=substeps,world=w,work_J=W,hold_energy_J=held['energy_J'],kinetic_J=K,
    work_energy_ratio=W/held['energy_J'],gap_J=W-held['energy_J']-K-V,sparse_SVD_energy_checks=len(ids),
    contact_identity_work_J=ext,contact_identity_crossing_residual_J=cross,force_qualified=False))
check('all_read_originals_still_unchanged',all(sha(ROOT/name)==expected for name,expected in inputs.items()))
record=dict(schema_version='native-physics-diagnostic-review-1',status='raw_arithmetic_reproduced',checks=checks,rows=rows,input_sha256=inputs,
 own_source_sha256=sha(Path(__file__)),force_acquisition_qualified=False,qualified_protocol_ids=[],native_full_lab_qualified=False,new_physics_steps=0,GPU_used=False,
 scope='Separate CPU arithmetic over fixed raw arrays, including SVD elastic invariants and fsum work/normal-field identities. Confirms diagnostic numbers and boundaries, not the missing per-iteration physics or a force/protocol qualification.')
(OUT/'diagnostic-review.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n');print(len(rows),len(checks),all(c['passed']for c in checks))
