"""Typed, retained ingestion prerequisite for the unchanged offline XRD view."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from labenv.diffraction_evidence_import_v1 import CAPABILITIES, DEFAULT_SOURCE, INPUT_PINS, canonical_sha256
from scripts.export_diffraction_review_v1 import digest, export_review
from scripts.qualify_diffraction_evidence_import_v1 import SOURCE_FILES as INGESTION_SOURCES

SOURCES=("scripts/export_diffraction_review_v2.py", "tests/test_diffraction_review_export_v2.py",
         "scripts/qualify_diffraction_evidence_import_v1.py")


def validate_ingestion(qualification: dict, evidence: dict, directory: Path) -> dict:
    """Require the versioned import contract and reopen all retained bindings."""
    if (qualification.get("schema_version") != "diffraction-evidence-ingestion-qualification-v1"
            or qualification.get("status") != "passed"
            or qualification.get("ingestion_qualification_passed") is not True
            or qualification.get("capabilities") != CAPABILITIES
            or qualification.get("projection_sha256") != canonical_sha256(evidence)
            or qualification.get("input_path_base") != "this report directory"
            or not qualification.get("checks")
            or any(c.get("passed") is not True for c in qualification["checks"])):
        raise ValueError("Completed versioned ingestion qualification is required")
    for flag in ("phase_inference_qualified", "scientific_conclusion_qualified", "actual_agent_run", "executable_phase_benchmark"):
        if qualification.get(flag) is not False:
            raise ValueError("Ingestion cannot qualify phase truth, a model or a workflow")
    if qualification.get("new_measurements") != 0 or qualification.get("new_preparations") != 0:
        raise ValueError("Historical source read cannot claim fresh measurements")
    expected={"sources/"+name for name in INGESTION_SOURCES}|{"historical-sources/"+name for name in INPUT_PINS}
    bindings=qualification.get("bindings",[])
    if len(bindings)!=len(expected) or {b.get("copied_path") for b in bindings}!=expected:
        raise ValueError("Exact ingestion source/input closure is required")
    directory=directory.resolve()
    for binding in bindings:
        path=(directory/binding["copied_path"]).resolve()
        if not path.is_relative_to(directory) or digest(path)!=binding["sha256"]:
            raise ValueError("Retained ingestion source/input changed or escaped")
    return {"schema_version":qualification["schema_version"],"retained_bindings_reopened":len(bindings),
            "original_report_directory":str(directory),"original_input_path_base":qualification["input_path_base"]}


def export_typed_review(source: Path, output: Path, ingestion: Path) -> dict:
    q=json.loads((ingestion/"qualification.json").read_text())
    e=json.loads((ingestion/"evidence.json").read_text())
    admission=validate_ingestion(q,e,ingestion)
    source_hashes={name:digest(ROOT/name) for name in SOURCES}
    result=export_review(source,output,ingestion)
    shutil.copyfile(output/"qualification.json",output/"base-export-qualification.json")
    for name in SOURCES:
        target=output/"sources"/name;target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ROOT/name,target)
    for name in ("qualification.json","evidence.json"):
        target=output/"ingestion"/name;target.parent.mkdir(exist_ok=True)
        shutil.copyfile(ingestion/name,target)
    result["schema_version"]="diffraction-review-export-2"
    result["typed_ingestion_prerequisite"]=admission
    result["source_sha256"].update(source_hashes)
    result["checks"].append({"name":"exact typed ingestion flags and all23 retained bindings reopened", "passed":True})
    result["checks"].append({"name":"retained prerequisite receipts byte-identical", "passed":all(digest(output/"ingestion"/name)==digest(ingestion/name) for name in ("qualification.json","evidence.json"))})
    result["checks"].append({"name":"v2 source bytes stable", "passed":all(digest(ROOT/name)==digest(output/"sources"/name)==sha for name,sha in source_hashes.items())})
    result["output_sha256"].update({name:digest(output/name) for name in ("base-export-qualification.json","ingestion/qualification.json","ingestion/evidence.json")})
    result["status"]="passed" if all(c["passed"] for c in result["checks"]) else "failed"
    (output/"qualification.json").write_text(json.dumps(result,indent=2)+"\n")
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source",type=Path,default=DEFAULT_SOURCE)
    parser.add_argument("--ingestion",type=Path,default=Path("reports/diffraction-evidence-ingestion-001"))
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args();result=export_typed_review(args.source.resolve(),args.output.resolve(),args.ingestion.resolve())
    print(json.dumps({"status":result["status"],"checks":len(result["checks"]),"output":str(args.output)}))
    raise SystemExit(0 if result["status"]=="passed" else 1)
