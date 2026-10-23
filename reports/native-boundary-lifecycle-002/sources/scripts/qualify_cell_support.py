"""Physical qualification only: reset places a specimen, no robot transfer claim."""
from pathlib import Path
import json,sys,hashlib
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import load_scenario,LabEnvironment
from labenv.balance_diagnostic_backend import BalanceDiagnosticBackend
out=ROOT/'reports/cell-support';out.mkdir(exist_ok=True)
report=dict(status='running',scope='Direct reset placement and support actuator; not an agent or robot transfer')
backend=BalanceDiagnosticBackend(render_dir=out)
try:
    config=load_scenario(ROOT/'configs/materials.multi.environment.json')
    env=LabEnvironment(config,backend);env.reset(seed=601)
    backend.safety_active=False
    sid=config['samples'][0]['id'];backend.select_sample(sid)
    import numpy as np
    backend.sample.set_world_pose(position=backend.frame('balance')+np.array([0.,0.,.001]))
    backend.sample.set_linear_velocity(np.zeros(3));backend.sample.set_angular_velocity(np.zeros(3));backend.settle(480)
    before=backend.reweigh(sid);support=backend.inspect_support(sid);placement=backend.placement(sid,'balance','balance')
    truth=backend.sample_sources[sid]['compress'].mass_kg
    backend.snap('shared');backend.withdraw_support();backend.settle(240)
    after=backend.reweigh(sid);cleared=backend.inspect_support(sid);backend.snap('clear')
    report.update(before=before,support=support,after=after,cleared=cleared,true_mass_kg=truth,placement=vars(placement),physics_steps=backend.physics_steps)
    assert before['mass_kg']<truth*.95,'Fault must measurably bias the balance'
    assert support['external_contact_force_N']>.001
    assert abs(before['mass_kg']*9.81+support['external_contact_force_N']-truth*9.81)<truth*9.81*.05
    assert placement.settled and placement.position_error_m<.002,'Biased state must still pass operational placement'
    assert abs(after['mass_kg']/truth-1)<.05 and cleared['external_contact_force_N']<.001
    report['status']='passed'
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    report['source_sha256']={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [Path(__file__),ROOT/'labenv/balance_diagnostic_backend.py',ROOT/'labenv/isaac_backend.py']}
    (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');print('CELL_SUPPORT',report['status'],flush=True);backend.close()
