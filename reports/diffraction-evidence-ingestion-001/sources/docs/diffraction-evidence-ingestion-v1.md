# Diffraction evidence ingestion v1

This extension admits **two historical specimen bundles** for future materials reasoning: PG_0734 (AIF alias PG_53) and PG_1444 (alias PG_65). It preserves the exact raw counts, declared units and wavelength metadata, original synthesis and thermal records, every reported selected-scan interpretation and the separate AIF, minimum-Rwp and manual source assessments. There is no phase winner label, atomic CIF substitution, new refinement, synthesis simulator, new measurement or executable phase benchmark.

The [primary-source research review](xrd-phase-evidence-source-review-2026-10-23.md) explains the corrected 2023 A-Lab archive, the later raw releases, exact sample joins and unresolved scientific limitations. The original 2023 archive has CIFs and fit images, but no numerical raw scans. It is not mixed into these two later specimen bundles.

## Reproduce the inputs

From the repository root, with a Python 3 environment and public network access:

```bash
python scripts/fetch_diffraction_evidence_v1.py
python -m unittest tests.test_diffraction_evidence_import_v1 -v
```

The fetcher downloads the 23 MB raw ZIP and 31 MB pinned ledger plus their small schema/license sources. It retrieves only four CRC- and SHA-verified HTML members through bounded HTTP ranges from the 309 MB AIF archive, about 6 MB compressed in total. It never executes the downloaded HTML, schema text or serialized refinement objects. It refuses servers that ignore byte ranges before reading the full archive. The exact historical API metadata and range-selection receipts are retained in `tests/fixtures/diffraction-evidence-v1`; they are copied as historical receipts, not represented as freshly fetched API statistics. Every admitted input has a fixed size and SHA256 in the importer.

The default input directory is `reports/alab-xrd-source-research-001`. If all pinned files already exist, the fetch command verifies them without overwriting. A partial or changed directory fails closed. Preserve it and use a fresh `--output` directory for a new retrieval; a library can read that location explicitly. The tests deliberately require the actual data and do not silently skip missing-source checks. Network availability and the external host retaining these exact bytes remain prerequisites; fresh-machine reproduction is not implied by a local test pass.

## Use the historical evidence

```python
from pathlib import Path
from labenv.diffraction_evidence_import_v1 import DiffractionEvidenceLibrary

library = DiffractionEvidenceLibrary(Path("reports/alab-xrd-source-research-001"))
result = library.read("PG_0734")
counts = result["evidence"]["raw_pattern"]["counts"]
assert result["receipt"]["new_observations"] == 0
```

The receipt labels cached historical access. Re-reading data does not create an independent preparation or measurement. The projected coordinate array is explicitly derived by interpolating the XRDML-declared endpoints over count index; it is not described as an independently stored raw coordinate vector. All four source plot-observed vectors differ from the instrument counts by exactly +1; their small coordinate differences and unestablished transformation cause are retained. The raw counts are never normalized to agree with the plots.

`source_sample_record` retains the full source record, including thermal profiles and the original field names and numbers. `all_reported_selected_scan_cases` preserves unreviewed `null` assessments; they do not become rejected or accepted. `reported_AIF_and_minimum_Rwp_fits` stores reported phase notations, not verified phases. The manual assessment is a separate source, and can disagree with both. Values named `weight_percent` are not silently converted or renormalized; invalid totals and contradictory history fields are flagged when present. Units are not invented for source fields that do not declare them.

## Qualify this bounded import

```bash
python scripts/run_owned_command.py \
  --output reports/my-diffraction-owner/command -- \
  python scripts/qualify_diffraction_evidence_import_v1.py \
  --output reports/my-diffraction-import
```

Use fresh output paths. This CPU-only command copies and hashes its selective importer, test, owner, fetcher and documentation dependencies plus all eleven historical input files. It writes `evidence.json`, `qualification.json`, `tests.log` and the exact retained sources. The qualifier separately reopens original XML, ledger and plot literals to recompute count/axis/transform and assessment checks, runs the adversarial tests, and verifies source bytes remained unchanged. Its passed flag qualifies **evidence ingestion only**; separate fields remain false for phase inference, scientific conclusions and an executable phase benchmark. The supervisor's terminal record establishes command lifetime, not scientific validity.

Before creating an agent phase task, obtain legally usable candidate atomic CIFs with reviewed exact mappings, separate actor evidence from evaluator assessments, predeclare finite acquisitions and abstention criteria, and identify actual available measurements that can discriminate hypotheses. Unsupported orthogonal measurements must remain unavailable. Source-author choices and fit scores cannot substitute for independent phase truth.
