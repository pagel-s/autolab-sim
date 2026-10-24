"""Export a self-contained historical evidence review, never execute source HTML."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.diffraction_evidence_import_v1 import DEFAULT_SOURCE, canonical_sha256
from labenv.diffraction_review_view_v1 import ASSETS, build_review, render_review

SOURCES = (*ASSETS, "labenv/__init__.py", "labenv/diffraction_evidence_import_v1.py",
           "labenv/diffraction_review_view_v1.py", "scripts/export_diffraction_review_v1.py",
           "tests/test_diffraction_review_view_v1.py", "docs/diffraction-review-view-v1.md")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def export_review(source: Path, output: Path, ingestion: Path) -> dict:
    if output.exists():
        raise FileExistsError("Use a fresh output directory; earlier exports are immutable")
    source_hashes = {name: digest(ROOT/name) for name in SOURCES}
    # The completed ingestion is an explicit prerequisite, not a generic green label.
    qualification = json.loads((ingestion/"qualification.json").read_text())
    original = json.loads((ingestion/"evidence.json").read_text())
    review = build_review(source)
    if qualification.get("status") != "passed" or original != review["evidence"]:
        raise ValueError("Exact qualified historical evidence prerequisite differs")
    checks = [{"name": "exact completed ingestion projection", "passed": True}]
    for sample_id, b in original["specimens"].items():
        for fit, curves in zip(b["reported_AIF_and_minimum_Rwp_fits"], review["source_plot_curves"][sample_id], strict=True):
            checks.append({"name": sample_id+":"+fit["reported_role"]+": exact admitted observed vectors",
                           "passed": curves["vectors"]["Observed"] == {"x": fit["observed_plot_x"], "y": fit["observed_plot_y"]}})
    output.mkdir(parents=True)
    for name in SOURCES:
        target = output/"sources"/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/name, target)
    html = render_review(review)
    (output/"index.html").write_text(html)
    (output/"review.json").write_text(json.dumps(review, ensure_ascii=False, allow_nan=False, separators=(",", ":"))+"\n")
    checks.append({"name": "exported source membership and bytes stable",
                   "passed": all(digest(ROOT/name) == digest(output/"sources"/name) == sha for name, sha in source_hashes.items())})
    checks.append({"name": "no phase winner or actual agent decision invented",
                   "passed": review["phase_conclusion"] is None and review["actual_model_decisions"] == [] and not review["phase_benchmark_implemented"]})
    result = {"schema_version": "diffraction-review-export-1", "status": "passed" if all(c["passed"] for c in checks) else "failed",
              "scope": "Static export integrity only; browser rendering is a separate check. Source assessments are not phase truth.",
              "phase_benchmark_qualified": False, "scientific_conclusion_qualified": False,
              "new_measurements": 0, "checks": checks,
              "source_sha256": source_hashes,
              "ingestion_evidence_sha256": digest(ingestion/"evidence.json"),
              "ingestion_qualification_sha256": digest(ingestion/"qualification.json"),
              "historical_input_manifest": review["evidence"]["source_manifest"],
              "evidence_canonical_sha256": canonical_sha256(original),
              "output_sha256": {name: digest(output/name) for name in ("index.html", "review.json")}}
    (output/"qualification.json").write_text(json.dumps(result, indent=2)+"\n")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--ingestion", type=Path, default=Path("reports/diffraction-evidence-ingestion-001"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = export_review(args.source.resolve(), args.output.resolve(), args.ingestion.resolve())
    print(json.dumps({"status": result["status"], "checks": len(result["checks"]), "output": str(args.output)}))
    raise SystemExit(0 if result["status"] == "passed" else 1)
