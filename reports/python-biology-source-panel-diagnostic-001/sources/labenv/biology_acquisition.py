"""Finite recorded optical acquisitions with explicit reaction/technical ancestry.

The source's Time_1..Time_5 columns are ordered readouts, not inferred timestamps
or independent reactions. Endpoint processing and raw readouts stay distinct.
"""
from collections import Counter
from copy import deepcopy
import csv
import hashlib
import io
import math
import re

from .biology_repeat_validation import composition_key


class RawAcquisition:
    def __init__(self,raw,spec):
        self.sha256=hashlib.sha256(raw).hexdigest();self.spec=deepcopy(spec)
        if self.sha256!=spec['sha256']:raise ValueError('Raw acquisition checksum mismatch')
        if not spec['member'].startswith('controls_analysis_plates/')or '..'in spec['member'].split('/')or not spec['member'].endswith('/tecan_results.csv'):raise ValueError('Pinned raw acquisition member required')
        table=csv.DictReader(io.StringIO(raw.decode()))
        if table.fieldnames!=['name',*(f'Time_{i}'for i in range(1,6))]:raise ValueError('Five explicitly ordered source readouts required')
        self.wells={}
        for row in table:
            well=row['name']
            if not re.fullmatch(r'[A-P](?:[1-9]|1[0-9]|2[0-4])',well)or well in self.wells:raise ValueError('Unique valid raw source wells required')
            values=[]
            for i in range(1,6):
                text=row[f'Time_{i}']
                try:value=float(text)
                except ValueError:value=float('nan')
                values.append(dict(fluorescence_au=value if math.isfinite(value)and value>=0 else None,
                    quality='raw_reported'if math.isfinite(value)and value>=0 else'instrument_unusable',source_text=text))
            self.wells[well]=values
        if not self.wells:raise ValueError('Nonempty raw acquisition required')

    def bind_endpoint(self,panel):
        if self.spec['member'].rsplit('/',1)[0]!=panel.spec['member'].rsplit('/',1)[0]:raise ValueError('Raw acquisition belongs to another source plate directory')
        records=[]
        for row in panel.formulations:
            raw=[self.wells[w][-1]['fluorescence_au']for w in row['candidate_wells']]
            reported=[r['fluorescence_au']for r in row['readings']if r['quality']=='reported']
            valid=[v for v in raw if v is not None]
            if Counter(reported)-Counter(valid):raise ValueError('Processed endpoint not present in original fifth raw readout')
            if row['mapping_status']=='source_column_mapping'and raw!=reported:raise ValueError('Unambiguous endpoint differs from its original well readout')
            records.append(dict(source_csv_line=row['source_csv_line'],candidate_wells=row['candidate_wells'],
                endpoint_mapping=row['mapping_status'],raw_final_readings=raw,reported_endpoint_readings=reported,
                source_rejections=len(row['readings'])-len(reported)))
        return dict(raw_acquisition_sha256=self.sha256,endpoint_source_sha256=panel.raw_sha256,
            source_plate_id=panel.spec['source_plate'],groups=records,
            scope='Original fifth optical readout binds endpoint values; rejected-row slot ambiguity is preserved. No independent lysate batches or new experiment inferred.')


