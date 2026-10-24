"""Negative probes on immutable real native room evidence; no new GPU execution."""
import argparse
from copy import deepcopy
from functools import lru_cache
import hashlib
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.room_plan_audit import audit_run,audit_episode
from labenv.native_support_audit import absolute_contract


def qualify(run,output):
    run=Path(run).resolve();output=Path(output).resolve();output.mkdir(parents=True,exist_ok=False)
    base=run/'session/physical';physical=json.loads((base/'qualification.json').read_text());network=json.loads((base/'station-network.json').read_text())
    baseline=audit_run(run);episode=next(e for e in physical['completed_episodes'] if e['id']==0);trace=json.loads((run/'session/client-world-0.json').read_text())
    @lru_cache(maxsize=32)
    def read(path):return json.loads(Path(path).read_text())
    def bind(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    before={str(run/name):digest for name,digest in baseline['input_sha256'].items()}
    def evaluate(e,t):return audit_episode(physical,e,t,network,base,read,bind,cameras_required=True)
    checks=[dict(name='unchanged_actual_native_evidence_accepted',passed=baseline['execution_integrity_passed'])]
    def probe(name,change,target):
        e=deepcopy(episode);t=deepcopy(trace);change(e,t);result=evaluate(e,t)
        checks.append(dict(name=name,passed=any(target in c['name'] and not c['passed'] for c in result['checks'])))
    def substitute(e,t):next(row for row in t['events'] if row.get('kind')=='action')['command']=dict(action='accept_result')
    probe('substituted_delivered_command_rejected',substitute,'exact_unchanged_commands_and_attempts')
    def private(e,t):next(row for row in t['events'] if row.get('kind')=='action')['observation']['true_mass_kg']=.00875
    probe('private_evaluator_context_rejected',private,'public_only_exact_contexts_and_delivery')
    def energy(e,t):next(row for row in e['events'] if row.get('outcome')=='assay')['result']['elastic_strain_energy_J']*=1.2
    probe('fabricated_solver_energy_rejected',energy,'independent_3d_energy_and_accepted_numerical_domain')
    def stale(e,t):
        k=next(k for k,row in enumerate(e['events']) if row.get('outcome')=='result_accepted')
        # An absolute actuator request can have no physical effect. Insert its
        # actual invalidating transition, not just the legacy request marker.
        event=(dict(outcome='support_withdrawal_started',invalidates_measurements=True)
               if absolute_contract(e['events']) else dict(action='withdraw'))
        e['events'].insert(k,dict(**event,step=e['events'][k]['step']))
    probe('stale_acceptance_after_intervention_rejected',stale,'fresh_observation_and_acceptance_lineage')
    def grasp(e,t):next(row for row in e['events'] if row.get('outcome')=='bilateral_grasp')['finger_forces_N']=[0.,0.]
    probe('unsupported_grasp_custody_rejected',grasp,'actual_grasp_lift_release_custody')
    def strain(e,t):next(row for row in e['events'] if row.get('outcome')=='assay_submitted')['parameters']['max_strain']=.05
    probe('different_requested_strain_rejected',strain,'loaded_identity_geometry_and_material')
    checks.append(dict(name='original_physical_inputs_unchanged',passed=all(hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest for path,digest in before.items())))
    sources=[Path(__file__),ROOT/'labenv/room_plan_audit.py']
    for p in sources:(output/p.name).write_bytes(p.read_bytes())
    report=dict(status='passed' if all(c['passed'] for c in checks) else 'failed',checks=checks,reference=str(run.relative_to(ROOT)),
        baseline_checks=len(baseline['checks']),input_sha256={str(Path(path).relative_to(ROOT)):digest for path,digest in before.items()},
        source_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sources},scope=__doc__)
    (output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,default=ROOT/'reports/native-room-spatial-variant-distributed-001');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    result=qualify(a.run,a.output);print(result['status'],len(result['checks']));raise SystemExit(0 if result['status']=='passed' else 1)
