"""Public-only Gaussian-process UCB acquisition for finite material libraries.

Fixed RBF hyperparameters and a heuristic uncertainty multiplier, inspired by
Srinivas et al., ICML 2010: https://icml.cc/Conferences/2010/papers/422.pdf
This is a reference acquisition tool, not a calibrated confidence guarantee or
an LLM. It receives only public geometry and completed, retrieved measurements.
"""
import math
import numpy as np


def propose(candidates,released_scores,*,uncertainty_multiplier=2.,length_scale=.5):
    if not candidates or not math.isfinite(uncertainty_multiplier) or uncertainty_multiplier<0 or not math.isfinite(length_scale) or length_scale<=0:
        raise ValueError('Finite acquisition settings and a nonempty public catalog required')
    ids=[c['id'] for c in candidates]
    if len(set(ids))!=len(ids) or set(released_scores)-set(ids):raise ValueError('Unknown or duplicate candidate')
    x=np.array([[c['geometry'][k] for k in ('n','theta','r','t')] for c in candidates],dtype=float)
    if not np.isfinite(x).all():raise ValueError('Finite public geometry required')
    x=(x-x.min(axis=0))/np.maximum(np.ptp(x,axis=0),1e-12)
    observed=[i for i,c in enumerate(candidates) if c['id'] in released_scores]
    untested=[i for i,c in enumerate(candidates) if not c['tested'] and c['id'] not in released_scores]
    if not untested:raise ValueError('No untested candidates remain')
    y=np.array([released_scores[ids[i]] for i in observed],dtype=float)
    if not np.isfinite(y).all() or (y<0).any():raise ValueError('Only finite nonnegative released scores accepted')
    # Two reproducible geometric exploration points avoid pretending that a
    # one-observation posterior has a calibrated objective scale.
    if len(observed)<2:
        distance=np.linalg.norm(x-x.mean(axis=0),axis=1) if not observed else np.linalg.norm(x-x[observed[0]],axis=1)
        chosen=max(untested,key=lambda i:(float(distance[i]),ids[i]))
        return dict(candidate=ids[chosen],method='public geometry initialization',observations_used=len(observed),
                    predictions=[],rationale='Explore public geometry before fitting outcome dependence')
    log_y=np.log1p(y);center=float(log_y.mean());scale=max(float(log_y.std()),.1)
    z=(log_y-center)/scale
    def kernel(a,b):return np.exp(-.5*np.sum((a[:,None,:]-b[None,:,:])**2,axis=-1)/length_scale**2)
    train=x[observed];K=kernel(train,train)+np.eye(len(train))*1e-6
    L=np.linalg.cholesky(K)
    cross=kernel(x,train);alpha=np.linalg.solve(L.T,np.linalg.solve(L,z))
    mean=cross@alpha
    projected=np.linalg.solve(L,cross.T)
    variance=np.maximum(0.,1.-np.sum(projected**2,axis=0))
    std=np.sqrt(variance);ucb=mean+uncertainty_multiplier*std
    chosen=max(untested,key=lambda i:(float(ucb[i]),ids[i]))
    return dict(candidate=ids[chosen],method='fixed RBF Gaussian-process UCB',observations_used=len(observed),
        rationale='Maximize posterior mean plus a declared uncertainty allowance on standardized log1p(J/kg)',
        hyperparameters=dict(length_scale=length_scale,uncertainty_multiplier=uncertainty_multiplier,diagonal_regularizer=1e-6),
        predictions=[dict(candidate=ids[i],tested=i in observed,mean_log1p_score=center+scale*float(mean[i]),
            std_log1p_score=scale*float(std[i]),acquisition_standardized=float(ucb[i])) for i in range(len(ids))],
        uncertainty_scope='Model posterior under fixed assumptions; not empirically calibrated intervals')
