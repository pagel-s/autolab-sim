"""Parallel contact fixtures: load sharing corrupts a support-force balance reading.
No robot policy, chemistry, or calibrated hardware claim.
"""
from pathlib import Path
import json,hashlib
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'reports/balance-support';out.mkdir(parents=True,exist_ok=True)
report={'status':'running','recorded_at_utc':datetime.now(timezone.utc).isoformat(),'evidence_mode':'isaac_contact_fixture'}
(out/'measurements.json').write_text(json.dumps(report))
from isaacsim import SimulationApp
app=SimulationApp({'headless':True})
try:
 import numpy as np
 from isaacsim.core.api import World
 from isaacsim.core.api.objects import DynamicCuboid,FixedCuboid
 from isaacsim.core.api.sensors import RigidContactView
 world=World(stage_units_in_meters=1.,physics_dt=1/240,rendering_dt=1/60)
 views=[];supports=[];samples=[]
 for i in range(8):
  x=(i%4)*.5;y=(i//4)*.5
  pan=world.scene.add(FixedCuboid(f'/World/pan{i}',name=f'pan{i}',position=np.array([x-.03,y,0.]),scale=np.array([.10,.14,.04])))
  # A separate support is not part of the balance load cell.
  support=world.scene.add(FixedCuboid(f'/World/support{i}',name=f'support{i}',position=np.array([x+.06,y,0.]),scale=np.array([.06,.14,.04])))
  sample=world.scene.add(DynamicCuboid(f'/World/sample{i}',name=f'sample{i}',position=np.array([x+(i-3.5)*.001,y,.035]),scale=np.array([.12,.08,.02]),mass=.008))
  views.append(RigidContactView(f'/World/sample{i}',filter_paths_expr=[f'/World/pan{i}',f'/World/support{i}'],max_contact_count=128))
  supports.append(support);samples.append(sample)
 world.reset()
 for v in views:v.initialize(world.physics_sim_view)
 def measure():
  for _ in range(480):world.step(render=False)
  readings=[]
  for _ in range(240):
   world.step(render=False)
   readings.append([v.get_contact_force_matrix(dt=1/240)[0,:,2].tolist() for v in views])
  return np.mean(np.array(readings),axis=0)
 shared=measure()
 for support in supports:
  pos,_=support.get_world_pose();support.set_world_pose(position=pos+np.array([0,0,-.2]))
 clear=measure()
 cases=[]
 for i in range(8):
  cases.append(dict(case=i,mass_truth_kg=.008,shared_pan_force_N=float(shared[i,0]),external_support_force_N=float(shared[i,1]),shared_reading_kg=float(shared[i,0]/9.81),released_reading_kg=float(clear[i,0]/9.81),released_external_force_N=float(clear[i,1])))
 assert all(abs(c['released_reading_kg']-.008)<.0004 for c in cases),cases
 assert all(c['external_support_force_N']>.001 and c['shared_reading_kg']<.0076 for c in cases),cases
 report.update(status='passed',cases=cases,fixture_count=8,physics_steps=1440,scope='Parallel rigid contact fixtures; scripted support withdrawal, no robotic diagnostic skill or GPU-scaling claim.')
except Exception as exc:
 report.update(status='failed',error=repr(exc));raise
finally:
 report['code_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
 (out/'measurements.json').write_text(json.dumps(report,indent=2)+'\n')
 print('BALANCE_SUPPORT',report['status'],flush=True)
 app.close()
