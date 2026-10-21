"""Budgeted adaptive sourced-data campaign through the existing laboratory API.

Default execution is the recorded-data contract backend, not physical simulation.
--physics uses the existing fixed-cell Isaac executor, not native mobile worlds.
No hidden catalog outcomes reach the acquisition tool. No improvement is assumed.
"""
import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.materials_campaign import MaterialsCampaign,RecordedMaterialsBackend
from labenv.materials_acquisition import propose
from labenv.baseline import run_policy
from scripts.run_materials_campaign import PublicTrial


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--split',choices=('development','validation','test'),default='development')
    p.add_argument('--seed',type=int,default=401);p.add_argument('--budget',type=int,default=6)
    p.add_argument('--candidate-count',type=int,default=12);p.add_argument('--physics',action='store_true')
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
    if a.physics:
        from labenv.isaac_backend import IsaacBackend
        backend=IsaacBackend()
    else:backend=RecordedMaterialsBackend()
    campaign=MaterialsCampaign(backend,split=a.split,seed=a.seed,budget=a.budget,candidate_count=a.candidate_count)
    sources=[Path(__file__),ROOT/'labenv/materials_acquisition.py',ROOT/'labenv/materials_campaign.py']
    report=dict(status='running',scope=__doc__,decisions=[],result=None,source_sha256={})
    for f in sources:
        raw=f.read_bytes();report['source_sha256'][f.name]=hashlib.sha256(raw).hexdigest();(a.output/f.name).write_bytes(raw)
    scores={}
    try:
        for _ in range(a.budget):
            public=campaign.observe();decision=propose(public['candidates'],scores)
            report['decisions'].append(dict(experiments_remaining=public['experiments_remaining'],**decision))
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
            print('ADAPTIVE',decision['candidate'],scores[decision['candidate']],flush=True)
        best=max(scores,key=scores.get)
        _,result=campaign.step(dict(action='submit',candidate=best,score_J_per_kg=scores[best]))
        if result['outcome']!='accepted' or not result['analysis_correct']:raise RuntimeError(result)
        report.update(status='completed',result=result,released_scores=scores)
    except BaseException as exc:report.update(status='failed',error=repr(exc));raise
    finally:
        full=campaign.report()
        with gzip.open(a.output/'campaign-evidence.json.gz','wt') as f:json.dump(full,f)
        report.update(split=a.split,seed=a.seed,budget=a.budget,backend=full['backend_mode'],
                      limitations=full['limitations'],source_provenance=full['provenance'])
        (a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');campaign.close()
    print(json.dumps(report['result'],indent=2))


if __name__=='__main__':main()
