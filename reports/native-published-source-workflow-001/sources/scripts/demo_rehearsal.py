"""Paired rehearsal demonstration. Deterministic policies; no LLM or physics claim."""
from datetime import datetime,timezone
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.protocol_benchmark import MissionSession,make_case,compile_reference

out=ROOT/'reports/rehearsal/demo.json'
out.parent.mkdir(parents=True,exist_ok=True)
report=dict(recorded_at_utc=datetime.now(timezone.utc).isoformat(),status='running',
    evidence_mode='operational_contract_rehearsal',LLM_evaluated=False,physical_rollouts=False,cases=[],
    code_sha256={str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in
      (ROOT/'labenv/rehearsal.py',ROOT/'labenv/protocol_benchmark.py',ROOT/'scripts/run_facility.py')})
out.write_text(json.dumps(report,indent=2)+'\n')
try:
 for domain in ('materials','biology'):
    s=MissionSession(make_case(domain,'operational_adaptation','evaluation'))
    task=s.observe()['task'];plan=compile_reference(task)
    import copy
    fixed=copy.deepcopy(plan)
    for step in fixed['steps']:
        if step['stations'] and all('fluorescence' in task['instruments'][x]['capabilities'] for x in step['stations']):
            step['stations']=step['stations'][:1]
    before=s.env.observe()
    for name,candidate,recover in [('initial',fixed,False),('revised',plan,True)]:
        _,feedback=s.step(dict(action='rehearse',plan=candidate,trials=4,recover_release=recover))
        assert feedback['accepted'],feedback
        assert s.env.observe()==before
        report['cases'].append(dict(domain=domain,candidate=name,result=feedback['result']))
 report['status']='passed'
finally:out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(dict(status=report['status'],report=str(out))))
