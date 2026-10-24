"""Pinned historical diffraction evidence; no phase inference or measurement simulator.

The only admitted specimens are exact UUID joins across two public releases.
Source fit labels and expert assessments are evidence, never phase truth.
Downloaded Python, pickle objects and HTML scripts are never executed.
"""
from __future__ import annotations

import copy
import hashlib
import io
import json
import math
from pathlib import Path, PurePosixPath
import re
import xml.etree.ElementTree as ET
import zipfile


SCHEMA_VERSION = "diffraction-evidence-import-v1"
DEFAULT_SOURCE = Path("reports/alab-xrd-source-research-001")
PG_REVISION = "78cb026aa6c9b53aa0ec26ea5611d523bc3c320a"
PG_RAW_URL = "https://zenodo.org/api/records/21285546/files/raw_scans.zip/content"
AIF_URL = "https://zenodo.org/api/records/21141588/files/AIF_data.zip/content"

# The HTML members are individual CRC-verified range extractions, not an assertion
# that the entire AIF archive was downloaded and SHA-verified.
INPUT_PINS = {
    "pg-raw-scans.zip": (23008523, "313fb8cd103712c922e4019539278d98113727e1a323bac01cd0c6f60618aebd", PG_RAW_URL),
    "pg-ledger.json": (31165664, "f8b8aabb5b8718ad912075b9aa10373a5e81659b496348f14c926e432eb42dac", f"https://raw.githubusercontent.com/lauren-walters/precursor-genome/{PG_REVISION}/ledger_precursor_genome.json"),
    "pg-license.txt": (1377, "1527c4c1188724d86b8f2d1f2382ce697850997f73f0d77d678a68f211ed075c", f"https://raw.githubusercontent.com/lauren-walters/precursor-genome/{PG_REVISION}/LICENSE"),
    "pg-schema.py.txt": (13759, "1768683de22145769eeb5a1f43a5af68913a32e4a47815404a4ed9e3a24c9c8b", f"https://raw.githubusercontent.com/lauren-walters/precursor-genome/{PG_REVISION}/schemas_precursor_genome.py"),
    "precursor-genome-record.json": (6539, "80aa937f9a3f2dabfd11f0448847841d274ddd307b9010535a7fe31f586af97a", "https://zenodo.org/api/records/21285546"),
    "aif-record.json": (6812, "f25dbfd762b82cac92ddc1dd29f8512948214d4eac27eafca44bb13729f1ada2", "https://zenodo.org/api/records/21141588"),
    "aif-selected-html-members.json": (1656, "4fc177b189bc700d391021a24af56162afbb7b692c6854954033829a0d8376f1", AIF_URL),
    "PG_53_aif_I_2.html": (4806962, "fbca900932011025cc2fe58ecc807587f118af0ea6fdaa8c0ca98bed9258e271", AIF_URL),
    "PG_53_rwp_I_1.html": (4786690, "397b2a50939e0983af3b442e68604772fb719ed6d9b7047af65b440859e28f49", AIF_URL),
    "PG_65_aif_I_3.html": (4531931, "46ebd13d80cf8e1ae05bfba3db9707458d89364381b635a1b907706ae547ed63", AIF_URL),
    "PG_65_rwp_I_1.html": (4532816, "e2e9560ae92133fd18954210526b8c0ba8a0965017a3286f13b70be4b9a815e7", AIF_URL),
}

SPECIMENS = {
    "PG_0734": {
        "aif_alias": "PG_53",
        "stem": "PG_0734_1_CaCO3-PH6NO4_CaPH6CNO7_200C_60min_f55b3f9f-1ab6-4aab-8bf6-52d1be6b72ec",
        "raw_sha256": "207e0ecda1c3b2277ebaa3c28faf220638f3591f64121259340738cf2147cf31",
        "html": ("PG_53_aif_I_2.html", "PG_53_rwp_I_1.html"),
    },
    "PG_1444": {
        "aif_alias": "PG_65",
        "stem": "PG_1444_1_FeH4(CO3)2-SnO2_FeSnH4(CO4)2_200C_60min_e370d7a3-3314-4590-9b20-b7ff99e06155",
        "raw_sha256": "375d3c4ac637b770bc60a14c37269637baca14e1b085f688c605d52065ffac27",
        "html": ("PG_65_aif_I_3.html", "PG_65_rwp_I_1.html"),
    },
}

CAPABILITIES = {
    "historical_evidence_ingestion": True,
    "raw_pattern_available": True,
    "candidate_atomic_structures_available": False,
    "candidate_phases_are_verified": False,
    "assessment_is_independent_truth": False,
    "phase_refinement_enabled": False,
    "new_measurement_provider_available": False,
    "synthesis_physics_provider_available": False,
    "executable_phase_benchmark": False,
    "actual_agent_run": False,
}


