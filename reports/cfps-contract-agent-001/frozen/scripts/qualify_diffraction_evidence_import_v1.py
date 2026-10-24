"""Qualify bounded historical XRD ingestion, not phase inference or a model run."""
from datetime import datetime, timezone
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback
import unittest
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.diffraction_evidence_import_v1 import (
    CAPABILITIES, DEFAULT_SOURCE, INPUT_PINS, SPECIMENS,
    DiffractionEvidenceLibrary, canonical_sha256, verified_input,
)
from labenv.owned_command import watch_parent


SOURCE_FILES = (
    "labenv/__init__.py", "labenv/owned_command.py",
    "scripts/run_owned_command.py", "labenv/diffraction_evidence_import_v1.py",
    "scripts/qualify_diffraction_evidence_import_v1.py", "tests/test_diffraction_evidence_import_v1.py",
    "scripts/fetch_diffraction_evidence_v1.py",
    "tests/fixtures/diffraction-evidence-v1/aif-record.json",
    "tests/fixtures/diffraction-evidence-v1/precursor-genome-record.json",
    "tests/fixtures/diffraction-evidence-v1/aif-selected-html-members.json",
    "docs/diffraction-evidence-ingestion-v1.md",
    "docs/xrd-phase-evidence-source-review-2026-10-23.md",
)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")
    temporary.replace(path)


