"""Exploratory conserved normal-contact-field identity on retained107 states.

Fixed1e6 flat geometry, all-node depth and actual nodal/platen increments. No
per-contact solver history, corrected physical force or live physics is inferred.
"""
from pathlib import Path
import hashlib,json,time
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).resolve().parent;P=ROOT/'reports/native-contact-protocol-probe-001'
rows=[];inputs={}
def sha(p):
 with Path(p).open('rb')as f:return hashlib.file_digest(f,'sha256').hexdigest()
started=time.monotonic()
for protocol in ['original-linear','slower-linear','slowest-linear','seated-smooth']:
 for substeps in [32,64]:
  folder=P/f'{protocol}-substeps-{substeps}-iterations-96'
  for path in [folder/'batch.json',folder/'substep-states.npz']:
   inputs[str(path.relative_to(ROOT))]=sha(path)
  batch=json.loads((folder/'batch.json').read_bytes());spec=batch['loading_protocol'];dt=1/(60*substeps)
  with np.load(folder/'substep-states.npz',allow_pickle=False)as r:
   n=len(r['node_q_m']);drive=np.arange(n)*dt;h=np.flatnonzero(drive<=spec['hold_sample_window_s'][1])[-1]
   for w in (0,1):
    q=r['node_q_m'][:,w*216:(w+1)*216,2].astype(float);initial=r['initial_node_q_m'][None,w*216:(w+1)*216,2].astype(float);old=np.concatenate([initial,q[:-1]])
    rad=r['particle_radius_m'][None,w*216:(w+1)*216].astype(float)
    upper=r['body_q'][:,2*w+1,2].astype(float);oldup=np.r_[r['initial_body_q'][2*w+1,2],upper[:-1]]
    lower=r['body_q'][:,2*w,2].astype(float);oldlow=np.r_[r['initial_body_q'][2*w,2],lower[:-1]]
    upper=(r['body_q'][:,2*w+1,2]-np.float32(.003)).astype(float)
    oldup=np.r_[float(np.float32(r['initial_body_q'][2*w+1,2]-np.float32(.003))),upper[:-1]]
    lower=(r['body_q'][:,2*w,2]+np.float32(.003)).astype(float)
    oldlow=np.r_[float(np.float32(r['initial_body_q'][2*w,2]+np.float32(.003))),lower[:-1]]
    # Exact algebraic field over actual float32-transformed platen faces,
    # with double-precision integration. This retains their quantization.
    dl=rad-(q-lower[:,None]);du=rad-(upper[:,None]-q)
    olddl=rad-(old-oldlow[:,None]);olddu=rad-(oldup[:,None]-old)
    ld=np.maximum(dl,0);ud=np.maximum(du,0);oldld=np.maximum(olddl,0);oldud=np.maximum(olddu,0)
    Fnode=1e6*(ld-ud);oldFnode=1e6*(oldld-oldud)
    Wnode=np.cumsum(np.sum(.5*(Fnode+oldFnode)*(q-old),axis=1))
    Fup=1e6*ud.sum(1);oldFup=1e6*oldud.sum(1);Flow=1e6*ld.sum(1);oldFlow=1e6*oldld.sum(1)
    Wexternal=np.cumsum(.5*(Fup+oldFup)*(oldup-upper)+.5*(Flow+oldFlow)*(lower-oldlow))
    V=.5e6*np.sum(ld*ld+ud*ud,axis=1);V0=.5e6*np.sum(oldld[0]**2+oldud[0]**2)
    # Exact crossing residual for piecewise-quadratic positive-part contact law.
    dtrap=.5e6*((ld+oldld)*(dl-olddl)+(ud+oldud)*(du-olddu))
    dV=.5e6*((ld*ld-oldld*oldld)+(ud*ud-oldud*oldud))
    cross=np.cumsum(np.sum(dtrap-dV,axis=1))
    residual=Wexternal-Wnode-(V-V0)
    agreement=float(np.max(abs(residual-cross)))
    activechanges=np.sum(((dl>0)!=(olddl>0))|((du>0)!=(olddu>0)),axis=1)
    row=dict(protocol=protocol,substeps=substeps,world=w,hold=dict(external_normal_work_J=float(Wexternal[h]),
       nodal_normal_work_J=float(Wnode[h]),instantaneous_geometric_potential_J=float(V[h]),
       exact_trapezoid_contact_activation_crossing_residual_J=float(cross[h]),normal_contact_identity_residual_J=float(residual[h]),
       active_set_changes=int(activechanges[:h+1].sum())),
       final=dict(external_normal_work_J=float(Wexternal[-1]),nodal_normal_work_J=float(Wnode[-1]),crossing_residual_J=float(cross[-1]),active_set_changes=int(activechanges.sum())),
       exact_identity_maximum_arithmetic_error_J=agreement,
       interpretation='A posteriori discrete endpoint-work identity; crossing residual is a trapezoid diagnostic, not measured physical stored energy or dissipation. Retained within-step trajectory absent.',
       qualified=False)
    rows.append(row)
unchanged=all(sha(ROOT/p)==v for p,v in inputs.items())
assert unchanged and all(r['exact_identity_maximum_arithmetic_error_J']<1e-10 for r in rows)
record=dict(status='diagnostic_complete',schema_version='contact-normal-work-diagnostic-2',surface_frame='actual float32 transformed flat faces, not unquantized ideal face offset',posthoc_exploratory=True,
 rows=rows,input_sha256=inputs,originals_unchanged=unchanged,wall_seconds=time.monotonic()-started,
 analysis_source_sha256=sha(Path(__file__)),new_physics_steps=0,GPU_used=False,force_acquisition_qualified=False,qualified_protocol_ids=[])
(OUT/'assessment.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
for r in rows:print(r['protocol'],r['substeps'],r['world'],r['hold'],flush=True)
