"""Source integrity, safe parsing and scientific boundary tests for XRD ingestion."""
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import MagicMock, patch
import warnings
import zipfile
import zlib

from labenv.diffraction_evidence_import_v1 import (
    CAPABILITIES, DEFAULT_SOURCE, INPUT_PINS, SPECIMENS,
    DiffractionEvidenceLibrary, EvidenceAdmissionError, _history_flags,
    compare_plot_to_raw, inspect_archive, parse_fit_html, parse_xrdml,
    read_json, verified_input,
)
from scripts.fetch_diffraction_evidence_v1 import decompress_member, fetch


ROOT = Path(__file__).resolve().parents[1]


class ActualSourceEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = ROOT / DEFAULT_SOURCE
        cls.library = DiffractionEvidenceLibrary(cls.source)
        cls.projection = cls.library.project()
        with zipfile.ZipFile(cls.source / "pg-raw-scans.zip") as archive:
            cls.raw = {sample: archive.read("data/xrd/raw_scans/" + spec["stem"] + ".xrdml")
                       for sample, spec in SPECIMENS.items()}

    def test_exact_original_specimen_uuid_not_short_alias_join(self):
        for sample, spec in SPECIMENS.items():
            bundle = self.projection["specimens"][sample]
            self.assertEqual(bundle["aif_alias"], spec["aif_alias"])
            self.assertEqual(bundle["raw_pattern"]["sample_id"], spec["stem"])
            for fit in bundle["reported_AIF_and_minimum_Rwp_fits"]:
                self.assertTrue(fit["source_title"].startswith(spec["stem"] + ".xy"))
        with self.assertRaises(EvidenceAdmissionError):
            parse_xrdml(self.raw["PG_0734"], SPECIMENS["PG_1444"]["stem"])

    def test_actual_raw_arrays_units_and_declared_wavelengths(self):
        one, two = (self.projection["specimens"][s]["raw_pattern"] for s in SPECIMENS)
        self.assertEqual((len(one["counts"]), len(two["counts"])), (8301, 8301))
        self.assertEqual(one["counts"][:4], [2878, 2722, 2852, 2846])
        self.assertEqual(two["counts"][:4], [3276, 3260, 3212, 3180])
        self.assertEqual(one["count_unit"], "counts")
        self.assertEqual(one["axis"]["unit"], "deg")
        alpha = next(v for v in one["source_wavelength_metadata"] if v["source_field"] == "kAlpha1")
        self.assertEqual((alpha["value"], alpha["unit"]), (1.540598, "Angstrom"))
        self.assertIn("not an explicitly stored coordinate array", one["axis"]["derived_positions_method"])

    def test_both_plot_transforms_are_explicit_and_never_overwrite_raw(self):
        for bundle in self.projection["specimens"].values():
            raw = bundle["raw_pattern"]
            for fit in bundle["reported_AIF_and_minimum_Rwp_fits"]:
                comparison = fit["raw_comparison"]
                self.assertTrue(comparison["all_plot_y_equal_raw_plus_one"])
                self.assertFalse(comparison["y_exactly_instrument_raw"])
                self.assertFalse(comparison["transformation_cause_established"])
                self.assertLessEqual(comparison["x_max_abs_difference_degrees"], .00006)
                self.assertEqual([v-1 for v in fit["observed_plot_y"]], raw["counts"])
                self.assertFalse(fit["observed_plot_is_instrument_raw"])

    def test_every_selected_scan_case_and_original_review_survives(self):
        for bundle in self.projection["specimens"].values():
            self.assertEqual(len(bundle["all_reported_selected_scan_cases"]), 2)
            raw_cases = bundle["source_sample_record"]["characterization"]["xrd"]["scans"][0]["refinement_cases"]
            self.assertEqual(bundle["all_reported_selected_scan_cases"], raw_cases)
            self.assertTrue(raw_cases[0]["verification"]["is_accepted"])
            self.assertIsNone(raw_cases[1]["verification"])
            self.assertIsNone(bundle["source_assessment_contract"]["winner_label"])
            self.assertIsNone(bundle["source_assessment_contract"]["phase_truth"])
        first = self.projection["specimens"]["PG_0734"]
        self.assertEqual(first["all_reported_selected_scan_cases"][0]["rwp"], 7.84)
        self.assertEqual([x["reported_rwp_percent"] for x in first["reported_AIF_and_minimum_Rwp_fits"]], [7.8, 5.89])
        self.assertEqual(first["all_reported_selected_scan_cases"][0]["verification"]["quality_score_history"], [1, 2, 2])

    def test_source_histories_keep_original_thermal_and_mass_data(self):
        for bundle in self.projection["specimens"].values():
            synthesis = bundle["source_sample_record"]["synthesis"]
            self.assertEqual(synthesis["heating_temperature"], 200)
            self.assertEqual(synthesis["heating_time"], 60)
            self.assertIsInstance(synthesis["temperature_profile"], dict)
            self.assertIn("precursor_actual_masses", synthesis)
            self.assertFalse(bundle["source_assessment_contract"]["source_weight_numbers_converted_or_renormalized"])

    def test_cached_reads_create_no_experiment_or_observation(self):
        for _ in range(2):
            result = self.library.read("PG_0734")
            self.assertTrue(result["receipt"]["cached"])
            for key, value in result["receipt"].items():
                if key.startswith("new_"):
                    self.assertEqual(value, 0)
            result["evidence"]["raw_pattern"]["counts"][0] = -100
        self.assertEqual(self.library.read("PG_0734")["evidence"]["raw_pattern"]["counts"][0], 2878)
        with self.assertRaises(EvidenceAdmissionError):
            self.library.read("PG_53")

    def test_capability_boundary_prevents_phase_truth_and_third_workflow_claim(self):
        self.assertTrue(CAPABILITIES["historical_evidence_ingestion"])
        for key in ["candidate_atomic_structures_available", "candidate_phases_are_verified",
                    "assessment_is_independent_truth", "phase_refinement_enabled",
                    "new_measurement_provider_available", "synthesis_physics_provider_available",
                    "executable_phase_benchmark", "actual_agent_run"]:
            self.assertIs(self.projection["capabilities"][key], False)

    def test_same_size_source_tampering_is_rejected(self):
        original = (self.source/"pg-license.txt").read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"pg-license.txt"
            path.write_bytes(bytes([original[0] ^ 1]) + original[1:])
            with self.assertRaisesRegex(EvidenceAdmissionError, "checksum changed"):
                verified_input(Path(directory), path.name)

    def test_wrong_uuid_html_is_rejected(self):
        data = (self.source/"PG_53_aif_I_2.html").read_bytes()
        with self.assertRaises(EvidenceAdmissionError):
            parse_fit_html(data, SPECIMENS["PG_1444"]["stem"])

    def test_xml_unsupported_units_negative_nonfinite_and_doctype_rejected(self):
        data = self.raw["PG_0734"]
        variants = [data.replace(b'unit="counts"', b'unit="cps"'),
                    data.replace(b'unit="deg"', b'unit="rad"'),
                    data.replace(b"2878 2722", b"-1 2722"),
                    data.replace(b"2878 2722", b"nan 2722"),
                    b'<!DOCTYPE test [<!ENTITY x "1">]>' + data]
        for variant in variants:
            self.assertNotEqual(data, variant)
            with self.subTest(prefix=variant[:80]):
                with self.assertRaises(EvidenceAdmissionError):
                    parse_xrdml(variant, SPECIMENS["PG_0734"]["stem"])


