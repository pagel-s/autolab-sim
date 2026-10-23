"""Offline human review of source-bound XRD disagreements, never phase inference."""
from __future__ import annotations

import base64
import hashlib
import json
import math
from pathlib import Path

from labenv.diffraction_evidence_import_v1 import (
    DECODER, DiffractionEvidenceLibrary, EvidenceAdmissionError, canonical_sha256,
    parse_fit_html, verified_input,
)

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ("viewer/diffraction-review-v1.html", "viewer/diffraction-review-v1.css",
          "viewer/diffraction-review-v1.js")


def source_plot_vectors(data: bytes, stem: str) -> dict:
    """Decode only finite JSON literals; do not execute the original HTML/scripts."""
    meta = parse_fit_html(data, stem)
    text = data.decode("utf-8")
    tail = text[text.rfind("Plotly.newPlot(")+len("Plotly.newPlot("):].lstrip()
    _, end = DECODER.raw_decode(tail)
    traces, _ = DECODER.raw_decode(tail[end:].lstrip()[1:].lstrip())
    vectors = {}
    for name in ("Observed", "Calculated"):
        candidates = [trace for trace in traces if trace.get("name") == name]
        if len(candidates) != 1:
            raise EvidenceAdmissionError("Ambiguous or absent source plot vector")
        trace = candidates[0]
        x, y = trace.get("x"), trace.get("y")
        if (not isinstance(x, list) or not isinstance(y, list)
                or len(x) != len(y) or len(x) != len(meta["observed_plot_x"])
                or any(isinstance(v, bool) or not isinstance(v, (int, float))
                       or not math.isfinite(v) for v in x+y)
                or any(b <= a for a, b in zip(x, x[1:]))):
            raise EvidenceAdmissionError("Invalid full-resolution source plot vector")
        if x != meta["observed_plot_x"]:
            raise EvidenceAdmissionError("Source calculated/observed axes differ")
        vectors[name] = {"x": x, "y": y}
    return vectors


def build_review(directory: Path) -> dict:
    library = DiffractionEvidenceLibrary(directory)
    projection = library.project()
    curves = {}
    for sample_id, bundle in projection["specimens"].items():
        curves[sample_id] = []
        for fit in bundle["reported_AIF_and_minimum_Rwp_fits"]:
            data = verified_input(directory, fit["artifact_name"])
            curves[sample_id].append({
                "artifact_name": fit["artifact_name"],
                "source_sha256": hashlib.sha256(data).hexdigest(),
                "reported_role": fit["reported_role"],
                "vectors": source_plot_vectors(data, bundle["exact_source_stem"]),
                "units_independently_validated": False,
                "new_fit_performed": False,
            })
    return {
        "schema_version": "diffraction-review-view-1",
        "audience": "human evidence review; not actor observation or independent phase truth",
        "evidence": projection,
        "evidence_sha256": canonical_sha256(projection),
        "source_plot_curves": curves,
        "phase_conclusion": None,
        "actual_model_decisions": [],
        "new_measurements": 0,
        "phase_benchmark_implemented": False,
        "scope": "Historical raw patterns, source-calculated curves and reported assessments. No downloaded code executes; no phase winner or fresh fit is assigned.",
    }


def _csp_hash(text: str) -> str:
    return base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")


def render_review(review: dict) -> str:
    template, css, js = [(ROOT/path).read_text() for path in ASSETS]
    encoded = json.dumps(review, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    # Even an adversarial source label cannot close the non-executable JSON tag.
    encoded = encoded.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    encoded = encoded.replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    return (template.replace("@@CSS_HASH@@", _csp_hash(css))
            .replace("@@JS_HASH@@", _csp_hash(js))
            .replace("@@CSS@@", css).replace("@@JS@@", js).replace("@@DATA@@", encoded))
