"""Budgeted adaptive sourced-data campaign through the existing laboratory API.

Default execution is the recorded-data contract backend, not physical simulation.
--physics uses the existing fixed-cell Isaac executor, not native mobile worlds.
No hidden catalog outcomes reach the acquisition tool. No improvement is assumed.
"""
import argparse
import gzip
import hashlib
import json
import signal
import sys
from pathlib import Path
from urllib.parse import urlparse
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.materials_campaign import MaterialsCampaign,RecordedMaterialsBackend
from labenv.materials_acquisition import propose
from labenv.baseline import run_policy
from scripts.run_materials_campaign import PublicTrial
from labenv.gpu_lease import GpuLease,watch_owning_parent


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--split',choices=('development','validation','test'),default='development')
    p.add_argument('--seed',type=int,default=401);p.add_argument('--budget',type=int,default=6)
    p.add_argument('--candidate-count',type=int,default=12);p.add_argument('--physics',action='store_true')
    p.add_argument('--acquisition',choices=('gp_ucb','model'),default='gp_ucb')
    p.add_argument('--model-endpoint');p.add_argument('--model');p.add_argument('--model-revision')
    a=p.parse_args()
    if a.acquisition=='model' and not all((a.model_endpoint,a.model,a.model_revision)):p.error('Model acquisition requires explicit endpoint, model and revision')
    if a.acquisition!='model' and any((a.model_endpoint,a.model,a.model_revision)):p.error('Model settings require model acquisition')
    if a.model_endpoint:
        endpoint=urlparse(a.model_endpoint)
        if endpoint.scheme not in ('http','https') or not endpoint.hostname or endpoint.username or endpoint.password or endpoint.query:
            p.error('Use a credential-free HTTP(S) endpoint; keep credentials in AUTOLAB_AGENT_API_KEY')
    a.output.mkdir(parents=True,exist_ok=False)
    sources=[Path(__file__),*(ROOT/'labenv'/name for name in ('materials_acquisition.py','materials_campaign.py','isaac_backend.py',
        'baseline.py','scenario.py','environment.py','gpu_lease.py','materials_scientist.py','remote_model.py','model_choice.py')),ROOT/'scripts/recorded_materials.py']
    report=dict(status='waiting_for_gpu_lease' if a.physics else 'starting',scope=__doc__,decisions=[],result=None,source_sha256={},
        split=a.split,seed=a.seed,budget=a.budget,candidate_count=a.candidate_count,physical_execution_requested=a.physics,
        acquisition='public-only fixed GP-UCB reference, not LLM' if a.acquisition=='gp_ucb' else 'actual LLM selects specimens; reference handling and analysis',
        model=a.model,model_revision=a.model_revision,model_revision_verified=False,completed_trials=[])
    for f in sources:
        raw=f.read_bytes();report['source_sha256'][f.name]=hashlib.sha256(raw).hexdigest();(a.output/f.name).write_bytes(raw)
    scores={};campaign=None;backend=None;lease=None
    def save():
        temp=a.output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(a.output/'qualification.json')
    def interrupt(signum,frame):raise KeyboardInterrupt('Owned adaptive campaign interrupted')
    signal.signal(signal.SIGTERM,interrupt)
    watch_owning_parent()
    try:
        save()
        if a.physics:
            lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True).acquire()
            report['gpu_lease']=lease.metadata();save()
            from labenv.isaac_backend import IsaacBackend
            backend=IsaacBackend(render_dir=a.output/'frames')
        else:backend=RecordedMaterialsBackend()
        campaign=MaterialsCampaign(backend,split=a.split,seed=a.seed,budget=a.budget,candidate_count=a.candidate_count)
        scientist=None
        if a.acquisition=='model':
            from labenv.materials_scientist import MaterialsScientist
            from labenv.remote_model import RemoteTextModel
            scientist=MaterialsScientist(RemoteTextModel(a.model_endpoint,a.model),a.model_revision,a.output/'scientist.json')
        report.update(status='running',backend=backend.evidence_mode);save()
        for _ in range(a.budget):
            public=campaign.observe()
            decision=scientist.select(public['candidates'],scores,public['experiments_remaining']) if scientist else propose(public['candidates'],scores)
            report['decisions'].append(dict(experiments_remaining=public['experiments_remaining'],**decision))
            report['active_candidate']=decision['candidate'];save()
            _,response=campaign.step(dict(action='select',candidate=decision['candidate']))
            if response['outcome']!='accepted':raise RuntimeError(response)
            trial=PublicTrial(campaign);run_policy(trial)
            if decision['candidate'] not in campaign.observe()['completed']:
                raise RuntimeError('Acquisition requires a completed and retrieved laboratory trial')
            # Results come only from completed public retrievals, never catalog.
            values=trial.values
            scores[decision['candidate']]=values['author_reported_toughness_J']/values['mass_kg']
            curve=values['curve']
            _,analysis=campaign.step(dict(action='analyze',candidate=decision['candidate'],
                peak_force_N=max(r[2] for r in curve),acquisition_duration_s=curve[-1][0]-curve[0][0]))
            if analysis['outcome']!='accepted':raise RuntimeError(analysis)
            evidence=campaign.trials[-1]
            report['completed_trials'].append(dict(candidate=decision['candidate'],success=evidence['success'],
                physics_steps=evidence['backend'].get('physics_steps'),peak_monitored_contact_N=evidence['backend'].get('peak_unintended_contact_N'),
                mass_kg=values['mass_kg'],author_reported_energy_J=values['author_reported_toughness_J'],score_J_per_kg=scores[decision['candidate']]))
            report.update(released_scores=dict(scores),active_candidate=None);save()
            print('ADAPTIVE',decision['candidate'],scores[decision['candidate']],flush=True)
        best=max(scores,key=scores.get)
        _,result=campaign.step(dict(action='submit',candidate=best,score_J_per_kg=scores[best]))
        if result['outcome']!='accepted' or not result['analysis_correct']:raise RuntimeError(result)
        report.update(status='completed',result=result,released_scores=scores)
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:
        if campaign is not None:
            full=campaign.report()
            if report['status']=='failed' and campaign.env_ready:full['failed_trial']=campaign.env.evaluator_report()
            with gzip.open(a.output/'campaign-evidence.json.gz','wt') as f:json.dump(full,f)
            report.update(backend=full['backend_mode'],limitations=full['limitations'],source_provenance=full['provenance'])
        save()
        # Persist the complete report before SDK shutdown, which may terminate
        # the interpreter. Root-process lifetime also protects the GPU lease.
        if backend is not None:backend.close()
        if lease is not None:lease.close()
    print(json.dumps(report['result'],indent=2))


if __name__=='__main__':main()
