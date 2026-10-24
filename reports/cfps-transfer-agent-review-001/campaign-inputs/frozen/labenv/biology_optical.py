"""Device-job adapters for finite recorded optical scans, not fresh reactions."""
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

from .biology_source_panel import SourcePanel,role_recipes,REVISION
from .biology_acquisition import RawAcquisition,RecordedReaderSequence,independent_units

ROOT=Path(__file__).resolve().parents[1]


def optical_sources(providers,*,catalog_path=None,source_root=None):
    """Share acquisition state across steps using the same selected source panel."""
    selected={step:spec for step,spec in providers.items()if spec['kind']=='cell_free_optical'}
    if not selected:return {}
    config=json.loads(Path(catalog_path or ROOT/'configs/biology.matched-panels.json').read_text())
    if config['source_revision']!=REVISION:raise ValueError('Pinned optical source revision required')
    base=Path(source_root or ROOT/'.cache/active_learning_cell_free').resolve()
    def raw(spec):
        path=(base/spec['member']).resolve()
        if not path.is_relative_to(base):raise ValueError('Optical source escaped the pinned checkout')
        return path.read_bytes()
    roles=role_recipes(raw(config['role_source']),config['role_source'])
    panels={}
    for cohort in config['cohorts']:
        for spec in [cohort['conditioning'],*cohort['comparisons']]:
            if spec['panel']in panels:raise ValueError('Ambiguous optical panel identity')
            panels[spec['panel']]=(cohort['lysate'],spec)
    shared={};result={}
    for step,provider in selected.items():
        if (set(provider)-{'kind','panel','duration_s'}or not isinstance(provider.get('panel'),str)
                or provider['panel']not in panels):raise ValueError('Explicit supported optical panel required')
        duration=provider.get('duration_s',0.)
        if type(duration)not in(int,float)or not math.isfinite(duration)or not 0<=duration<=600:raise ValueError('Finite authored reader duration in [0,600] required')
        name=provider['panel']
        if name not in shared:
            lysate,spec=panels[name];acquisition=config['acquisitions'][spec['source_plate']]
            panel=SourcePanel(raw(spec),spec,lysate=lysate,roles=roles)
            shared[name]=RecordedReaderSequence(panel,RawAcquisition(raw(acquisition),acquisition))
        result[step]=shared[name]
    return result


def public_optical_result(raw):
    """Release stable opaque ancestry, without private paths or source checksums."""
    independent_units([raw])
    plate='plate-record-'+hashlib.sha256(('autolab-optical-public-1:'+raw['raw_acquisition_sha256']).encode()).hexdigest()
    groups=[]
    for group in raw['groups']:
        row={k:deepcopy(group[k])for k in ('formulation','lysate','composition','source_role')}
        row['observations']=[dict(well=v['well'],reaction_id=plate+':'+v['well'],
            fluorescence_au=v['fluorescence_au'],quality=v['quality'])for v in group['observations']]
        groups.append(row)
    return dict(schema_version='public-plate-optical-1',job_id=raw['job_id'],provenance='recorded_data',
        acquisition_kind='recorded_optical_scan',plate_record_id=plate,readout_id=plate+':scan:'+str(raw['scan_index']),
        scan_index=raw['scan_index'],groups=groups,new_preparations_generated=0,independent_lysate_batches=None,
        units='instrument arbitrary fluorescence units',
        limitation='Finite recorded optical scan of the same original reaction wells. Another job or scan is not a new preparation. Raw reported values are not processed accepted endpoints. Scan order does not establish elapsed time or kinetics.')
