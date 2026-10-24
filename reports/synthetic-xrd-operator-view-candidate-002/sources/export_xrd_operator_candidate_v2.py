"""Reports-only fixed-source XRD public replay exporter. No acquisitions/fits.

Reports come from the actual public report_fraction commands. Hidden case,
seed, latent nuisance, private raw evaluator files and theoretical means are
never served. The small separate post-episode panel is HUMAN evaluator data.
"""
import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

REVIEW_PATH='reports/synthetic-xrd-benchmark-independent-result-review-001/review.json'
REVIEW_SHA='e11beb6de086029ceb8548c1f6f9a57c6d74ccfa37fc9dd28e4a426f0595929b'
BASE='reports/synthetic-xrd-benchmark-validation-001/validation'
POLICIES=('nominal','reference_and_reacquisition')
ASSETS={'index.html':'xrd-operator-candidate-v2.html','app.css':'xrd-operator-candidate-v2.css','app.js':'xrd-operator-candidate-v2.js'}
HERE=Path(__file__).resolve().parent


def require(condition,message):
    if not condition:raise ValueError(message)


def finite(value):
    require(type(value) in (int,float) and math.isfinite(value),'Finite numeric record required')
    return value


def sha(raw):return hashlib.sha256(raw).hexdigest()


def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()


def verified(root,name,digest):
    path=(root/name).resolve();require(path.is_relative_to(root) and not path.is_symlink(),'Source path escaped fixed root')
    raw=path.read_bytes();require(sha(raw)==digest,'Fixed source digest changed:'+name)
    return raw


def scan_projection(observation):
    require(observation['specimen'] in ('unknown','reference') and observation['window'] in ('partial','broad'),'Known public scan roles required')
    edges=deepcopy(observation['edges_degree']);counts=deepcopy(observation['counts'])
    require(len(edges)==len(counts)+1 and len(counts) in (267,3250),'Full declared detector bin count required')
    require(all(finite(b)>finite(a) for a,b in zip(edges,edges[1:])),'Monotone detector edges required')
    require(all(type(v) is int and v>=0 for v in counts),'Actual nonnegative Poisson detector counts required')
    return {'id':observation['id'],'specimen':observation['specimen'],'window':observation['window'],
        'exposure':finite(observation['exposure']),'edges_degree':edges,'counts':counts,
        'bins':len(counts),'total_counts':sum(counts),'axis':'2theta_degree','quantity':'acquired_detector_counts'}


def project_trajectory(trace,summary,*,case,policy,source):
    require(policy in POLICIES and type(case) is int and 0<=case<4,'Exact four-case scripted scope required')
    scans=[];timeline=[];elapsed=0;reports=[];analysis_count=0
    for index,entry in enumerate(trace):
        command,receipt=entry['command'],entry['receipt'];action=command['action']
        require(receipt['accepted'] is True and action in ('acquire','analyze','report_fraction'),'Only actual accepted recorded commands are projected')
        cost=receipt['time_cost_ticks'];require(type(cost) is int and cost>=0,'Typed recorded tick cost required')
        item={'index':index,'action':action,'start_tick':elapsed,'end_tick':elapsed+cost,'time_cost_ticks':cost,'accepted':True}
        elapsed+=cost
        if action=='acquire':
            scan=scan_projection(receipt['observation']);scans.append(scan)
            require(all(scan[k]==command[k] for k in ('specimen','window','exposure')),'Command/observation mismatch')
            item.update(scan_id=scan['id'],specimen=scan['specimen'],window=scan['window'],bins=scan['bins'])
        elif action=='analyze':
            analysis_count+=1;a=receipt['analysis'];estimate=a['estimate'];fraction=finite(estimate['anatase_mass_fraction'])
            require(0<=fraction<=1 and a['mode']==command['mode'],'Typed public point estimate required')
            item.update(mode=command['mode'],anatase_mass_fraction=fraction,
                unknown_ids=list(a['unknown_ids']),reference_ids=list(a['reference_ids']),
                confidence_interval=None,uncertainty_coverage_qualified=False)
        else:
            # Never reconstruct a reported value from evaluator truth±error.
            fraction=finite(command['anatase_mass_fraction']);require(0<=fraction<=1,'Public report fraction out of bounds')
            item.update(anatase_mass_fraction=fraction,evidence_ids=list(command['evidence_ids']));reports.append(fraction)
        timeline.append(item)
    require(len(reports)==1 and timeline[-1]['action']=='report_fraction','One recorded terminal report required')
    require(reports[0]==summary['reported_fraction'] and len(scans)==summary['scans'] and elapsed==summary['time_ticks']
            and len(trace)==summary['decisions'],'Actual public commands disagree with independent scalar review')
    return {'policy':policy,'policy_kind':'SCRIPTED','reported_fraction':reports[0],'scan_count':len(scans),
        'time_ticks':elapsed,'synthetic_seconds':elapsed*.05,'decisions':len(trace),'analyses':analysis_count,
        'timeline':timeline,'scans':scans,'source':source,
        'post_episode_evaluator':{'human_only':True,'never_agent_input':True,'accurate':summary['accurate'],
            'absolute_fraction_error':summary['absolute_error'],'uncertainty_coverage_qualified':False},
        'new_model_call':False,'empirical_validation':False}