class EvidenceAdmissionError(ValueError):
    """A source cannot substantiate the requested evidence representation."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_sha256(value) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                             allow_nan=False).encode("utf-8"))


def _reject_constant(value):
    raise EvidenceAdmissionError(f"Nonfinite JSON constant {value}")


def _unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise EvidenceAdmissionError(f"Duplicate JSON key {key!r}")
        out[key] = value
    return out


DECODER = json.JSONDecoder(parse_constant=_reject_constant, object_pairs_hook=_unique_object)


def read_json(data: bytes):
    value = DECODER.decode(data.decode("utf-8"))
    # Also rejects exponent overflow, e.g. 1e999, which bypasses parse_constant.
    _finite_tree(value)
    return value


def _finite_tree(value):
    if isinstance(value, float) and not math.isfinite(value):
        raise EvidenceAdmissionError("Nonfinite number")
    if isinstance(value, dict):
        for child in value.values():
            _finite_tree(child)
    elif isinstance(value, list):
        for child in value:
            _finite_tree(child)


def verified_input(directory: Path, name: str) -> bytes:
    if name not in INPUT_PINS:
        raise EvidenceAdmissionError("Source is outside the versioned manifest")
    directory = Path(directory).resolve()
    path = (directory / name).resolve()
    if not path.is_relative_to(directory):
        raise EvidenceAdmissionError("Source path escapes its directory")
    size, digest, _ = INPUT_PINS[name]
    if path.stat().st_size != size:
        raise EvidenceAdmissionError(f"Source size changed: {name}")
    data = path.read_bytes()
    if len(data) != size or sha256(data) != digest:
        raise EvidenceAdmissionError(f"Source checksum changed: {name}")
    return data


def inspect_archive(data: bytes) -> tuple[zipfile.ZipFile, dict]:
    """No extraction, path traversal or ambiguous basename join is permitted."""
    if len(data) > 25_000_000:
        raise EvidenceAdmissionError("Raw archive exceeds the bounded input size")
    archive = zipfile.ZipFile(io.BytesIO(data))
    by_name = {}
    names = set()
    total = 0
    for entry in archive.infolist():
        path = PurePosixPath(entry.filename)
        if (entry.filename in names or path.is_absolute() or ".." in path.parts
                or "\\" in entry.filename or entry.flag_bits & 1):
            raise EvidenceAdmissionError("Duplicate, unsafe or encrypted ZIP member")
        names.add(entry.filename)
        if entry.is_dir():
            continue
        total += entry.file_size
        if total > 65_000_000 or entry.file_size > 1_000_000:
            raise EvidenceAdmissionError("Raw ZIP decompression bounds exceeded")
        if path.suffix != ".xrdml" or path.name in by_name:
            raise EvidenceAdmissionError("Unsupported or ambiguous raw member")
        by_name[path.name] = entry
    return archive, by_name


def _number(text, label):
    try:
        value = float(text)
    except (TypeError, ValueError) as exc:
        raise EvidenceAdmissionError(f"Invalid {label}") from exc
    if not math.isfinite(value):
        raise EvidenceAdmissionError(f"Nonfinite {label}")
    return value


def parse_xrdml(data: bytes, expected_stem: str) -> dict:
    """Parse source counts; reconstruct a separately labelled endpoint grid."""
    if len(data) > 1_000_000 or b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise EvidenceAdmissionError("Unsupported or oversized XML")
    root = ET.fromstring(data)
    namespace = root.tag.partition("}")[0].removeprefix("{")
    if namespace not in {"http://www.xrdml.com/XRDMeasurement/2.2",
                          "http://www.xrdml.com/XRDMeasurement/2.3"}:
        raise EvidenceAdmissionError("Unqualified XRDML namespace")
    local = lambda node: node.tag.rsplit("}", 1)[-1]
    nodes = lambda name: [node for node in root.iter() if local(node) == name]
    ids = nodes("id")
    if len(ids) != 1 or ids[0].text != expected_stem:
        raise EvidenceAdmissionError("Raw sample identity does not match exact specimen UUID")
    scans = nodes("scan")
    if len(scans) != 1 or scans[0].attrib.get("status") != "Completed":
        raise EvidenceAdmissionError("Exactly one completed source scan is required")
    values = nodes("counts") + nodes("intensities")
    if len(values) != 1 or values[0].attrib.get("unit") != "counts":
        raise EvidenceAdmissionError("Unsupported raw intensity unit or multiple arrays")
    counts = [_number(value, "raw count") for value in (values[0].text or "").split()]
    if not 2 <= len(counts) <= 100_000 or any(value < 0 for value in counts):
        raise EvidenceAdmissionError("Invalid raw count vector")
    positions = [node for node in nodes("positions") if node.attrib.get("axis") == "2Theta"]
    if len(positions) != 1 or positions[0].attrib.get("unit") != "deg":
        raise EvidenceAdmissionError("Unsupported or missing 2Theta axis unit")
    fields = {local(node): node.text for node in positions[0]}
    if set(fields) != {"startPosition", "endPosition"} or len(positions[0]) != 2:
        raise EvidenceAdmissionError("Only source endpoint axes are admitted by this version")
    start = _number(fields["startPosition"], "axis start")
    end = _number(fields["endPosition"], "axis end")
    if end <= start:
        raise EvidenceAdmissionError("Nonincreasing diffraction axis")
    axis = [start + i * (end-start)/(len(counts)-1) for i in range(len(counts))]
    wavelengths = []
    for parent in nodes("usedWavelength"):
        for node in parent:
            if local(node) in {"kAlpha1", "kAlpha2", "kBeta", "ratioKAlpha2KAlpha1"}:
                wavelengths.append({"source_field": local(node), "source_text": node.text,
                                    "value": _number(node.text, "wavelength metadata"),
                                    "unit": node.attrib.get("unit"),
                                    "parent_attributes": dict(parent.attrib)})
    counting = [{"source_text": node.text, "value": _number(node.text, "counting time"),
                 "unit": node.attrib.get("unit")} for node in nodes("commonCountingTime")]
    return {"source_sha256": sha256(data), "sample_id": ids[0].text, "namespace": namespace,
            "counts": counts, "count_unit": values[0].attrib["unit"],
            "source_count_element": local(values[0]),
            "axis": {"name": "2Theta", "unit": "deg", "source_start_text": fields["startPosition"],
                     "source_end_text": fields["endPosition"], "start": start, "end": end,
                     "points": len(counts), "derived_positions": axis,
                     "derived_positions_method": "linear interpolation of source-declared endpoints over count index; not an explicitly stored coordinate array"},
            "source_wavelength_metadata": wavelengths, "source_counting_time_metadata": counting,
            "source_scan_attributes": dict(scans[0].attrib),
            "start_time": [node.text for node in nodes("startTimeStamp")],
            "end_time": [node.text for node in nodes("endTimeStamp")],
            "raw_arrays_are_historical": True}


def parse_fit_html(data: bytes, expected_stem: str) -> dict:
    """Read only JSON literals in the final Plotly.newPlot call; execute no JS."""
    if len(data) > 6_000_000:
        raise EvidenceAdmissionError("HTML input exceeds bounded size")
    text = data.decode("utf-8")
    marker = "Plotly.newPlot("
    index = text.rfind(marker)
    if index < 0:
        raise EvidenceAdmissionError("No source Plotly data literal")
    tail = text[index+len(marker):].lstrip()
    identifier, end = DECODER.raw_decode(tail)
    if not isinstance(identifier, str):
        raise EvidenceAdmissionError("Invalid plot identifier")
    tail = tail[end:].lstrip()
    if not tail.startswith(","):
        raise EvidenceAdmissionError("Invalid plot argument delimiter")
    traces, end = DECODER.raw_decode(tail[1:].lstrip())
    tail = tail[1:].lstrip()[end:].lstrip()
    if not tail.startswith(","):
        raise EvidenceAdmissionError("Invalid plot layout delimiter")
    layout, _ = DECODER.raw_decode(tail[1:].lstrip())
    _finite_tree(traces)
    _finite_tree(layout)
    title = layout.get("title", {}).get("text", "")
    match = re.fullmatch(re.escape(expected_stem) + r"\.xy \(Rwp=([0-9]+(?:\.[0-9]+)?)%\)", title)
    if not match:
        raise EvidenceAdmissionError("Fit title has the wrong exact specimen UUID")
    observed = [trace for trace in traces if trace.get("name") == "Observed"]
    if len(observed) != 1:
        raise EvidenceAdmissionError("Exactly one observed plot trace is required")
    x = [_number(v, "plot x") for v in observed[0].get("x", [])]
    y = [_number(v, "plot y") for v in observed[0].get("y", [])]
    if len(x) != len(y) or not 2 <= len(x) <= 100_000 or any(b <= a for a, b in zip(x, x[1:])):
        raise EvidenceAdmissionError("Invalid plot-observed vector")
    meta = {None, "Observed", "Calculated", "Background", "Difference", "Missing peaks", "Extra peaks"}
    notations = list(dict.fromkeys(trace.get("name") for trace in traces if trace.get("name") not in meta))
    return {"source_sha256": sha256(data), "source_title": title,
            "reported_rwp_percent": _number(match.group(1), "reported Rwp"),
            "reported_phase_notations": notations,
            "reported_notations_are_verified_phases": False,
            "all_source_trace_names": [trace.get("name") for trace in traces],
            "observed_plot_x": x, "observed_plot_y": y,
            "source_annotations": [item.get("text") for item in layout.get("annotations", [])],
            "html_executed": False, "observed_plot_is_instrument_raw": False}


def compare_plot_to_raw(plot: dict, raw: dict) -> dict:
    """Describe transformations; never adjust raw measurements to fit a plot."""
    xs, ys = plot["observed_plot_x"], plot["observed_plot_y"]
    axis, counts = raw["axis"]["derived_positions"], raw["counts"]
    if not len(xs) == len(ys) == len(axis) == len(counts):
        raise EvidenceAdmissionError("Plot/raw point counts differ")
    differences = [a-b for a, b in zip(ys, counts)]
    return {"points": len(counts), "y_exactly_instrument_raw": ys == counts,
            "plot_y_minus_raw_min": min(differences), "plot_y_minus_raw_max": max(differences),
            "all_plot_y_equal_raw_plus_one": all(d == 1 for d in differences),
            "x_max_abs_difference_degrees": max(abs(a-b) for a, b in zip(xs, axis)),
            "transformation_cause_established": False,
            "raw_counts_or_metadata_modified": False}


def _history_flags(sample: dict) -> list[dict]:
    flags = []
    synthesis = sample.get("synthesis") or {}
    if synthesis.get("mass_for_xrd_mg") is not None and synthesis["mass_for_xrd_mg"] <= 0:
        flags.append({"kind": "invalid_positive_loaded_mass", "source_value": synthesis["mass_for_xrd_mg"], "resolved": False})
    for scan in (sample["characterization"].get("xrd") or {}).get("scans", []):
        match = re.search(r"_([0-9]+)min_", scan["filename"])
        if match and synthesis.get("heating_time") != float(match.group(1)):
            flags.append({"kind": "ledger_filename_dwell_conflict", "filename": scan["filename"],
                          "ledger_heating_time": synthesis.get("heating_time"),
                          "filename_minutes_not_authoritative": float(match.group(1)), "resolved": False})
        for case in scan.get("refinement_cases", []):
            weights = case.get("phase_weights", {})
            total = sum(weights.values())
            if not math.isfinite(total) or any(v < 0 for v in weights.values()) or abs(total-1) >= .02:
                flags.append({"kind": "nonunit_reported_weight_sum", "filename": scan["filename"],
                              "case_rank": case.get("rank"), "source_sum": total, "resolved": False})
    return flags


class DiffractionEvidenceLibrary:
    """Two source-bound evidence bundles, including every reported selected-scan case."""

    def __init__(self, directory: Path):
        self.directory = Path(directory).resolve()
        files = {name: verified_input(self.directory, name) for name in INPUT_PINS}
        self.source_manifest = [{"name": name, "bytes": len(files[name]), "sha256": sha256(files[name]),
                                 "url": INPUT_PINS[name][2]} for name in sorted(files)]
        self.source_manifest_sha256 = canonical_sha256(self.source_manifest)
        for record_name in ("precursor-genome-record.json", "aif-record.json"):
            meta = read_json(files[record_name])["metadata"]
            if meta.get("access_right") != "open" or meta.get("license", {}).get("id") != "cc-by-4.0":
                raise EvidenceAdmissionError("Pinned source license/access is not the declared open release")
        ledger = read_json(files["pg-ledger.json"])
        samples = ledger["samples"]
        ids = [sample["sample_id"] for sample in samples]
        if len(ids) != len(set(ids)):
            raise EvidenceAdmissionError("Ambiguous specimen identity")
        extraction = read_json(files["aif-selected-html-members.json"])
        extraction_by_name = {item["local_path"]: item for item in extraction}
        if len(extraction_by_name) != len(extraction):
            raise EvidenceAdmissionError("Ambiguous AIF artifact identity")
        archive, members = inspect_archive(files["pg-raw-scans.zip"])
        self._bundles = {}
        for sample_id, spec in SPECIMENS.items():
            index = ids.index(sample_id)
            sample = copy.deepcopy(samples[index])
            scans = sample["characterization"]["xrd"]["scans"]
            filename = spec["stem"] + ".xrdml"
            matched = [(i, scan) for i, scan in enumerate(scans) if scan["filename"] == filename]
            if len(matched) != 1 or filename not in members:
                raise EvidenceAdmissionError("Exact scan-to-ledger binding is missing or ambiguous")
            scan_index, scan = matched[0]
            member = members[filename]
            raw_bytes = archive.read(member)
            if sha256(raw_bytes) != spec["raw_sha256"]:
                raise EvidenceAdmissionError("Selected raw scan checksum changed")
            raw = parse_xrdml(raw_bytes, spec["stem"])
            fits = []
            for html_name in spec["html"]:
                receipt = extraction_by_name[html_name]
                if (receipt["sha256"] != INPUT_PINS[html_name][1]
                        or Path(receipt["member"]["path"]).name != html_name
                        or Path(receipt["member"]["path"]).parent.name != spec["aif_alias"]):
                    raise EvidenceAdmissionError("AIF alias/member/source binding changed")
                fit = parse_fit_html(files[html_name], spec["stem"])
                fit.update(artifact_name=html_name, source_archive_url=AIF_URL,
                           source_archive_member=receipt["member"]["path"],
                           reported_role=("source_AIF_selected" if "_aif_" in html_name else "source_minimum_Rwp_selected"))
                fit["raw_comparison"] = compare_plot_to_raw(fit, raw)
                # The known version has a nonidentity +1-count transformation.
                # Failure is not silently normalized into a successful join.
                comparison = fit["raw_comparison"]
                if not comparison["all_plot_y_equal_raw_plus_one"] or comparison["x_max_abs_difference_degrees"] > .00006:
                    raise EvidenceAdmissionError("Unqualified cross-release numerical transformation")
                fits.append(fit)
            raw.update(source_archive_member=member.filename, source_archive_url=PG_RAW_URL)
            self._bundles[sample_id] = {
                "schema_version": SCHEMA_VERSION, "sample_id": sample_id, "aif_alias": spec["aif_alias"],
                "exact_source_stem": spec["stem"], "source_ledger_pointer": f"/samples/{index}",
                "source_ledger_sha256": INPUT_PINS["pg-ledger.json"][1],
                "source_sample_record": sample, "source_workflow_spec": copy.deepcopy(ledger.get("workflow_spec")),
                "selected_scan_list_index": scan_index,
                "source_active_scan_list_index": sample["active_scan_index"],
                "raw_pattern": raw, "reported_AIF_and_minimum_Rwp_fits": fits,
                "all_reported_selected_scan_cases": copy.deepcopy(scan["refinement_cases"]),
                "source_assessment_contract": {
                    "manual_acceptance_and_quality_are_source_assessments": True,
                    "unreviewed_is_not_rejected": True, "quality_scale_from_source_schema": {"1": "perfect", "2": "mostly good", "3": "questionable"},
                    "winner_label": None, "phase_truth": None,
                    "source_weight_numbers_converted_or_renormalized": False,
                    "reported_weight_percent_name_is_not_a_validated_unit": True,
                    "AIF_preference_is_not_manual_expert_truth": True,
                    "repeated_scans_establish_independent_preparations": False},
                "history_flags": _history_flags(sample),
                "limitations": ["Candidate atomic CIFs are not supplied or substituted.",
                                "Reported phase notations are not verified phases.",
                                "Source fit disagreements are retained; no preferred scientific answer is assigned.",
                                "Historical reads perform no synthesis, acquisition, replication or new phase inference."],
                "capabilities": copy.deepcopy(CAPABILITIES),
            }
        archive.close()
        self._projection = {"schema_version": SCHEMA_VERSION,
                            "scope": "source-bound historical evidence ingestion only; no executable phase benchmark, phase truth, new measurement or agent result",
                            "source_manifest": self.source_manifest,
                            "source_manifest_sha256": self.source_manifest_sha256,
                            "capabilities": copy.deepcopy(CAPABILITIES), "specimens": self._bundles}
        self.projection_sha256 = canonical_sha256(self._projection)

    def project(self) -> dict:
        return copy.deepcopy(self._projection)

    def read(self, sample_id: str) -> dict:
        if sample_id not in self._bundles:
            raise EvidenceAdmissionError("Specimen not admitted by this version")
        return {"evidence": copy.deepcopy(self._bundles[sample_id]),
                "receipt": {"cached": True, "reading_pinned_historical_evidence": True,
                            "new_observations": 0, "new_acquisitions": 0,
                            "new_empirical_measurements": 0, "new_preparations": 0,
                            "new_simulated_measurements": 0}}
