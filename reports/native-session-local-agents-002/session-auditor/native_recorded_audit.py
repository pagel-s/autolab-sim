"""Independently check source bytes, SI curve replay and physical-body inputs."""
import csv
from functools import lru_cache
import hashlib
import io
import json
import math
from pathlib import Path
import zipfile

from scripts.recorded_materials import ARCHIVE_SHA256,PARAMETERS_SHA256

ROOT=Path(__file__).resolve().parents[1]


@lru_cache(maxsize=128)
def source_record(campaign,n,theta,r,t):
    file=ROOT/'.cache/datasets/CrossedBarrel.zip'
    with file.open('rb') as stream:
        if hashlib.file_digest(stream,'sha256').hexdigest()!=ARCHIVE_SHA256:raise ValueError('Published archive bytes changed')
    member=f'RawData_{campaign}/n{n:g}_theta{theta:g}_r{r:g}_t{t:g}.csv'
    with zipfile.ZipFile(file) as archive:
        raw=archive.read(member);table=archive.read('parameterspace.csv')
    if hashlib.sha256(table).hexdigest()!=PARAMETERS_SHA256:raise ValueError('Published table changed')
    rows=[{k.strip():v for k,v in row.items()} for row in csv.DictReader(io.StringIO(table.decode('utf-8-sig')))]
    found=[row for row in rows if all(float(row[k])==v for k,v in dict(campaignid=campaign,n=n,theta=theta,r=r,t=t).items())]
    if len(found)!=1:raise ValueError('Unique published specimen required')
    lines=raw.decode('utf-8-sig').splitlines()
    if lines[:3]!=['Raw Data','Time,Displacement,Force','(s),(mm),(kN)']:raise ValueError('Unexpected source units')
    curve=[[float(a),float(b)*.001,float(c)*1000] for a,b,c in csv.reader(lines[3:]) if a]
    return found[0],curve,member,hashlib.sha256(raw).hexdigest()


def record_matches(parameters,result,folder):
    try:
        row,curve,member,sha=source_record(**parameters['compression'])
        artifact=result['curve_artifact'];path=(Path(folder)/artifact['path']).resolve()
        if not path.is_relative_to(Path(folder).resolve()/'recorded-curves'):return False
        raw=path.read_bytes();diagnostics=result['diagnostics']
        return (result.get('provider')=='recorded_compression' and result.get('provenance')=='recorded_data'
            and result.get('source_integrity_verified') is True and result.get('sample_id')==parameters['specimen_id']
            and result.get('record')==member and result.get('curve_sha256')==sha and result.get('parameters_sha256')==PARAMETERS_SHA256
            and result.get('source_parameters')==row and result.get('recorded_mass_kg')==float(row['mass'])/1000
            and result.get('author_reported_toughness_J')==float(row['toughness'])
            and hashlib.sha256(raw).hexdigest()==artifact['sha256'] and json.loads(raw)==curve and result.get('curve_rows')==len(curve)
            and diagnostics.get('peak_force_N')==max(r[2] for r in curve)
            and diagnostics.get('acquisition_duration_s')==curve[-1][0]-curve[0][0]
            and math.isclose(diagnostics.get('signed_machine_work_J',float('nan')),sum((a[2]+b[2])*.5*(b[1]-a[1]) for a,b in zip(curve,curve[1:])),rel_tol=1e-10,abs_tol=1e-10))
    except (OSError,KeyError,ValueError,TypeError,IndexError):return False
