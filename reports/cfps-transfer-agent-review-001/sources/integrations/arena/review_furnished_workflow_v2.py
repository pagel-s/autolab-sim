"""Read-only independent native-workflow review and actual-record mutation probes.

No simulator, model, physics step or evidence rewrite is performed. Mutations are
copies in assessor memory. Passing these checks does not establish empirical
fidelity, general manipulation, safety outside monitored bodies or LLM benefit.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
import numpy as np
from integrations.arena.furnished_workflow_audit_v3 import audit,reward_stream_checks
from integrations.arena.furnished_workflow_audit_v2 import episode_lineage_checks
from labenv.adaptive_source_closure_v3 import application_dependencies
from labenv.native_spatial_profile_v1 import validate_solid_discretization
from labenv.owned_command import watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.spatial_fem import elastic_evidence


def trace_checks(trace,parameters):
    frames=trace['frames']
    recomputed=[elastic_evidence(trace['rest_positions_m'],f['positions_m'],trace['tetrahedra'],parameters['young_pa'],parameters['poisson'])for f in frames]
    return dict(
        all_sixty_one_actual_solver_frames_present=len(frames)==61,
        trace_specimen_identity_exact=trace['specimen_id']==parameters['specimen_id'],
        constitutive_parameters_match_submission=all(trace['material'][key]==parameters[key]for key in ('young_pa','poisson')),
        solver_rest_volume_density_match_loaded_mass=bool(recomputed)and math.isclose(
            recomputed[0]['rest_volume_m3']*trace['material']['density_kg_m3'],parameters['mass_kg'],rel_tol=1e-5),
        every_frame_energy_matches_independent_nodal_calculation=all(math.isclose(
            observed['energy_J'],expected['energy_J'],rel_tol=1e-6,abs_tol=1e-12)for observed,expected in zip(frames,recomputed)),
        every_frame_volume_domain_matches_nodal_calculation=all(math.isclose(
            observed['min_volume_ratio'],expected['min_volume_ratio'],rel_tol=1e-6,abs_tol=1e-9)and expected['min_volume_ratio']>.1
            for observed,expected in zip(frames,recomputed)),
        every_frame_height_matches_actual_nodes=all(math.isclose(f['height_m'],float(np.ptp(np.asarray(f['positions_m'])[:,2])),rel_tol=1e-6,abs_tol=1e-9)for f in frames))


def native_mesh_checks(capture,frame,network,world,job_id):
    station=next(s for s in network['stations']if s['id']==network['spatial_instrument']['station'])
    points=np.asarray(frame['positions_m'])+[station['sample_position_m'][0],station['sample_position_m'][1],network['spatial_instrument']['lower_surface_z_m']]
    return dict(actual_native_readback_world_job_bound=capture['world']==world and capture['job_id']==job_id,
                actual_native_mesh_matches_exact_solver_frame=np.allclose(points,capture['points_m'],atol=1e-6,rtol=0.))


def reset_checks(rows):
    return dict(explicit_neighbor_reset_evidence=bool(rows)and any(row['other_worlds']for row in rows),
                neighbor_measurements_and_assays_unchanged=bool(rows)and all(row['before'][i]==row['after'][i]for row in rows for i in row['other_worlds']),
                reset_does_not_step_physics=bool(rows)and all(row['physics_step_before']==row['physics_step_after']for row in rows))


def grounded(frames):
    return bool(frames)and all(.12<pose[2]<.25 for frame in frames for pose in frame['robot_root_pose_m_xyzw'])


def main():
    watch_parent()
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--after-owner-record',type=Path)
    args=parser.parse_args();folder=args.input.resolve();out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    names=['integrations/arena/review_furnished_workflow_v2.py','integrations/arena/furnished_workflow_audit_v2.py',
           'integrations/arena/furnished_workflow_audit_v1.py','labenv/spatial_fem.py','labenv/owned_command.py','labenv/owned_job_dependency.py']
    names+=['integrations/arena/furnished_workflow_audit_v3.py','labenv/native_spatial_profile_v1.py','labenv/native_reward_contract_v1.py']
    names=[str(path.relative_to(ROOT))for path in application_dependencies(ROOT,names)]
    hashes={}
    for name in names:
        raw=(ROOT/name).read_bytes();hashes[name]=hashlib.sha256(raw).hexdigest()
        target=out/'sources'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    (out/'admission.json').write_text(json.dumps(dict(source_sha256=hashes,input=str(folder),scope=__doc__),indent=2)+'\n')
    result=dict(status='failed',scope=__doc__,checks=[],mutations=[],source_sha256=hashes,
                physics_started=False,evidence_rewritten=False,empirical_validation=False,agent_improvement_claim=False)
    def check(name,passed,**details):
        result['checks'].append(dict(name=name,passed=bool(passed),**details))
    def probe(name,values,**details):
        rejected=[name for name,passed in values.items()if not passed]
        result['mutations'].append(dict(mutation=name,rejected=bool(rejected),rejected_by=rejected,**details))
    try:
        if args.after_owner_record:
            wait_for_owner(args.after_owner_record,on_observation=lambda value:(out/'dependency.json').write_text(json.dumps(value,indent=2)+'\n'))
        for name,sha in hashes.items():
            if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha:raise ValueError('Reviewer source changed while queued:'+name)
        original=json.loads((folder/'qualification.json').read_text())
        if original.get('status')!='passed':raise ValueError('Native producer qualification is not passed:'+str(original.get('error',original.get('status'))))
        assessed=audit(folder,ROOT)
        (out/'independent-assessment.json').write_text(json.dumps(assessed,indent=2)+'\n')
        check('original_complete_bounded_workflow_independently_reassessed',assessed['status']=='passed')
        record=json.loads((folder/'execution.json').read_text());network=json.loads((folder/'network.json').read_text())
        trajectories=json.loads((folder/'trajectories.json').read_text())
        for episode in record['completed_episodes']:
            world,epoch=episode['id'],episode['epoch'];prefix=f'world-{world}-epoch-{epoch}:'
            events=episode['events'];submitted=next(e for e in events if e.get('outcome')=='assay_submitted')
            assay=next(e for e in events if e.get('outcome')=='assay')
            load=next(e for e in events if e.get('outcome')=='spatial_loading_observation')
            raw=Path(assay['result']['trace_artifact']).read_bytes();trace=json.loads(raw)
            check(prefix+'physical_load_true_mass_and_solver_mass_are_exact',load['body_mass_kg']==episode['terminal_evaluation']['true_body_mass_kg']==submitted['parameters']['mass_kg'])
            check(prefix+'actual_trace_digest_matches',hashlib.sha256(raw).hexdigest()==assay['result']['trace_sha256'])
            for name,passed in trace_checks(trace,submitted['parameters']).items():check(prefix+name,passed)
            validate_solid_discretization(trace,submitted['parameters'])
            check(prefix+'actual_cells5_grid_independently_verified',True)
            changed=deepcopy(episode);changed['id']=(world+1)%record['num_envs']
            probe('world_identity_swap',episode_lineage_checks(changed,network),world=world,epoch=epoch)
            changed=deepcopy(episode);accepted=next(e for e in changed['events']if e.get('outcome')=='result_accepted');accepted['mass_kg']*=1.02
            changed['terminal_evaluation'].update(measured_mass_kg=accepted['mass_kg'],relative_mass_error=abs(accepted['mass_kg']/changed['terminal_evaluation']['true_body_mass_kg']-1))
            probe('accepted_mass_changed_two_percent_inside_old_tolerance',episode_lineage_checks(changed,network),world=world,epoch=epoch)
            changed=deepcopy(episode);accepted=next(e for e in changed['events']if e.get('outcome')=='result_accepted');ai=changed['events'].index(accepted)
            revision=accepted['revision']+1;changed['events'].insert(ai,dict(world=world,epoch=epoch,step=accepted['step'],outcome='support_withdrawal_started',revision=revision))
            accepted['revision']=changed['terminal_evaluation']['revision']=revision
            probe('stale_mass_relabelled_after_new_support_mutation',episode_lineage_checks(changed,network),world=world,epoch=epoch)
            changed=deepcopy(episode);accepted=next(e for e in changed['events']if e.get('outcome')=='result_accepted');changed['events'].remove(accepted);changed['events'].insert(len(changed['events'])-1,accepted)
            probe('acceptance_after_archive',episode_lineage_checks(changed,network),world=world,epoch=epoch)
            changed=deepcopy(episode);grasp=next(e for e in changed['events']if e.get('outcome')=='bilateral_grasp');changed['events'].remove(grasp)
            probe('missing_actual_bilateral_grasp',episode_lineage_checks(changed,network),world=world,epoch=epoch)
            changed=deepcopy(trace);changed['frames'][27]['energy_J']*=1.5
            probe('trace_frame_energy_changed_without_matching_nodes',trace_checks(changed,submitted['parameters']),world=world,epoch=epoch)
            changed=deepcopy(episode);next(e for e in changed['events']if e.get('outcome')=='assay')['result']['specimen_id']='other-specimen'
            probe('other_specimen_result',episode_lineage_checks(changed,network),world=world,epoch=epoch)
            captures=[c for c in record['material_readbacks']if c['world']==world and c['job_id']==submitted['job_id']]
            for capture in captures:
                data=json.loads((folder/capture['path']).read_text());frame=trace['frames'][capture['frame']]
                for name,passed in native_mesh_checks(data,frame,network,world,submitted['job_id']).items():check(prefix+str(capture['frame'])+':'+name,passed)
                applied=next(e for e in events if e.get('outcome')=='spatial_mesh_applied'and e['job_id']==submitted['job_id']and e['frame']==capture['frame'])
                check(prefix+str(capture['frame'])+':readback_after_actual_native_integration',data['observed_step']==applied['step']+8)
            first=captures[0];changed=json.loads((folder/first['path']).read_text());changed['points_m'][0][0]+=.001
            probe('native_mesh_node_shifted_one_millimeter',native_mesh_checks(changed,trace['frames'][first['frame']],network,world,submitted['job_id']),world=world,epoch=epoch)
        stream=[json.loads(line)for line in (folder/'training-rewards.jsonl').read_bytes().splitlines()]
        for name,passed in reward_stream_checks(record,network,stream).items():check(name,passed)
        changed=deepcopy(stream);changed[0]['rows'][0]['actual_returned_reward']+=.01
        probe('actual_sdk_reward_changed_inside_raw_step_stream',reward_stream_checks(record,network,changed))
        changed=deepcopy(stream);changed[0]['rows'][0]['components']['time_cost']=0.
        probe('elapsed_physical_time_cost_erased',reward_stream_checks(record,network,changed))
        changed=deepcopy(stream);terminal=next(row for entry in changed for row in entry['rows']if row['terminal_assessment']['measurement_valid']is not None)
        terminal['terminal_assessment']['measurement_valid']=not terminal['terminal_assessment']['measurement_valid']
        probe('private_measurement_validity_component_flipped',reward_stream_checks(record,network,changed))
        changed=deepcopy(stream);changed.insert(1,deepcopy(changed[0]))
        probe('duplicate_native_sdk_step_reinserted',reward_stream_checks(record,network,changed))
        changed=deepcopy(record);partial=next(row for row in changed['resets']if len(row['worlds'])<record['num_envs'])
        partial['worlds']=[]
        probe('native_reward_epoch_reset_proof_removed',reward_stream_checks(changed,network,stream))
        for name,passed in reset_checks(record['reset_scientific_lineage']).items():check(name,passed)
        changed=deepcopy(record['reset_scientific_lineage']);partial=next(row for row in changed if row['other_worlds']);partial['after'][partial['other_worlds'][0]]['mass']={'kg':.012,'revision':999}
        probe('neighbor_measurement_changed_by_selected_reset',reset_checks(changed))
        check('actual_chassis_samples_grounded',grounded(trajectories))
        changed=deepcopy(trajectories[:1]);changed[0]['robot_root_pose_m_xyzw'][0][2]=-44.96107864379883
        probe('actual_previous_freefall_regression',dict(grounded=grounded(changed)))
        check('all_original_assessor_inputs_unchanged',all(hashlib.sha256((folder/name).read_bytes()).hexdigest()==sha for name,sha in assessed['input_sha256'].items()))
        check('reviewer_sources_unchanged',all(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha for name,sha in hashes.items()))
        result.update(status='passed'if all(c['passed']for c in result['checks'])and all(m['rejected']for m in result['mutations'])else'failed_checks',
                      input_sha256=assessed['input_sha256'],original_native_assessment_passed=assessed['status']=='passed')
        result['native_complete_bounded_workflow_qualified']=result['status']=='passed'
    except BaseException as exc:
        result['error']=repr(exc)
        raise
    finally:
        (out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(dict(status=result['status'],checks=len(result['checks']),actual_record_mutations=len(result['mutations'])),indent=2))
    return 0 if result['status']=='passed'else 1


if __name__=='__main__':raise SystemExit(main())
