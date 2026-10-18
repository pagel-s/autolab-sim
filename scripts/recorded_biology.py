"""Exact well/replicate replay from Borkowski et al.; no reaction simulation."""
import csv
import hashlib
import io
import math
from pathlib import Path
import re
ROOT = Path(__file__).resolve().parents[1]
REVISION = '52816965250802a9243183ee391da7c09f08f069'
MEMBER = 'whole_lysate_most_informative_points/data/plate_AL_1_raw_everything.csv'
SHA256 = '7d1ab2da721dfc4b79107d1ded62ddce3ad56fc6e3d88dbecae5b640c128e151'
SOURCE = f'https://raw.githubusercontent.com/brsynth/active_learning_cell_free/{REVISION}/{MEMBER}'

class RecordedPlate:
    def __init__(self, path=None):
        path = Path(path or ROOT/'.cache/active_learning_cell_free'/MEMBER)
        raw = path.read_bytes()
        self.sha256 = hashlib.sha256(raw).hexdigest()
        if self.sha256 != SHA256: raise ValueError('source checksum mismatch')
        self.wells = []
        seen = set()
        for row_id, row in enumerate(csv.DictReader(io.StringIO(raw.decode())), 2):
            ambiguous = any(float(row[f'value_{i}']) == -1 for i in range(1,4))
            candidates = [row[f'well_{i}'] for i in range(1,4)]
            for replicate in range(1, 4):
                well = row[f'well_{replicate}']
                value = float(row[f'value_{replicate}'])
                if not re.fullmatch(r'[A-P](?:[1-9]|1[0-9]|2[0-4])', well) or well in seen:
                    raise ValueError('invalid or duplicate source well')
                if not math.isfinite(value) or value < -1:
                    raise ValueError('invalid fluorescence')
                seen.add(well)
                self.wells.append(dict(well_id=None if ambiguous else well,
                    source_well_column=well, candidate_wells=candidates if ambiguous else [well],
                    mapping_status='ambiguous_after_source_outlier_reordering' if ambiguous else 'source_column_mapping', formulation_id=f'AL1-row-{row_id}',
                    replicate_id=None if ambiguous else replicate, source_replicate_slot=replicate, fluorescence_au=None if value == -1 else value,
                    quality='source_rejected' if value == -1 else 'reported', source_csv_line=row_id))
        if not self.wells: raise ValueError('empty plate')

    def result(self, sample_id, job_id):
        return dict(sample_id=sample_id, job_id=job_id, provenance='recorded_data',
            doi='10.1038/s41467-020-15798-5', source=SOURCE, revision=REVISION,
            sha256=self.sha256, provider_version='2-outlier-mapping-aware', source_plate='plate_AL_1', wells=self.wells,
            units='instrument arbitrary fluorescence units',
            limitation='Replay of authors processed replicate table; -1 is excluded, not negative fluorescence. Source preprocessing reorders readings in outlier rows without reordering well labels; those readings have no asserted well or replicate identity. Unlisted wells and control measurements are unavailable in this file. No simulated biochemical response.')
