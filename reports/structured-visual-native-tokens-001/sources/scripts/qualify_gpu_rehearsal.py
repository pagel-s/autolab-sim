"""Exercise live rehearsal API, recovery, reset repeatability and information boundary."""
import hashlib
import json
import sys
from pathlib import Path
from datetime import datetime, timezone
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
out = ROOT/'reports/gpu-rehearsal'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True)
report = dict(status='running', scope='Deterministic API qualification; no LLM or robot policy')
from isaacsim import SimulationApp
app = SimulationApp({'headless': True})
try:
    from labenv.gpu_rehearsal import GPUContactRehearsal
    cases = [dict(offset_m=offset, mass_kg=.008, supported=supported)
             for offset in (-.002,.002) for supported in (True,False)]
    rehearsal = GPUContactRehearsal(cases,max_batches=3)
    before = rehearsal.remaining
    assert 'rejected' in rehearsal.run(['teleport'])
    assert rehearsal.remaining == before
    outputs = []
    for plan in (['inspect_support','accept'],
                 ['inspect_support','withdraw_support','reweigh','accept'],
                 ['inspect_support','accept']):
        result = rehearsal.run(plan)
        outputs.append(result)
        assert all(key not in json.dumps(result) for key in
                   ('mass_truth','scientifically_valid','mass_kg','supported','final_forces'))
    first, recovered, repeated = rehearsal.audit
    assert first['scientifically_valid'] == [False,True,False,True]
    assert all(recovered['scientifically_valid'])
    assert repeated['scientifically_valid'] == first['scientifically_valid']
    assert max(abs(a-b) for a,b in zip(first['readings_kg'],repeated['readings_kg'])) < .0001
    assert 'rejected' in rehearsal.run(['accept'])
    report.update(status='passed', cases=cases, public_outputs=outputs, evaluator_audit=rehearsal.audit,
                  physics_steps=rehearsal.physics_steps, gpu_dynamics=True, broadphase='GPU')
except Exception as e:
    report.update(status='failed',error=repr(e))
    raise
finally:
    report['code_sha256'] = {str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in (Path(__file__),ROOT/'labenv/gpu_rehearsal.py')}
    (out/'results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(out,report['status'],flush=True)
    app.close()
