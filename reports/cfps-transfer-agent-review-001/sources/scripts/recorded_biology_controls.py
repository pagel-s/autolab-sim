"""Pinned control-bearing source tables; retain source outlier ambiguity.

Local yield uses the same lysate's reference. Global yield uses the ORI
reference-minus-background denominator (Supplementary Figure 4b).
These are processed endpoint observations, not kinetic predictions.
"""
import csv
import hashlib
import io
import math
from statistics import mean, stdev
from recorded_biology import ROOT, REVISION

SOURCES = {
    'ORI': ('data_plate_ORI', '14101be9c399c01bdc6f8f8698ace2cd72cf7750a3ccfe1d7064e220e37d8216'),
    'AB': ('data_AB', '9f3044d7dd49f1be9d8e7e261dbe2b8a411c79fbcbc69ecd5af9684df1ddfa8f'),
    'PS': ('data_PS', 'b9dc38dc37f042bdb94349b2a5e45dbf65610e1b72e5c0423b57dca1539d8218'),
    'DH5': ('data_DH5_alpha', 'd5674fbe1fa70f70383a7ef164f5a7d72668d427a411676b3d682f56812b760e'),
}


def normalize(formulation, background, reference, reference_background=None,*,shared_background=False):
    """Descriptive SD and delta-method SE with common-background covariance.

Distinct groups are treated as independent. This approximation with 2–3
replicates is not a validated coverage guarantee or biological batch model.
"""
    groups = [formulation, background, reference, background if reference_background is None else reference_background]
    if any(len(g) < 2 or any(type(x) not in (int,float) or not math.isfinite(x) or x < 0 for x in g) for g in groups):
        raise ValueError('at least two finite nonnegative replicates per group required')
    denominator = mean(reference)-mean(groups[3])
    if denominator <= 0:
        raise ValueError('reference must exceed its background')
    shared=reference_background is None or shared_background
    if shared and groups[1]!=groups[3]:raise ValueError('shared background must refer to the same readings')
    yields = [(x-mean(background))/denominator for x in formulation]
    va,vb,vc,vd=[stdev(g)**2/len(g) for g in groups]
    numerator=mean(formulation)-mean(background)
    variance=(va/denominator**2+(numerator-denominator)**2*vb/denominator**4+numerator**2*vc/denominator**4
              if shared else (va+vb)/denominator**2+numerator**2*(vc+vd)/denominator**4)
    return dict(mean=mean(yields),sample_sd=stdev(yields),n=len(yields),
                mean_standard_error=math.sqrt(variance),
                uncertainty_scope='delta-method mean uncertainty with control variance and shared-background covariance; independent experimental groups assumed, small-n coverage unvalidated')


class ControlledPlate:
    def __init__(self, lysate='AB'):
        folder, expected = SOURCES[lysate]
        self.member=f'controls_analysis_plates/{folder}/raw_data/{lysate}_everything.csv'
        raw=(ROOT/'.cache/active_learning_cell_free'/self.member).read_bytes()
        self.sha256=hashlib.sha256(raw).hexdigest()
        if self.sha256 != expected:raise ValueError('control table checksum mismatch')
        self.lysate=lysate;self.formulations=[]
        for line,row in enumerate(csv.DictReader(io.StringIO(raw.decode())),2):
            wells=[row[f'well_{i}'] for i in (1,2,3)]
            readings=[float(row[f'value_{i}']) for i in (1,2,3)]
            if any(not math.isfinite(v) or v < -1 for v in readings):raise ValueError('invalid source value')
            role='background' if set(wells)=={'A6','A12','A18'} else 'reference' if set(wells)=={'P3','P10','P17'} else 'formulation'
            ambiguous=-1 in readings
            self.formulations.append(dict(id=f'{lysate}-row-{line}',role=role,
                source_csv_line=line,candidate_wells=wells,
                mapping_status='ambiguous_after_source_outlier_reordering' if ambiguous else 'source_column_mapping',
                readings=[dict(well=None if ambiguous else w,fluorescence_au=None if v==-1 else v,
                    quality='source_rejected' if v==-1 else 'reported') for w,v in zip(wells,readings)],
                # Preserve composition strings; do not infer concentration units.
                composition={k:row[k] for k in list(row)[:16]}))
        if sum(r['role']=='background' for r in self.formulations)!=1 or sum(r['role']=='reference' for r in self.formulations)!=1:
            raise ValueError('expected one background and reference triplicate')

    def result(self,sample_id,job_id):
        return dict(sample_id=sample_id,job_id=job_id,provenance='recorded_data',
            doi='10.1038/s41467-020-15798-5',lysate=self.lysate,sha256=self.sha256,revision=REVISION,
            source=f'https://github.com/brsynth/active_learning_cell_free/blob/{REVISION}/{self.member}',
            formulations=self.formulations,units='instrument arbitrary fluorescence units',
            timing='Endpoint table; exact incubation duration not established for these records.',
            limitation='Processed source table, no kinetics. Rejected replicates are excluded; ambiguous well mappings remain unassigned. Re-reading replays the same experiment, not an independent replicate.')
