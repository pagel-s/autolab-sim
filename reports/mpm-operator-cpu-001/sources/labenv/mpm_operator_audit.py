"""Independent structural namespace checks; never numerical/material qualification."""
import hashlib
import json
from pathlib import Path

import numpy as np


def partition_owner(offsets,count):
    offsets=np.asarray(offsets)
    if offsets.ndim!=1 or len(offsets)<2 or not np.issubdtype(offsets.dtype,np.integer)or offsets[0]!=0 or offsets[-1]!=count or np.any(np.diff(offsets)<0):
        raise ValueError('Complete monotone integer environment offsets required')
    return np.searchsorted(offsets,np.arange(count),side='right')-1


def matrix_ownership(offsets,columns,values,row_environment,column_environment):
    offsets=np.asarray(offsets);columns=np.asarray(columns);values=np.asarray(values)
    rows=np.asarray(row_environment);cols=np.asarray(column_environment)
    if (offsets.shape!=(len(rows)+1,)or not np.issubdtype(offsets.dtype,np.integer)or offsets[0]!=0
            or np.any(np.diff(offsets)<0)or columns.ndim!=1 or not np.issubdtype(columns.dtype,np.integer)
            or offsets[-1]!=len(columns)or len(values)!=len(columns)or np.any(columns<0)or np.any(columns>=len(cols))
            or not np.isfinite(values).all()or not np.isfinite(rows).all()or not np.isfinite(cols).all()
            or np.any(rows<0)or np.any(cols<0)or np.any(rows!=np.floor(rows))or np.any(cols!=np.floor(cols))):
        raise ValueError('Finite complete block-CSR matrix and geometry-derived environments required')
    row_index=np.repeat(np.arange(len(rows)),np.diff(offsets));nonzero=np.any(values.reshape(len(values),-1)!=0,axis=1)if len(values)else np.zeros(0,dtype=bool)
    crossing=(rows[row_index]!=cols[columns])&nonzero
    return dict(nonzero_blocks=int(nonzero.sum()),cross_world_nonzero_blocks=int(crossing.sum()),
        maximum_cross_world_absolute_entry=float(np.max(np.abs(values[crossing])))if crossing.any()else 0.,
        passed=not crossing.any(),criterion='Exactly zero nonzero off-world blocks; no response tolerance is relaxed.')


def assess_arrays(meta,arrays):
    checks=[];matrices={}
    def check(name,value):checks.append(dict(name=name,passed=bool(value)))
    worlds=meta['world_count'];geometries={}
    for space in ('velocity','strain','collider'):
        env=arrays[space+'_geometry_environment'];n=len(env);offsets=arrays[space+'_environment_offsets'];owners=partition_owner(offsets,n)
        valid=np.isfinite(env)&(env>=0)&(env<worlds)&(env==np.floor(env))
        check(space+'_all_nodes_have_geometry_environment',valid.all())
        check(space+'_packed_offsets_match_independent_geometry_annotation',valid.all()and np.array_equal(env,owners))
        geometries[space]=env
    ids=arrays['collider_ids'];known=ids>=0;collider_world=arrays['native_collider_world'];bodies=arrays['native_collider_body'];body_world=arrays['native_body_world']
    check('finite_valid_native_collider_ids',ids.ndim==1 and np.issubdtype(ids.dtype,np.integer)and len(ids)==len(geometries['collider'])and np.all(ids[known]<len(collider_world)))
    if np.any(ids[known]>=len(collider_world)):raise ValueError('Collider identity outside native table')
    assigned=collider_world[ids[known]];expected=geometries['collider'][known]
    check('active_nodes_query_only_their_actual_geometry_world',len(expected)>0 and np.array_equal(assigned,expected))
    check('collider_bodies_belong_to_their_declared_world',np.all(bodies>=0)and np.all(bodies<len(body_world))and np.array_equal(body_world[bodies],collider_world))
    friction=arrays['collider_friction'];sentinel=np.asarray(meta['friction_markers'])
    check('friction_marker_from_same_geometry_world',len(friction)==len(ids)and np.isfinite(friction).all()
          and np.all(expected==np.floor(expected))and np.all((expected>=0)&(expected<worlds))
          and np.allclose(friction[known],sentinel[expected.astype(int)],rtol=0.,atol=1e-6))
    active_counts=[int(np.sum(expected==i))for i in range(worlds)]
    check('contact_lookup_exercised_in_every_world',all(n>0 for n in active_counts))
    for name,row,col in [('strain','strain','velocity'),('compliance','strain','strain'),('collider','collider','velocity')]:
        result=matrix_ownership(*(arrays[name+'_'+key]for key in ('offsets','columns','values')),geometries[row],geometries[col]);matrices[name]=result
        check(name+'_no_off_world_nonzero_matrix_blocks',result['passed'])
    return dict(checks=checks,matrices=matrices,active_collider_nodes_per_world=active_counts,
        structural_checks_passed=all(c['passed']for c in checks))


def audit_run(folder):
    folder=Path(folder).resolve();checks=[];inputs={};error=None;result=None
    def bind(name,digest=None):
        path=(folder/name).resolve()
        if not path.is_relative_to(folder)or not path.is_file():raise ValueError('Missing or escaping operator evidence')
        raw=path.read_bytes();sha=hashlib.sha256(raw).hexdigest();inputs[name]=sha
        if digest is not None and sha!=digest:raise ValueError('Operator evidence changed')
        return raw
    try:
        meta=json.loads(bind('operator.json'));bind('operator-arrays.npz',meta['arrays_sha256'])
        for name,digest in meta['source_sha256'].items():bind('sources/'+name,digest)
        for name,digest in meta['runtime_source_sha256'].items():bind('runtime-sources/'+name,digest)
        checks.append(dict(name='operator_only_scope_without_physics_or_root_cause_upgrade',passed=meta['status']=='assembled_operator_snapshot'
            and meta['solver_iterations_executed']==0 and meta['particle_advection_executed']is False and meta['numerically_qualified']is False
            and meta['integrated_native_instrument']is False and meta['empirically_validated']is False and meta['root_cause_established']is False))
        with np.load(folder/'operator-arrays.npz',allow_pickle=False)as archive:result=assess_arrays(meta,{k:archive[k]for k in archive.files})
        checks.extend(result['checks'])
    except (OSError,ValueError,KeyError,IndexError,TypeError)as exc:error=repr(exc);checks.append(dict(name='complete_readable_operator_evidence',passed=False))
    return dict(status='operator_checks_passed'if checks and all(c['passed']for c in checks)else'operator_checks_failed',checks=checks,error=error,
        measurements=result,input_sha256=inputs,audit_source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        numerical_qualification=False,native_instrument_qualification=False,empirical_validation=False,root_cause_established=False,
        scope='Structural CPU/GPU operator snapshot only. No iterative convergence, cycle response, native coupling or material fidelity is qualified.')
