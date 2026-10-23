"""Full owned-application snapshot local-model campaign; scientific protocol unchanged.

The first provider uses physically gated published BEAR compression replay.
Prediction failure remains explicit. Hidden episode outcomes are assessed only
after the model recommends, abstains, or exhausts its decision budget.
"""
import argparse
import ast
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.native_material_catalog import NativeMaterialCatalog
from labenv.materials_prior_tool import AssessedMaterialPrior
from labenv.quantized_cpu_inference import NativeCPUModel
from labenv.adaptive_material_provider import RecordedMaterialCampaignProvider
from labenv.adaptive_scientific_campaign import AdaptiveScientificCampaign
from labenv.adaptive_source_closure_v3 import application_dependencies,native_registry


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--after-owner-record',type=Path,action='append',default=[])
    p.add_argument('--split',choices=('development','validation','test'),default='test');p.add_argument('--seed',type=int,default=2306023)
    p.add_argument('--candidate-count',type=int,default=8);p.add_argument('--budget',type=int,default=3);p.add_argument('--max-decisions',type=int,default=14)
    p.add_argument('--prior',type=Path,default=ROOT/'reports/materials-transfer-001');p.add_argument('--model-service',type=Path,default=ROOT/'reports/local-cpu-quant-agent-002')
    p.add_argument('--no-cameras',action='store_true');a=p.parse_args()
    if not 1<=a.budget<=a.candidate_count<=64 or not 2<=a.candidate_count or not 1<=a.max_decisions<=24:p.error('Bounded decision/experiment/catalog budgets required')
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False);frozen=out/'frozen';frozen.mkdir()
    catalog=NativeMaterialCatalog(a.split,a.seed,a.candidate_count)
    (frozen/'catalog-private.json').write_text(json.dumps(catalog.rows,indent=2)+'\n');(frozen/'catalog-public.json').write_text(json.dumps(catalog.public(),indent=2)+'\n')
    previous=ROOT/'reports/adaptive-scientific-campaign-002'
    retirement=ROOT/'reports/adaptive-package-admission-retirement-001/qualification.json'
    retired=json.loads(retirement.read_text())
    if retired['status']!='all_exact_queued_owners_retired'or any(r['zero_actual_model_calls']is not True or r['zero_physical_trials']is not True for r in retired['results']):raise ValueError('Zero-work source-admission retirement required')
    for name in('catalog-private.json','catalog-public.json'):
        if(frozen/name).read_bytes()!=(previous/'frozen'/name).read_bytes():raise ValueError('Fresh reservation changed the intentionally unexecuted candidate identities')
    lineage=dict(schema_version='adaptive-package-admission-repair-3',previous_owner='076',previous_review_owner='077',new_owner='088',zero_calls_and_physics_before_retirement=True,no_model_choices_or_scientific_outputs_migrated=True,
        previous_admission_sha256=hashlib.sha256((previous/'admission-snapshot.json').read_bytes()).hexdigest(),retirement_receipt_sha256=hashlib.sha256(retirement.read_bytes()).hexdigest(),
        reason='Conservative snapshot of all owned application Python sources, including package initializers, scripts and providers, before inference; scientific agent protocol, candidate identities and budgets unchanged. Installed SDK/model runtime remains separately pinned.')
    (frozen/'admission-lineage.json').write_text(json.dumps(lineage,indent=2)+'\n')

    design=dict(schema_version='adaptive-scientific-campaign-reservation-1',measurement_kind='bear-recorded-specific-absorption',split=a.split,seed=a.seed,candidate_count=a.candidate_count,budget=a.budget,max_decisions=a.max_decisions,
        scope='Episode-hidden published outcomes. This is a pre-inference computational split, not globally unseen source data or LLM-pretraining exclusion.',
        prediction_policy='Source prior failed its assessment and remains diagnostic only. No certified uncertainty, automatic acquisition fallback or native-elastic transfer.',
        final_claim='Model-selected best measured tested candidate, or abstention. No untested optimum claim.',physical_controller='public_sensor_reference')
    (frozen/'design.json').write_text(json.dumps(design,indent=2)+'\n');shutil.copytree(a.prior,frozen/'prior')
    prior=AssessedMaterialPrior(frozen/'prior')
    if prior.assessment['source_predictive_screen_passed']is not False:raise ValueError('This declared failed-prior study requires its original failed assessment')
    entries=['scripts/run_adaptive_scientific_campaign_v3.py','labenv/adaptive_scientific_strict_audit_v3.py','labenv/adaptive_scientific_campaign_audit.py','labenv/adaptive_scientific_campaign.py','labenv/adaptive_material_provider.py']
    paths=application_dependencies(ROOT,entries)
    registry=[str(path.relative_to(ROOT))for path in native_registry(ROOT)]
    (frozen/'native-application-registry.json').write_text(json.dumps(registry,indent=2)+'\n')
    sources={}
    for path in sorted(set(paths)):
        name=str(path.relative_to(ROOT));raw=path.read_bytes();target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw);sources[name]=hashlib.sha256(raw).hexdigest()
    (frozen/'application-source-inventory.json').write_text(json.dumps(sources,indent=2,sort_keys=True)+'\n')
    files={str(path.relative_to(out)):hashlib.sha256(path.read_bytes()).hexdigest()for path in frozen.rglob('*')if path.is_file()}
    runtime=json.loads((a.model_service/'runtime.json').read_text())
    report=dict(schema_version='adaptive-scientific-campaign-3',status='frozen_before_inference',started_utc=datetime.now(timezone.utc).isoformat(),coordinator_pid=os.getpid(),source_sha256=sources,frozen_input_sha256=files,
        model=runtime['model'],model_revision=runtime['revision'],model_backend='native_cpu_gguf',measurement_kind=design['measurement_kind'],physical_controller='public_sensor_reference',
        local_models_only=True,hidden_catalog_outcomes_passed_to_model=False,calibrated_uncertainty_qualified=False,comparative_acquisition_advantage_established=False,
        final=None,model_calls=0,physical_trials=[])
    def save():
        temp=out/'campaign.tmp';temp.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n');temp.replace(out/'campaign.json')
    def guard():
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha or hashlib.sha256((out/'sources'/name).read_bytes()).hexdigest()!=sha for name,sha in sources.items()):raise ValueError('Adaptive campaign application source changed')
        if any(hashlib.sha256((out/name).read_bytes()).hexdigest()!=sha for name,sha in files.items()):raise ValueError('Frozen adaptive campaign input changed')
    queued=False
    def await_physics():
        nonlocal queued
        if queued:return
        for dep in a.after_owner_record:
            report['status']='waiting_for_dependency';save()
            def observe(value):report['dependency']=value;save()
            wait_for_owner(dep,on_observation=observe)
        guard();queued=True
    provider=RecordedMaterialCampaignProvider(catalog,prior,out/'physical',guard=guard,before_physics=await_physics,cameras=not a.no_cameras)
    def physical(candidate,index):
        phase=dict(trial=index,candidate=candidate,status='committed');report['physical_trials'].append(phase);save()
        value=provider.execute(candidate,index);phase.update(status='completed',public_sha256=hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest());save();return value
    save()
    try:
        # Wait before inference too: this new actor does not contend with the
        # current planner or change any already-frozen scientific campaign.
        await_physics();model=NativeCPUModel(a.model_service,out/'model-wire',root=ROOT,guard=guard)
        report['status']='planning';save()
        agent=AdaptiveScientificCampaign(model,out/'agent.json',catalog.public(),domain=provider.measurement_kind,budget=a.budget,physical=physical,
            review_prior=provider.review_prior,query_prior=provider.query_prior,max_decisions=a.max_decisions,geometry_fields=provider.geometry_fields)
        final=agent.run();guard();report.update(status=agent.report['status'],final=final,model_calls=len(model.records),experiments_committed=len(agent.report['trials']),
            evaluation_started_after_model_finalization_or_budget_exhaustion=True)
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save()
    return 0


if __name__=='__main__':raise SystemExit(main())
