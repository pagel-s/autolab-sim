"""Author-data replay, explicitly not a simulated constitutive material model.

Reads exact members from the authors' Crossed Barrel archive without extracting it.
Raw displacement is a machine coordinate, not interpreted as specimen strain.
"""
import csv
import hashlib
import io
import math
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'https://www.kablab.org/data'
DOI = '10.1126/sciadv.aaz1708'


class RecordedCompression:
    def __init__(self, archive=None, *, campaign=1, n=8, theta=75, r=2, t=0.7):
        archive = Path(archive or ROOT / '.cache/datasets/CrossedBarrel.zip')
        if campaign not in (1, 2, 3):
            raise ValueError('campaign must be 1, 2, or 3')
        self.member = f'RawData_{campaign}/n{n}_theta{theta}_r{r}_t{t}.csv'
        with zipfile.ZipFile(archive) as z:
            parameter_bytes = z.read('parameterspace.csv')
            rows = [{k.strip(): v for k, v in row.items()} for row in
                    csv.DictReader(io.StringIO(parameter_bytes.decode('utf-8-sig')))]
            matches = [row for row in rows if all(float(row[k]) == value for k, value in
                       dict(n=n, theta=theta, r=r, t=t, campaignid=campaign).items())]
            if len(matches) != 1:
                raise ValueError('record must identify exactly one experimental specimen')
            raw = z.read(self.member)
        self.parameters = matches[0]
        self.hashes = {'parameters_sha256': hashlib.sha256(parameter_bytes).hexdigest(),
                       'curve_sha256': hashlib.sha256(raw).hexdigest()}
        lines = raw.decode('utf-8-sig').splitlines()
        if lines[:3] != ['Raw Data', 'Time,Displacement,Force', '(s),(mm),(kN)']:
            raise ValueError('unexpected source units or curve format')
        raw_rows = [row for row in csv.reader(lines[3:]) if row]
        if any(len(row) != 3 for row in raw_rows):
            raise ValueError('expected exactly three curve columns')
        self.curve = [tuple(float(v) * scale for v, scale in zip(row, (1., .001, 1000.)))
                      for row in raw_rows]
        if not self.curve or any(len(row) != 3 or not all(map(math.isfinite, row)) for row in self.curve):
            raise ValueError('invalid curve')
        if any(b[0] < a[0] for a, b in zip(self.curve, self.curve[1:])):
            raise ValueError('non-monotonic acquisition time')

    @property
    def mass_kg(self):
        return float(self.parameters['mass']) / 1000.

    def result(self, sample_id, job_id):
        return dict(sample_id=sample_id, job_id=job_id, provenance='recorded_data',
                    provider='BEAR Crossed Barrel', source=SOURCE, doi=DOI,
                    record=self.member, **self.hashes,
                    source_parameters=self.parameters.copy(),
                    recorded_mass_kg=self.mass_kg,
                    author_reported_toughness_J=float(self.parameters['toughness']),
                    curve_columns=['time_s', 'machine_displacement_m', 'force_N'],
                    curve_rows=len(self.curve), geometry_role='handling_proxy',
                    limitation='Recorded measurement replay; no simulated buckling or fracture.')
