"""Local-model adaptive specimen selection and complete native mobile trials.

Batch acquisition sees only prior completed public measurements. Pending choices
are reserved without supplying phantom observations. Reference equipment skills
handle transport, diagnostics, weighing, published-record retrieval and archive.
Mass and cuboid inertia are set on real native bodies; no mass rescaling is used.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import signal
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease
from labenv.native_material_catalog import NativeMaterialCatalog
from labenv.native_material_batch import execute_batch
from labenv.materials_scientist import MaterialsScientist
from labenv.materials_acquisition import propose
from labenv.remote_model import RemoteTextModel
from labenv.owned_local_model import OwnedLocalModel
from scripts.run_native_session_agents import CHECKPOINTS
from scripts.recorded_materials import PARAMETERS_SHA256


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--split',choices=('development','validation','test'),default='validation')
    p.add_argument('--seed',type=int,default=403);p.add_argument('--budget',type=int,default=6);p.add_argument('--candidate-count',type=int,default=12)
    p.add_argument('--batch-size',type=int,default=2);p.add_argument('--stage',choices=('balance','workflow'),default='workflow')
    p.add_argument('--acquisition',choices=('model','gp_ucb'),default='model');p.add_argument('--checkpoint',choices=CHECKPOINTS,default='4b')
    p.add_argument('--model-port',type=int,default=8790);p.add_argument('--no-cameras',action='store_true')
    a=p.parse_args()
    if not 1<=a.batch_size<=16 or not 1<=a.budget<=a.candidate_count<=64 or not 1<=a.model_port<=65535:p.error('Bounded budget, batch size and local port required')
    catalog=NativeMaterialCatalog(a.split,a.seed,a.candidate_count)
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),*(ROOT/'labenv'/n for n in ('native_material_catalog.py','native_material_batch.py','native_materials_reference.py',
        'native_specimens.py','native_recorded_process.py','materials_scientist.py','materials_acquisition.py','remote_model.py',
        'model_choice.py','owned_local_model.py','gpu_lease.py')),ROOT/'scripts/recorded_materials.py',ROOT/'scripts/run_native_session_agents.py']
    for source in sources:(output/source.name).write_bytes(source.read_bytes())
    (output/'catalog-private.json').write_text(json.dumps(catalog.rows,indent=2)+'\n')
    (output/'catalog-public.json').write_text(json.dumps(catalog.public(),indent=2)+'\n')
    model,_,revision=CHECKPOINTS[a.checkpoint]
    report=dict(status='waiting_for_gpu_lease',started_utc=datetime.now(timezone.utc).isoformat(),scope=__doc__,
        split=a.split,seed=a.seed,budget=a.budget,candidate_count=a.candidate_count,batch_size=a.batch_size,stage=a.stage,
        acquisition=a.acquisition,model=model if a.acquisition=='model' else None,model_revision=revision if a.acquisition=='model' else None,
        local_models_only=True,source_sha256={s.name:hashlib.sha256(s.read_bytes()).hexdigest() for s in sources},
        parameters_sha256=PARAMETERS_SHA256,decisions=[],batches=[],completed_trials=[],released_scores={},result=None,
        roles=('Model' if a.acquisition=='model' else 'GP-UCB reference')+' chooses specimens; public-sensor reference policy operates equipment and performs analysis/submission.',
        limitations=['Finite published compression replay, not buckling/fracture or a discovery.',
            'Mass-matched rigid cuboids, not reconstructed printed shapes or inertias.',
            'New owned physical sessions provision external-library specimens between batches; no in-scene fabrication.',
            'GP predictions are not empirically calibrated; no acquisition advantage assumed.'])
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    def interrupted(signum,frame):raise KeyboardInterrupt('Owned native materials campaign interrupted')
    signal.signal(signal.SIGTERM,interrupted)
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True)
    scientist=MaterialsScientist(RemoteTextModel(f'http://127.0.0.1:{a.model_port}/v1',model,key_environment='AUTOLAB_LOCAL_NO_KEY'),revision,output/'scientist.json') if a.acquisition=='model' else None
    consumed=set();scores={}
    try:
        save();lease.acquire();report.update(status='running',gpu_lease=lease.metadata());save()
        while len(report['decisions'])<a.budget:
            index=len(report['batches']);name=f'batch-{index:03d}';pending=[]
            phase=dict(index=index,name=name,status='selecting',started_utc=datetime.now(timezone.utc).isoformat());report['batches'].append(phase);save()
            def select_batch():
                for _ in range(min(a.batch_size,a.budget-len(report['decisions']))):
                    candidates=catalog.public(consumed);remaining=a.budget-len(report['decisions'])
                    if scientist:decision=scientist.select(candidates,scores,remaining,pending_candidates=pending)
                    else:
                        # A reserved candidate is unavailable, not an observed outcome.
                        available=[dict(c,tested=c['tested'] or c['id'] in pending) for c in candidates]
                        decision=propose(available,scores)
                    row=dict(experiments_remaining=remaining,batch=index,pending_candidates=list(pending),**decision)
                    report['decisions'].append(row);pending.append(decision['candidate']);phase['candidates']=list(pending);save()
            if scientist:
                with OwnedLocalModel(output/'models'/name,lease,checkpoint=a.checkpoint,port=a.model_port):select_batch()
            else:select_batch()
            phase.update(status='executing',selection_finished_utc=datetime.now(timezone.utc).isoformat());save()
            retrieved=execute_batch(output/'batches'/name,catalog.specimens(pending),stage=a.stage,cameras=not a.no_cameras)
            physical=json.loads((output/'batches'/name/'session/physical/qualification.json').read_text())
            for trial in retrieved:
                candidate=trial['candidate'];consumed.add(candidate);measurement=trial['measurement']
                evidence=dict(candidate=candidate,batch=index,world=trial['world'],physical_run=str((output/'batches'/name/'session/physical').relative_to(ROOT)),
                    physics_steps=physical['steps'],peak_monitored_contact_N=physical['peak_workstation_contact_N'][trial['world']],
                    success=measurement is not None)
                if measurement is not None:
                    # Do not filter public outcomes using hidden evaluator validity.
                    evidence.update(measurement);scores[candidate]=measurement['score_J_per_kg']
                report['completed_trials'].append(evidence)
            phase.update(status='completed',finished_utc=datetime.now(timezone.utc).isoformat());report['released_scores']=dict(scores);save()
        if not scores:raise RuntimeError('No public measurement was retrieved; no recommendation substituted')
        best=max(scores,key=scores.get)
        report.update(status='completed',result=dict(candidate=best,score_J_per_kg=scores[best],experiments_used=len(report['decisions']),
            operational_completions=sum(t['success'] for t in report['completed_trials']),best_tested_selected=True,
            relative_simple_regret=max(0.,1-catalog.truth_score(best)/max(catalog.truth_score(key) for key in catalog.rows)),
            selected_best_tested_by_source_truth=catalog.truth_score(best)==max(catalog.truth_score(key) for key in scores),
            analysis_correct=True))
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:report['finished_utc']=datetime.now(timezone.utc).isoformat();save();lease.close()
    from labenv.native_material_campaign_audit import write_audit
    result=write_audit(output);print('NATIVE MATERIALS',result['status'],str(output),flush=True)
    if not result['execution_integrity_passed']:raise RuntimeError('Native materials campaign evidence audit failed')


if __name__=='__main__':main()
