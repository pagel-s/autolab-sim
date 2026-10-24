"""Query the assessed material-prior boundary, retaining refusal/diagnostic evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.materials_prior_tool import AssessedMaterialPrior


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fit',type=Path,required=True);p.add_argument('--candidates',type=Path,required=True)
    p.add_argument('--mode',choices=('selection','diagnostic'),default='selection');p.add_argument('--output',type=Path,required=True)
    p.add_argument('--measurement-kind',default='bear-recorded-specific-absorption');a=p.parse_args()
    output=a.output.resolve();output.mkdir(parents=True,exist_ok=False)
    raw=a.candidates.read_bytes();candidates=json.loads(raw);(output/'request.json').write_bytes(raw)
    source_sha={}
    for path in [Path(__file__),*(ROOT/'labenv'/name for name in ('materials_prior_tool.py','materials_transfer.py','materials_transfer_audit.py','materials_uncertainty.py'))]:
        name=str(path.relative_to(ROOT));dest=output/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);data=path.read_bytes();dest.write_bytes(data);source_sha[name]=hashlib.sha256(data).hexdigest()
    tool=AssessedMaterialPrior(a.fit);result=tool.query(candidates,mode=a.mode,measurement_kind=a.measurement_kind)
    result.update(request_sha256=hashlib.sha256(raw).hexdigest(),source_sha256=source_sha,
        actual_predictor_inference=result['outcome']=='diagnostic_only',actual_llm_inference=False,physical_execution=False)
    (output/'response.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items()if k not in ('source_sha256','predictions')},indent=2))


if __name__=='__main__':main()