def projection(root):
    """Read/project only; actual exporter invocation requires separate approval."""
    root=Path(root).resolve();review=json.loads(verified(root,REVIEW_PATH,REVIEW_SHA))
    require(review['schema_version']=='synthetic-xrd-independent-result-review-1' and review['status']=='passed'
            and len(review['checks'])==29 and all(c['passed'] is True for c in review['checks'])
            and review['scripted_trajectories']==8 and review['review_model_calls']==0 and review['review_SDK_steps']==0,
            'Exact completed independent synthetic review required')
    cases=[];public_files={}
    for index,reviewed in enumerate(review['cases']):
        require(reviewed['case']==index,'Fixed ordered four cases required')
        methods={}
        for policy in POLICIES:
            name=f'{BASE}/case-{index:03d}/{policy}-public.json';digest=review['input_sha256'][name]
            raw=verified(root,name,digest);trace=json.loads(raw)
            alias=f'evidence/case-{index}-{policy}-public.json';public_files[alias]=raw
            summary=reviewed['nominal' if policy=='nominal' else 'joint_reference_and_reacquisition']
            methods[policy]=project_trajectory(trace,summary,case=index,policy=policy,
                source={'original_path':name,'sha256':digest,'href':alias})
        truth=finite(reviewed['true_anatase_fraction'])
        for m in methods.values():
            require(abs(m['reported_fraction']-truth)==m['post_episode_evaluator']['absolute_fraction_error'],
                    'Independent evaluator arithmetic no longer matches actual command')
        cases.append({'id':index,'label':f'Case {index+1}','methods':methods,
            'post_episode_evaluator':{'human_only':True,'never_agent_input':True,'construction_anatase_mass_fraction':truth,'tolerance':.03}})
    return {'schema_version':'synthetic-xrd-operator-view-candidate-2','cases':cases,
        'scope':{'recorded_only':True,'both_policies_scripted':True,'actual_model_calls':0,'empirical_validation':False,
            'confidence_interval_coverage_qualified':False,'source_promoted':False,'new_acquisitions':0,
            'joint_intervention':'Reference calibration AND a fresh broad unknown scan; their individual effects are not isolated.',
            'limitation':'Four fixed development cases; synthetic TiO2, idealized costs/noise/atomic model. No LLM benefit, discovery, optimal-policy, experimental truth or held-out generalization claim.'},
        'independent_review':{'original_path':REVIEW_PATH,'sha256':REVIEW_SHA,'checks_passed':29,
            'projection_only':True,'href':'evidence/independent-review-summary.json'}},public_files



SOURCE_FILES=('export_xrd_operator_candidate_v2.py','serve_xrd_operator_candidate_v2.py',
              'test_xrd_operator_candidate_v2.py',*ASSETS.values())


def source_snapshot(here=HERE):
    # These exact bytes both populate published assets and generate source
    # digests. A second read is only a currentness comparison, not hash input.
    return {name:(here/name).read_bytes() for name in SOURCE_FILES}


def verify_source_snapshot(snapshot,here=HERE):
    require(set(snapshot)==set(SOURCE_FILES),'Exact source/asset snapshot required')
    require(all((here/name).read_bytes()==raw for name,raw in snapshot.items()),
            'Current source/asset bytes changed since export snapshot')


def export(root,output):
    root=Path(root).resolve();output=Path(output).resolve()
    require(output.is_relative_to(root) and not output.exists(),'Fresh confined output directory required; evidence is never overwritten')
    snapshot=source_snapshot()
    data,files=projection(root)
    verify_source_snapshot(snapshot)
    files['data.json']=encoded(data)
    files['evidence/independent-review-summary.json']=encoded(data['independent_review'])
    for alias,source in ASSETS.items():files[alias]=snapshot[source]
    # Only the exact whitelist is published. No generic repository/evidence API.
    manifest={'schema_version':'synthetic-xrd-operator-bundle-candidate-2','recorded_only':True,
        'private_source_files_published':False,'files':{name:sha(raw) for name,raw in files.items()},
        'export_source_sha256':{name:sha(raw) for name,raw in snapshot.items()}}
    output.mkdir(parents=True)
    for name,raw in files.items():
        target=(output/name).resolve();require(target.is_relative_to(output),'Export alias escaped output')
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as stream:stream.write(raw)
    (output/'manifest.json').write_bytes(encoded(manifest))
    require(all(sha((output/name).read_bytes())==digest for name,digest in manifest['files'].items()),'Retained export bytes changed')
    verify_source_snapshot(snapshot)
    return manifest


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=export(args.root,args.output);print(json.dumps({'files':len(result['files']),'recorded_only':True}))