class DefensiveDataParsingTests(unittest.TestCase):
    def test_bounded_zip_member_crc_and_truncation_rejected(self):
        data = b"a finite reported curve; not an executable object"
        compressor = zlib.compressobj(wbits=-15)
        compressed = compressor.compress(data) + compressor.flush()
        receipt = {"size_bytes": len(data), "crc32": f"{zlib.crc32(data)&0xffffffff:08x}"}
        self.assertEqual(decompress_member(compressed, receipt), data)
        for body, spec in [(compressed[:-1], receipt),
                           (compressed, {**receipt, "crc32": "00000000"}),
                           (compressed, {**receipt, "size_bytes": 6_000_001})]:
            with self.assertRaises(ValueError):
                decompress_member(body, spec)

    def test_server_ignoring_range_rejected_before_reading_full_archive(self):
        response = MagicMock()
        response.status = 200
        response.headers = {}
        response.__enter__.return_value = response
        with patch("urllib.request.urlopen", return_value=response):
            with self.assertRaises(ValueError):
                fetch("https://example.invalid/archive.zip", 30, byte_range=(0, 29))
        response.read.assert_not_called()

    def test_json_duplicate_keys_and_nonfinite_numbers_rejected(self):
        for value in [b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e999}']:
            with self.assertRaises(EvidenceAdmissionError):
                read_json(value)

    def test_zip_unsafe_duplicate_or_ambiguous_members_rejected(self):
        for names in [["../bad.xrdml"], ["/bad.xrdml"], ["a.xrdml", "a.xrdml"],
                      ["a/x.xrdml", "b/x.xrdml"], ["object.pkl"], ["a\\bad.xrdml"]]:
            stream = io.BytesIO()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", UserWarning)
                with zipfile.ZipFile(stream, "w") as archive:
                    for name in names:
                        archive.writestr(name, b"not executed")
            with self.subTest(names=names), self.assertRaises(EvidenceAdmissionError):
                inspect_archive(stream.getvalue())

    def test_conflicting_history_and_invalid_weight_flags_do_not_repair_values(self):
        sample = {"synthesis": {"mass_for_xrd_mg": -49, "heating_time": 240},
                  "characterization": {"xrd": {"scans": [{"filename": "sample_60min_uuid.xrdml",
                      "refinement_cases": [{"rank": 1, "phase_weights": {"A": 1, "B": .4}}]}]}}}
        before = copy.deepcopy(sample)
        flags = _history_flags(sample)
        self.assertEqual({x["kind"] for x in flags}, {"invalid_positive_loaded_mass", "ledger_filename_dwell_conflict", "nonunit_reported_weight_sum"})
        self.assertTrue(all(not x["resolved"] for x in flags))
        self.assertEqual(sample, before)

    def test_plot_literal_parsing_cannot_execute_an_embedded_script(self):
        stem = "specimen_uuid"
        traces = [{"name": "Observed", "x": [1, 2], "y": [4, 5]},
                  {"name": "Hypothesis (100 %)"}]
        html = ('<script>throw new Error("must never execute");</script>'
                + 'Plotly.newPlot("id",' + json.dumps(traces) + ','
                + json.dumps({"title": {"text": stem + ".xy (Rwp=3.4%)"}}) + ');').encode()
        parsed = parse_fit_html(html, stem)
        self.assertEqual(parsed["observed_plot_y"], [4, 5])
        self.assertEqual(parsed["reported_phase_notations"], ["Hypothesis (100 %)"])
        self.assertFalse(parsed["html_executed"])

    def test_plot_array_mismatch_is_rejected_without_resampling(self):
        raw = {"counts": [1, 2], "axis": {"derived_positions": [1, 2]}}
        plot = {"observed_plot_x": [1], "observed_plot_y": [2]}
        with self.assertRaises(EvidenceAdmissionError):
            compare_plot_to_raw(plot, raw)


if __name__ == "__main__":
    unittest.main()