def independent_source_checks(projection, input_directory):
    """Reopen retained source bytes instead of trusting importer assertions."""
    checks = []

    def check(name, passed, **details):
        checks.append(dict(name=name, passed=bool(passed), **details))

    # Separate JSON/XML decoders and vector arithmetic from the importer helpers.
    ledger = json.loads((input_directory/"pg-ledger.json").read_text())
    samples = {sample["sample_id"]: sample for sample in ledger["samples"]}
    check("exact two admitted specimens", set(projection["specimens"]) == {"PG_0734", "PG_1444"})
    check("no executable or truth capability", projection["capabilities"] == CAPABILITIES)
    with zipfile.ZipFile(input_directory/"pg-raw-scans.zip") as archive:
        filenames = archive.namelist()
        for sample_id, spec in SPECIMENS.items():
            bundle = projection["specimens"][sample_id]
            sample = samples[sample_id]
            raw = bundle["raw_pattern"]
            exact = [name for name in filenames if Path(name).name == spec["stem"] + ".xrdml"]
            check(sample_id + ": unique raw UUID member", len(exact) == 1)
            data = archive.read(exact[0])
            xml = ET.fromstring(data)
            local = lambda node: node.tag.rsplit("}", 1)[-1]
            count_node = next(node for node in xml.iter() if local(node) in {"counts", "intensities"})
            original_counts = [float(v) for v in count_node.text.split()]
            check(sample_id + ": raw member hash", hashlib.sha256(data).hexdigest() == spec["raw_sha256"] == raw["source_sha256"])
            check(sample_id + ": every historical count unchanged", raw["counts"] == original_counts and len(original_counts) == 8301)
            check(sample_id + ": count unit from original XML", raw["count_unit"] == count_node.attrib.get("unit") == "counts")
            check(sample_id + ": complete specimen history unchanged", bundle["source_sample_record"] == sample)
            check(sample_id + ": source workflow unchanged", bundle["source_workflow_spec"] == ledger["workflow_spec"])
            scan = sample["characterization"]["xrd"]["scans"][bundle["selected_scan_list_index"]]
            check(sample_id + ": every reported selected-scan case unchanged", bundle["all_reported_selected_scan_cases"] == scan["refinement_cases"] and len(scan["refinement_cases"]) == 2)
            reviews = [case.get("verification") for case in bundle["all_reported_selected_scan_cases"]]
            check(sample_id + ": reviewed and null assessments kept separate", reviews[0]["is_accepted"] is True and reviews[1] is None)
            contract = bundle["source_assessment_contract"]
            check(sample_id + ": no invented phase label", contract["winner_label"] is None and contract["phase_truth"] is None)
            check(sample_id + ": exact alias and UUID", bundle["aif_alias"] == spec["aif_alias"] and raw["sample_id"] == spec["stem"])
            axis_node = next(node for node in xml.iter() if local(node) == "positions" and node.attrib.get("axis") == "2Theta")
            endpoints = {local(node): float(node.text) for node in axis_node}
            source_axis = [endpoints["startPosition"] + i*(endpoints["endPosition"]-endpoints["startPosition"])/(len(original_counts)-1) for i in range(len(original_counts))]
            check(sample_id + ": explicitly derived source-endpoint axis", raw["axis"]["derived_positions"] == source_axis and raw["axis"]["unit"] == axis_node.attrib.get("unit"))
            source_wavelengths = [dict(source_field=local(node), source_text=node.text, value=float(node.text), unit=node.attrib.get("unit"), parent_attributes=dict(parent.attrib))
                                  for parent in xml.iter() if local(parent) == "usedWavelength" for node in parent
                                  if local(node) in {"kAlpha1", "kAlpha2", "kBeta", "ratioKAlpha2KAlpha1"}]
            check(sample_id + ": wavelength fields from declared XML only", raw["source_wavelength_metadata"] == source_wavelengths)
            check(sample_id + ": both source fit roles retained", [x["reported_role"] for x in bundle["reported_AIF_and_minimum_Rwp_fits"]] == ["source_AIF_selected", "source_minimum_Rwp_selected"])
            for fit in bundle["reported_AIF_and_minimum_Rwp_fits"]:
                name = fit["artifact_name"]
                text = (input_directory/name).read_text()
                tail = text[text.rfind("Plotly.newPlot(")+len("Plotly.newPlot("):].lstrip()
                decoder = json.JSONDecoder()
                _, end = decoder.raw_decode(tail)
                tail = tail[end:].lstrip()[1:].lstrip()
                traces, end = decoder.raw_decode(tail)
                tail = tail[end:].lstrip()[1:].lstrip()
                layout, _ = decoder.raw_decode(tail)
                observed = next(trace for trace in traces if trace.get("name") == "Observed")
                prefix = sample_id + ": " + name
                check(prefix + ": literal plot identity/data unchanged", fit["source_title"] == layout["title"]["text"] and fit["observed_plot_x"] == observed["x"] and fit["observed_plot_y"] == observed["y"])
                offsets = [a-b for a, b in zip(observed["y"], original_counts)]
                error = max(abs(a-b) for a, b in zip(observed["x"], source_axis))
                check(prefix + ": all +1 offsets verified separately", len(offsets) == 8301 and set(offsets) == {1.0} and fit["raw_comparison"]["all_plot_y_equal_raw_plus_one"])
                check(prefix + ": source x difference independently computed", error == fit["raw_comparison"]["x_max_abs_difference_degrees"] and error <= .00006)
                source_notations = list(dict.fromkeys(trace.get("name") for trace in traces if trace.get("name") not in {None, "Observed", "Calculated", "Background", "Difference", "Missing peaks", "Extra peaks"}))
                check(prefix + ": reported notations retained without phase claim", fit["reported_phase_notations"] == source_notations and fit["reported_notations_are_verified_phases"] is False and fit["html_executed"] is False and fit["observed_plot_is_instrument_raw"] is False)
    return checks


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--source", type=Path, default=ROOT/DEFAULT_SOURCE)
    args = parser.parse_args()
    output = args.output.resolve()
    if output.exists() or not output.is_relative_to(ROOT/"reports"):
        raise ValueError("Fresh report output beneath this repository's reports directory required")
    output.mkdir(parents=True)
    before = {relative: digest(ROOT/relative) for relative in SOURCE_FILES}
    bindings = []
    for relative in SOURCE_FILES:
        target = output/"sources"/relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT/relative, target)
        bindings.append(dict(original_path=relative, copied_path=str(target.relative_to(output)), sha256=before[relative]))
    for name in INPUT_PINS:
        verified_input(args.source, name)
        target = output/"historical-sources"/name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.source/name, target)
        bindings.append(dict(original_path=str((args.source/name).resolve().relative_to(ROOT)), copied_path=str(target.relative_to(output)), sha256=INPUT_PINS[name][1]))
    run = dict(status="running_cpu_evidence_ingestion", started_utc=datetime.now(timezone.utc).isoformat(),
               scope="Historical evidence ingestion only; no model, GPU, phase fit, experimental acquisition or phase truth qualification.",
               input_path_base="this report directory", bindings=bindings,
               runtime=dict(executable=sys.executable, python_version=sys.version,
                            executable_sha256=digest(sys.executable)))
    save(output/"run.json", run)
    checks = []
    error = None
    try:
        library = DiffractionEvidenceLibrary(output/"historical-sources")
        projection = library.project()
        save(output/"evidence.json", projection)
        checks.extend(independent_source_checks(projection, output/"historical-sources"))
        for sample in SPECIMENS:
            first = library.read(sample)
            second = library.read(sample)
            checks.append(dict(name=sample + ": idempotent cached historical read", passed=first == second and all(value == 0 for key, value in second["receipt"].items() if key.startswith("new_"))))
        with (output/"tests.log").open("w") as stream:
            suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_diffraction_evidence_import_v1")
            result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        checks.append(dict(name="meaningful source and adversarial tests", passed=result.wasSuccessful() and result.testsRun >= 17 and not result.skipped,
                           tests_run=result.testsRun, failures=len(result.failures), errors=len(result.errors), skipped=len(result.skipped)))
        run["projection_sha256"] = canonical_sha256(projection)
    except Exception as exc:
        error = repr(exc)
        (output/"error.log").write_text(traceback.format_exc())
        checks.append(dict(name="source ingestion completed", passed=False, error=error))
    unchanged = all(digest(ROOT/relative) == expected for relative, expected in before.items())
    copies_bound = all(digest(output/item["copied_path"]) == item["sha256"] for item in bindings)
    checks.extend([dict(name="selectively captured source bytes unchanged", passed=unchanged),
                   dict(name="all retained input/source copies hash-bound", passed=copies_bound)])
    passed = bool(checks) and error is None and all(item["passed"] for item in checks)
    report = dict(schema_version="diffraction-evidence-ingestion-qualification-v1", status="passed" if passed else "failed",
                  ingestion_qualification_passed=passed, phase_inference_qualified=False, scientific_conclusion_qualified=False,
                  actual_agent_run=False, new_measurements=0, new_preparations=0, executable_phase_benchmark=False,
                  capabilities=copy.deepcopy(CAPABILITIES), checks=checks, bindings=bindings,
                  input_path_base="this report directory", projection_sha256=run.get("projection_sha256"),
                  runtime=run["runtime"],
                  source_capture_scope="selective importer/test/qualifier/owner/docs dependencies and eleven checksum-pinned historical input files; not the whole application",
                  scope=run["scope"], error=error, recorded_utc=datetime.now(timezone.utc).isoformat())
    save(output/"qualification.json", report)
    run.update(status="completed" if passed else "failed", finished_utc=datetime.now(timezone.utc).isoformat())
    save(output/"run.json", run)
    print(json.dumps(dict(status=report["status"], checks=len(checks), specimens=2,
                         phase_inference_qualified=False, output=str(output))))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
