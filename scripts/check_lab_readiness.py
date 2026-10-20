"""Evidence-based readiness audit; failures and unavailable integrations stay open."""
import argparse,json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,default=ROOT/'reports/lab-readiness.json');p.add_argument('--strict',action='store_true');a=p.parse_args()
checks=[]
def artifact(name,path,predicate,scope):
 file=ROOT/path
 if not file.exists():checks.append(dict(name=name,status='pending',artifact=path,scope=scope));return
 try:
  data=json.loads(file.read_text());passed=predicate(data)
  checks.append(dict(name=name,status='passed' if passed else 'not_passed',artifact=path,artifact_status=data.get('status'),scope=scope))
 except Exception as exc:checks.append(dict(name=name,status='invalid_artifact',artifact=path,error=repr(exc),scope=scope))
artifact('full_cell_engineering_recovery','reports/runs/reference-cell-support-002/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['scientifically_valid'],'Scripted full physical workflow, contact diagnosis, intervention, fresh mass and source ranking')
artifact('full_cell_real_llm_success','reports/runs/full-cell-qwen14b-validity-20261020-v1-clear-a-direct/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['scientifically_valid'],'Real LLM, fixed robot, physical mass and published-data ranking; one authored clear case')
artifact('frozen_non_thinking_comparison','reports/expansion/qwen14b-validity-20261020-v1/status.json',lambda d:d['status'] in ('completed','completed_with_failures') and len(d['comparisons'])==12,'Experiment executed, irrespective of whether rehearsal improves performance')
artifact('mobile_reference_route_and_transfer','reports/mobile-manipulation-019/qualification.json',lambda d:d['status']=='passed' and d['pickup_transfer']['destination_error_m']<.01,'Origin reset, wheel-driven navigation, docking and contact grasp/deposit in one world')
artifact('mobile_llm_integrated_run','reports/runs/full-cell-mobile-agent-001/results.json',lambda d:d['status']=='completed' and d['episodes'][0]['score']['operational_success'],'LLM-selected route and transfer commands in the actual mobile world')
artifact('arena_independent_worlds','reports/arena-scientific-isolation-001/qualification.json',lambda d:d['status']=='passed' and len(d.get('isolation_checks',[]))==2,'Independent physical interventions, freshness, partial reset and scientific termination across 16 worlds')
for modality in ('instrument','vision'):
 artifact('cosmos_full_cell_'+modality,'reports/runs/full-cell-cosmos-'+modality+'-001/results.json',lambda d:d['status']=='completed' and len(d['episodes'][0]['calls'])>0,'Native model actually operates full lab; scientific score must be reported separately')
artifact('parallel_arms','reports/parallel-arms-16/qualification.json',lambda d:d['status']=='passed','16 independent joint trajectories; does not qualify sample manipulation or whole-lab rehearsal')
artifact('elastic_numerical_verification','reports/elastic-process/qualification.json',lambda d:d['status']=='passed','Analytic and mesh-convergence verification; no nonlinear or experimental validation')
for name,scope in [
 ('whole_robot_rehearsal','Sample handling and scientific workflow trajectories in independent rehearsal labs, not merely parallel joints'),
 ('mobile_scientific_handoff','Mobile delivery and the scientific instrument workflow in the same physical scene; no reset/teleport bridge'),
 ('numerical_process_device_coupling','Qualified elastic provider invoked by an actual loaded instrument job with sample identity and provenance'),
 ('external_reproduction','Actual execution on a second compatible machine')]:
 checks.append(dict(name=name,status='pending',scope=scope))
r=dict(checked_at_utc=datetime.now(timezone.utc).isoformat(),status='ready' if all(c['status']=='passed' for c in checks) else 'open_gates',checks=checks,definition='Readiness is evidence per gate, not an assertion that every scientific agent succeeds. No figures or presentation media are generated.')
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(r,indent=2)+'\n')
for c in checks:print(c['status'].upper(),c['name'])
if a.strict and r['status']!='ready':raise SystemExit(1)
