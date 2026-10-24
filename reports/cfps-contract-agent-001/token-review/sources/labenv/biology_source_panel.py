"""Pinned control-bearing recipe panels with explicit source/well identity.

Controls are matched by all 16 recipe fields, not reused well letters across
different source plates. Selecting a panel does not create a new preparation.
Processed outlier/well ambiguity remains intact; no kinetics are inferred.
"""
from copy import deepcopy
import csv
import hashlib
import io
import math
import re

from .biology_repeat_validation import FEATURES,composition_key,read_panel

REVISION='52816965250802a9243183ee391da7c09f08f069'


def role_recipes(raw,spec):
    rows=read_panel(raw,spec['sha256']);roles={}
    for role in ('background','reference'):
        wells=spec[role+'_wells']
        if len(wells)!=3 or len(set(wells))!=3:raise ValueError('Explicit distinct source control wells required')
        matches=[r for r in rows if set(r.get('candidate_wells',[]))==set(wells)]
        if len(matches)!=1 or matches[0].get('exclusion'):raise ValueError('Unique source control recipe required')
        roles[role]=tuple(matches[0]['composition'])
    if roles['background']==roles['reference']:raise ValueError('Background and reference must be distinct recipes')
    return roles


class SourcePanel:
    def __init__(self,raw,spec,*,lysate,roles):
        if not re.fullmatch(r'[A-Z][A-Z0-9_]{0,15}',lysate):raise ValueError('Explicit lysate identity required')
        if not isinstance(spec.get('panel'),str)or not spec['panel']or not isinstance(spec.get('source_plate'),str)or not spec['source_plate']:raise ValueError('Panel and physical source plate identities required')
        if any(not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}',spec[name])for name in ('panel','source_plate')):raise ValueError('Safe source panel identifiers required')
        member=spec['member']
        if not member.startswith('controls_analysis_plates/')or '..'in member.split('/')or not member.endswith('.csv'):raise ValueError('Pinned source member required')
        if member.split('/')[-1]!=lysate+'_everything.csv':raise ValueError('Lysate identity differs from the pinned source member')
        allowed=spec['well_rows']
        if not isinstance(allowed,str)or not allowed or len(set(allowed))!=len(allowed)or any(c not in 'ABCDEFGHIJKLMNOP'for c in allowed):raise ValueError('Explicit selected source well rows required')
        if type(spec['expected_groups'])is not int or spec['expected_groups']<3:raise ValueError('Declared control-panel size required')
        if set(roles)!={'background','reference'}or any(len(key)!=len(FEATURES)for key in roles.values()):raise ValueError('Complete control recipe signatures required')
        self.spec=deepcopy(spec);self.lysate=lysate;self.raw_sha256=hashlib.sha256(raw).hexdigest()
        rows=read_panel(raw,spec['sha256']);csv_rows=list(csv.DictReader(io.StringIO(raw.decode())))
        self.rows=[];self.formulations=[];seen_wells=set();seen_recipes=set()
        for row in rows:
            wells=row.get('candidate_wells')
            if row.get('exclusion'):
                self.rows.append(deepcopy(row));continue
            if any(not re.fullmatch(r'[A-P](?:[1-9]|1[0-9]|2[0-4])',w)for w in wells)or len(set(wells))!=3:raise ValueError('Distinct valid source wells required')
            if any(w in seen_wells for w in wells):raise ValueError('Source well cannot belong to more than one reaction group')
            seen_wells.update(wells)
            if not all(w[0]in allowed for w in wells):
                self.rows.append(dict(deepcopy(row),exclusion='outside_predeclared_control_well_rows'));continue
            key=tuple(row['composition'])
            if key in seen_recipes:raise ValueError('Selected panel has ambiguous duplicate recipes')
            seen_recipes.add(key);source=csv_rows[row['line']-2]
            if composition_key(source)!=key:raise ValueError('CSV source line differs from selected recipe')
            role=next((name for name,value in roles.items()if key==tuple(value)),'formulation')
            readings=[]
            for i,(well,value)in enumerate(zip(wells,row['raw_readings'])):
                if not math.isfinite(value)or value<0 and value!=-1:raise ValueError('Finite source readings or exact rejected sentinel required')
                readings.append(dict(well=None if row['ambiguous_well_mapping']else well,replicate_id=None if row['ambiguous_well_mapping']else i+1,
                    fluorescence_au=None if value==-1 else value,quality='source_rejected'if value==-1 else'reported'))
            self.formulations.append(dict(id=f'{spec["panel"]}-row-{row["line"]}',role=role,source_csv_line=row['line'],candidate_wells=wells,
                mapping_status='ambiguous_after_source_outlier_reordering'if row['ambiguous_well_mapping']else'source_column_mapping',
                composition={k:source[k]for k in FEATURES},readings=readings))
            self.rows.append(deepcopy(row))
        if len(self.formulations)!=spec['expected_groups']or any(sum(r['role']==role for r in self.formulations)!=1 for role in ('background','reference')):
            raise ValueError('Expected selected groups and exactly one of each control required')

    def result(self,sample_id,job_id):
        return dict(sample_id=sample_id,job_id=job_id,provenance='recorded_data',lysate=self.lysate,
            doi='10.1038/s41467-020-15798-5',revision=REVISION,source=f'https://github.com/brsynth/active_learning_cell_free/blob/{REVISION}/{self.spec["member"]}',
            sha256=self.raw_sha256,source_plate_id=self.spec['source_plate'],source_panel_id=self.spec['panel'],
            source_selection=dict(well_rows=self.spec['well_rows'],expected_groups=self.spec['expected_groups']),
            formulations=deepcopy(self.formulations),units='instrument arbitrary fluorescence units',
            timing='Published endpoint panel; no inferred clock, kinetics or new reaction.',
            limitation='Selected source control panel. Source plate identity is not independent lysate-batch identity; aliases and rereads are not new preparations. No empirical surrogate validation is inferred.')