class RecordedReaderSequence:
    def __init__(self,panel,acquisition):
        self.panel=panel;self.acquisition=acquisition;self.endpoint_lineage=acquisition.bind_endpoint(panel)
        self.jobs={};self.scan=0

    def acquire(self,sample_id,job_id):
        if not isinstance(sample_id,str)or not sample_id or not isinstance(job_id,str)or not job_id:raise ValueError('Explicit sample and reader-job identities required')
        if job_id in self.jobs:
            if self.jobs[job_id]['sample_id']!=sample_id:raise ValueError('Reader job belongs to another sample')
            return deepcopy(self.jobs[job_id])
        if self.scan==5:raise ValueError('Finite source acquisition sequence exhausted; a new reader job is not a new experiment')
        self.scan+=1;groups=[];sha=self.acquisition.sha256
        for row in self.panel.formulations:
            groups.append(dict(formulation=row['id'],lysate=self.panel.lysate,composition=deepcopy(row['composition']),
                source_role=row['role'],source_endpoint_mapping=row['mapping_status'],
                observations=[dict(deepcopy(self.acquisition.wells[w][self.scan-1]),well=w,reaction_id=sha+':'+w)for w in row['candidate_wells']]))
        data=dict(schema_version='recorded-plate-acquisition-1',sample_id=sample_id,job_id=job_id,provenance='recorded_data',
            readout_id=sha+':scan:'+str(self.scan),scan_index=self.scan,raw_acquisition_sha256=sha,
            source_plate_id=self.panel.spec['source_plate'],source_panel_id=self.panel.spec['panel'],
            endpoint_source_sha256=self.panel.raw_sha256,groups=groups,
            source_member=self.acquisition.spec['member'],source_revision='52816965250802a9243183ee391da7c09f08f069',
            new_preparations_generated=0,independent_lysate_batches=None,
            limitation='Raw ordered source optical reread. Same wells across scans are the same reactions; no inferred wall-clock interval or kinetics. Raw values are not automatically source-accepted processed endpoints.')
        self.jobs[job_id]=data;return deepcopy(data)

    def result(self,sample_id,job_id):
        return self.acquire(sample_id,job_id)


def independent_units(acquisitions):
    """Count released source identities; do not promote technical reads to reactions."""
    recipes={};seen={};readouts=set();sources=set();jobs=set()
    for acquisition in acquisitions:
        sha=acquisition['raw_acquisition_sha256'];scan=acquisition['scan_index']
        if (acquisition.get('schema_version')!='recorded-plate-acquisition-1'or acquisition.get('provenance')!='recorded_data'
                or not re.fullmatch(r'[0-9a-f]{64}',sha)or type(scan)is not int or not 1<=scan<=5
                or acquisition['readout_id']!=sha+':scan:'+str(scan)or acquisition['new_preparations_generated']!=0
                or acquisition['independent_lysate_batches']is not None):raise ValueError('Original recorded acquisition ancestry required')
        sources.add(sha);readouts.add(acquisition['readout_id']);jobs.add((acquisition['sample_id'],acquisition['job_id']))
        for group in acquisition['groups']:
            key=(group['lysate'],composition_key(group['composition']));entry=recipes.setdefault(key,dict(reactions=set(),technical=set(),sources=set()))
            for observation in group['observations']:
                well=observation['well'];reaction=sha+':'+well
                if not re.fullmatch(r'[A-P](?:[1-9]|1[0-9]|2[0-4])',well)or observation['reaction_id']!=reaction:raise ValueError('Reaction identity must bind original acquisition and well')
                identity=(sha,scan,well);reading=(observation['fluorescence_au'],observation['quality'])
                value,quality=reading
                if (quality=='raw_reported'and(type(value)not in(int,float)or not math.isfinite(value)or value<0)
                        or quality=='instrument_unusable'and value is not None or quality not in ('raw_reported','instrument_unusable')):
                    raise ValueError('Raw readout quality and finite value disagree')
                if identity in seen and seen[identity]!=(key,reading):raise ValueError('Conflicting released observations for one source well/readout')
                seen[identity]=(key,reading);entry['reactions'].add(reaction);entry['technical'].add(identity);entry['sources'].add(sha)
    return dict(source_acquisition_records=len(sources),ordered_source_readouts=len(readouts),reader_job_handles=len(jobs),
        distinct_reaction_wells=len({r for entry in recipes.values()for r in entry['reactions']}),
        technical_observations=len(seen),new_preparations_generated=0,independent_lysate_batches=None,
        usable_technical_observations=sum(reading[1][1]=='raw_reported'for reading in seen.values()),
        by_recipe=[dict(lysate=key[0],composition=list(key[1]),distinct_reaction_wells=len(entry['reactions']),
            technical_observations=len(entry['technical']),source_acquisition_records=len(entry['sources']))for key,entry in sorted(recipes.items())],
        scope='Descriptive source identities, not statistical independence or new biological experiments. Replayed job aliases and optical rereads do not generate preparations.')
