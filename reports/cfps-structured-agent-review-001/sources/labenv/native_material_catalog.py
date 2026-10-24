"""Finite published catalog with a strictly separate public acquisition view."""
import csv
import hashlib
import io
import random
import zipfile
from pathlib import Path
from .native_specimens import validate_specimens
from scripts.recorded_materials import PARAMETERS_SHA256

ROOT=Path(__file__).resolve().parents[1]


class NativeMaterialCatalog:
    def __init__(self,split='validation',seed=403,count=12):
        if split not in ('development','validation','test') or type(seed) is not int or type(count) is not int or not 1<=count<=64:raise ValueError('Bounded, explicit published catalog required')
        with zipfile.ZipFile(ROOT/'.cache/datasets/CrossedBarrel.zip') as archive:raw=archive.read('parameterspace.csv')
        if hashlib.sha256(raw).hexdigest()!=PARAMETERS_SHA256:raise ValueError('Published parameters changed')
        rows=[{k.strip():v for k,v in row.items()} for row in csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))]
        campaign={'development':1,'validation':2,'test':3}[split]
        rows=[r for r in rows if int(r['campaignid'])==campaign and .001<=float(r['mass'])/1000<=.05 and float(r['toughness'])>=0]
        rows.sort(key=lambda r:tuple(float(r[k]) for k in ('n','theta','r','t')));random.Random(seed).shuffle(rows)
        if len(rows)<count:raise ValueError('Insufficient eligible source specimens')
        self.rows={f'candidate-{i:02d}':r for i,r in enumerate(rows[:count])};self.split=split;self.seed=seed
    def public(self,consumed=()):
        return [dict(id=key,geometry={k:float(row[k]) for k in ('n','theta','r','t')},tested=key in consumed) for key,row in self.rows.items()]
    def specimens(self,ids):
        result=dict(schema_version='native-specimens-1',specimens=[dict(id=key,mass_kg=float(self.rows[key]['mass'])/1000,
            compression=dict(campaign=int(self.rows[key]['campaignid']),**{k:float(self.rows[key][k]) for k in ('n','theta','r','t')})) for key in ids])
        validate_specimens(result,len(ids));return result
    def truth_score(self,key):
        row=self.rows[key];return float(row['toughness'])/(float(row['mass'])/1000)
