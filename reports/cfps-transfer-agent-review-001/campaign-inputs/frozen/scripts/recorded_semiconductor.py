"""Exact discrete measured-position replay from the SDCNN authors' OSF file.

The release contains gains, not raw I/V curves. No interpolation, film-edge
geometry, pose-unit conversion, or dark/light decomposition is invented.
"""
import csv
import hashlib
import io
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SHA256='723a989e7134d3aa617bd4dc19adcccb7f68abcaf314fe3539f5acaf92cb1077'
SOURCE='https://osf.io/download/ab658/'
COLUMNS=['Composition','Index','Y Pose','X Pose','Z Pose','Theta Pose','Correction Factor','Photocurrent Gain']

class RecordedSemiconductor:
    def __init__(self,path=None):
        raw=Path(path or ROOT/'.cache/datasets/Photocurrent_gains_MAPbBrI.csv').read_bytes()
        if hashlib.sha256(raw).hexdigest()!=SHA256:raise ValueError('semiconductor source checksum mismatch')
        # OSF version 1 serializes record separators as literal backslash-r/n.
        text=raw.decode('utf-8-sig')
        if '\\r\\n' in text:text=text.replace('\\r\\n','\n')
        reader=csv.DictReader(io.StringIO(text))
        if reader.fieldnames!=COLUMNS:raise ValueError('unexpected source schema')
        self.records={}
        counts={}
        for row in reader:
            composition=row['Composition']
            ordinal=counts.get(composition,0);counts[composition]=ordinal+1
            # Source Index identifies the composition, not an individual probe.
            key=(composition,ordinal)
            if key in self.records:raise ValueError('duplicate measurement key')
            values={k:float(row[k]) for k in COLUMNS[2:]}
            if not all(map(math.isfinite,values.values())):raise ValueError('nonfinite source measurement')
            values['source_composition_index']=int(row['Index'])
            self.records[key]=values
        if len(self.records)!=3025:raise ValueError('incomplete pinned measurement release')

    def positions(self,composition):
        return [dict(index=i,source_pose={k:v for k,v in r.items() if k.endswith('Pose')})
                for (c,i),r in self.records.items() if c==composition]

    def result(self,composition,index):
        row=self.records[(composition,index)]
        return dict(provenance='recorded_data',source=SOURCE,sha256=SHA256,
            paper='https://arxiv.org/abs/2411.09892',composition=composition,index=index,
            index_definition='zero-based row ordinal within composition',source_composition_index=row['source_composition_index'],
            photocurrent_gain=row['Photocurrent Gain'],correction_factor=row['Correction Factor'],
            source_pose={k:v for k,v in row.items() if k.endswith('Pose')},
            limitation='Exact recorded position only; source pose units/calibration require verification before physical use. Raw I/V curves and true film boundaries are not present in this release.')
