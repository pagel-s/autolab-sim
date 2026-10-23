"""Source-trained fixed-kernel GP prior for public printed-material geometry.

Training outcomes are explicit offline source data. Prediction takes geometry
only and never opens a source table, calibration label or evaluation outcome.
Any calibrated profile has a separate source assessment; GP variance alone is
not a confidence guarantee or a physically validated material model.
"""
from copy import deepcopy
import math

import numpy as np

FEATURES = ('n','theta','r','t')


def geometry_matrix(candidates):
    if not isinstance(candidates,list)or not candidates:raise ValueError('Nonempty public candidate list required')
    ids=[c['id']for c in candidates]
    if any(not isinstance(key,str)or not key for key in ids)or len(set(ids))!=len(ids):raise ValueError('Distinct public candidate IDs required')
    if any(set(c['geometry'])!=set(FEATURES)or any(type(c['geometry'][k])not in(int,float)for k in FEATURES)for c in candidates):
        raise ValueError('Exactly four numeric public geometry fields required')
    x=np.asarray([[c['geometry'][key]for key in FEATURES]for c in candidates],dtype=np.float64)
    if not np.isfinite(x).all():raise ValueError('Finite geometry required')
    return ids,x


def kernel(a,b,length_scale):
    return np.exp(-.5*np.sum((a[:,None,:]-b[None,:,:])**2,axis=-1)/length_scale**2)


class FixedMaterialPrior:
    def __init__(self,metadata,arrays):
        self.metadata=deepcopy(metadata);self.arrays={k:np.array(v,dtype=np.float64,copy=True)for k,v in arrays.items()}
        required={'normalized_training_geometry','cholesky','weights','feature_min','feature_span'}
        if set(self.arrays)!=required:raise ValueError('Complete fixed-prior arrays required')
        x=self.arrays['normalized_training_geometry'];n=len(x)
        if (x.shape!=(n,4)or n<2 or self.arrays['cholesky'].shape!=(n,n)or self.arrays['weights'].shape!=(n,)
            or self.arrays['feature_min'].shape!=(4,)or self.arrays['feature_span'].shape!=(4,)
            or not all(np.isfinite(v).all()for v in self.arrays.values())or np.any(self.arrays['feature_span']<=0)
            or np.any(np.diag(self.arrays['cholesky'])<=0)or np.any(np.triu(self.arrays['cholesky'],1)!=0)
            or metadata.get('schema_version')!='fixed-material-prior-1' or metadata.get('training_count')!=n
            or metadata.get('features')!=list(FEATURES)
            or metadata.get('adaptive_coverage_qualified')is not False or metadata.get('physical_validation')is not False
            or any(type(metadata.get(k))not in(int,float)or not math.isfinite(metadata[k])for k in ('length_scale','diagonal_regularizer','target_log_mean','target_log_scale'))
            or metadata['length_scale']<=0 or metadata['diagonal_regularizer']<=0 or metadata['target_log_scale']<=0):
            raise ValueError('Finite consistent GP training state required')
        expected=kernel(x,x,metadata['length_scale'])+np.eye(n)*metadata['diagonal_regularizer']
        if not np.allclose(self.arrays['cholesky']@self.arrays['cholesky'].T,expected,rtol=1e-10,atol=1e-10):
            raise ValueError('Stored factor differs from the declared kernel')

    @classmethod
    def fit(cls,candidates,scores,*,length_scale=.5,diagonal_regularizer=1e-6):
        ids,x=geometry_matrix(candidates)
        if (set(scores)!=set(ids)or any(type(v)not in(int,float)or not math.isfinite(v)or v<0 for v in scores.values())
            or type(length_scale)not in(int,float)or not math.isfinite(length_scale)or length_scale<=0
            or type(diagonal_regularizer)not in(int,float)or not math.isfinite(diagonal_regularizer)or diagonal_regularizer<=0):
            raise ValueError('Exact finite training outcomes and fixed kernel settings required')
        minimum=x.min(axis=0);span=np.maximum(np.ptp(x,axis=0),1e-12);x=(x-minimum)/span
        logs=np.log1p([scores[key]for key in ids]);center=float(logs.mean());scale=max(float(logs.std()),.1)
        matrix=kernel(x,x,length_scale)+np.eye(len(x))*diagonal_regularizer;factor=np.linalg.cholesky(matrix)
        weights=np.linalg.solve(factor.T,np.linalg.solve(factor,(logs-center)/scale))
        metadata=dict(schema_version='fixed-material-prior-1',training_count=len(x),features=list(FEATURES),length_scale=length_scale,
            diagonal_regularizer=diagonal_regularizer,target_log_mean=center,target_log_scale=scale,
            scope=__doc__,adaptive_coverage_qualified=False,physical_validation=False)
        return cls(metadata,dict(normalized_training_geometry=x,cholesky=factor,weights=weights,feature_min=minimum,feature_span=span))

    def predict(self,candidates):
        ids,x=geometry_matrix(candidates);x=(x-self.arrays['feature_min'])/self.arrays['feature_span'];meta=self.metadata
        cross=kernel(x,self.arrays['normalized_training_geometry'],meta['length_scale'])
        mean=meta['target_log_mean']+meta['target_log_scale']*(cross@self.arrays['weights'])
        projected=np.linalg.solve(self.arrays['cholesky'],cross.T)
        variance=meta['target_log_scale']**2*np.maximum(0.,1.-np.sum(projected**2,axis=0))
        return [dict(candidate=key,mean_log1p_score=float(mu),std_log1p_score=float(math.sqrt(var)),
            adaptive_coverage_qualified=False,physical_validation=False)for key,mu,var in zip(ids,mean,variance)]
