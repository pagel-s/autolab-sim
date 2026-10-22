"""Published compression replay behind an actually loaded native instrument.

Numerator is author-reported absorbed energy; denominator is the contact balance
measurement. This does not simulate buckling, fracture or new material response.
"""
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from scripts.recorded_materials import RecordedCompression


@lru_cache(maxsize=64)
def record(campaign,n,theta,r,t):
    return RecordedCompression(campaign=campaign,n=n,theta=theta,r=r,t=t)


def specimen_record(specimen):
    if 'compression' not in specimen:raise ValueError('A published compression source is required')
    replay=record(**specimen['compression'])
    if abs(specimen['mass_kg']/replay.mass_kg-1)>1e-10:raise ValueError('Physical specimen mass must match its published source record')
    return replay


def solve_records(inputs,output):
    results=[];output=Path(output);directory=output/'recorded-curves';directory.mkdir(exist_ok=True)
    for item in inputs:
        replay=record(**item['compression'])
        value=replay.result(item['specimen_id'],'source-replay')
        curve=value.pop('curve');value.pop('job_id')
        raw=json.dumps(curve,separators=(',',':')).encode();sha=hashlib.sha256(raw).hexdigest()
        file=directory/(sha+'.json')
        if file.exists() and file.read_bytes()!=raw:raise RuntimeError('Curve artifact collision')
        if not file.exists():file.write_bytes(raw)
        value.update(provider='recorded_compression',source_integrity_verified=True,
            curve_artifact=dict(path=str(file.relative_to(output)),sha256=sha),diagnostics=replay.diagnostics,
            geometry_role='mass-matched rigid cuboid handling proxy',
            limitation='Published curve replay after contact loading; not simulated deformation or a new experiment.')
        results.append(value)
    return results
