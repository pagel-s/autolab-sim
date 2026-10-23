# XRD phase evidence: primary-source inventory and next milestone

This is a research and ingestion recommendation, **not a third implemented scientific workflow**. No phase fitting, simulated X-ray physics, model inference or new laboratory acquisition was performed. Raw measurements, fitted curves, author assessments and independent truth remain separate.

**Recommendation:** build a small, versioned **diffraction evidence package** from the open Precursor Genome release, starting with the two exact cross-release specimens below. It can support an eventual question: *Does the available evidence justify accepting a phase hypothesis, or should the laboratory defer the conclusion and acquire a discriminating measurement?* Do not enable new refinements until exact candidate atomic structures and redistribution rights are verified. Existing evidence supports ingestion and uncertainty bookkeeping now; it does not support a calibrated synthesis simulator or a definitive phase benchmark.

## What the original A-Lab release actually supplies

The [2023 paper](https://doi.org/10.1038/s41586-023-06734-w) has a formal [19 January 2026 correction](https://doi.org/10.1038/s41586-025-09992-y). The correction reports 36 supported outcomes among 40 previously reported successes, with four inconclusive targets; another target was removed for training overlap. “New” refers to the prediction platform, rather than necessarily new to science. The four inconclusive compositions in the revised table are CaGd2Zr(GaO3)4, KBaGdWO6, Mn7(P2O7)4 and Mg3MnNi3O8. Hf2Sb2Pb4O13 instead has an ordering ambiguity; it is not one of those four presence/composition outcomes.

I downloaded and examined the [current publisher supplementary ZIP](https://media.springernature.com/original/springer-static/esm/art%3A10.1038%2Fs41586-023-06734-w/MediaObjects/41586_2023_6734_MOESM3_ESM.zip), rather than relying on its description. It is 29,664,841 bytes, SHA256 `717c4b558eb8ab52ed54c76bf3666c115db33b765d7273236778c99e40c691ad`. Excluding directories and macOS metadata, its 170 files contain 84 CIFs, 82 rendered fit images, two PDFs, one recipe CSV and one refinement XLSX. **There are no numerical raw diffraction files**, and none of the 84 CIFs embeds measured powder arrays. The recipe CSV summarizes selected recipes; it does not reconstruct all trial histories.

Two exact archive bindings are retained in [corrected-2023-bindings.json](../reports/alab-xrd-source-research-001/corrected-2023-bindings.json):

| Target | Selected recipe summary | Revised author assessment | Important limit |
| --- | --- | --- | --- |
| CaFe2P2O9 | CaO / Fe3O4 / (NH4)2HPO4; 1000 °C, 4 h | Structure, composition and ordering confirmed in table row 22 | CIFs and fit images exist; no raw scan |
| Mg3MnNi3O8 | MgO / MnO2 / NiO; 900 °C, 4 h | Structure confirmed, composition inconclusive in row 128 | CSV still says `Success`; that column must not override the revised assessment |

Publisher open-access terms specify CC BY 4.0, with exceptions for separately credited third-party material. Retain credits and original structures' provenance. A plotted fit must not be digitized and presented as an original instrument scan.

## A practical open raw-data package

[Precursor Genome v1.0, DOI 10.5281/zenodo.21285546](https://zenodo.org/records/21285546), is currently **open, CC BY 4.0** according to both the actual record metadata and downloaded license. Its repository README still says restricted; that is inconsistent with the accessible versioned deposit. Pin the version and checksums rather than resolving that discrepancy silently.

| Component | Exact source | Size / identity | Examination |
| --- | --- | --- | --- |
| Raw scans | [raw_scans.zip](https://zenodo.org/api/records/21285546/files/raw_scans.zip/content) | 23,008,523 bytes; SHA256 `313fb8cd103712c922e4019539278d98113727e1a323bac01cd0c6f60618aebd`; published MD5 matches | Downloaded, ZIP/XML inspected |
| Synthesis / scan / fit ledger | [pinned JSON](https://raw.githubusercontent.com/lauren-walters/precursor-genome/78cb026aa6c9b53aa0ec26ea5611d523bc3c320a/ledger_precursor_genome.json) | 31,165,664 bytes; SHA256 `f8b8aabb5b8718ad912075b9aa10373a5e81659b496348f14c926e432eb42dac` | Downloaded as data; no repository code executed |
| Schema and license | [pinned schema](https://raw.githubusercontent.com/lauren-walters/precursor-genome/78cb026aa6c9b53aa0ec26ea5611d523bc3c320a/schemas_precursor_genome.py), [license](https://raw.githubusercontent.com/lauren-walters/precursor-genome/78cb026aa6c9b53aa0ec26ea5611d523bc3c320a/LICENSE) | Commit `78cb026aa6c9b53aa0ec26ea5611d523bc3c320a` | Text only; source hashes retained |
| Refinement archive | [refinement_pkls.zip](https://zenodo.org/api/records/21285546/files/refinement_pkls.zip/content) | 291,408,941 bytes; published MD5 `49447823b4e017524fd963ec3734af74` | Exact HTTP ranges inspected; whole archive not downloaded or SHA-verified |

Every one of the ledger's 1,351 unique scan filenames maps to exactly one raw member. The ZIP contains 1,417 XRDML files: those 1,351, 49 precursor scans and 17 other scans not referenced by the ledger. These are not 1,417 independent reactions. The ledger describes 1,035 specimens and 1,950 fits, with original thermal traces, precursor masses and assessment histories.

Standalone CIFs are absent from the pinned repository and the refinement archive directory. Candidate names identify ICSD records. Static inspection of selected refinement objects shows numerical curves, lattice parameters, phase names and phase contributions; a key named `structs` is not itself an atomic structure. One selected manual object could not be fully decoded by `pickletools`; that failure remains recorded. No serialized object was executed. Do not infer that an archive's CC BY label grants rights to redistribute separately licensed ICSD atomic structures.

## Two exact raw / synthesis / competing-hypothesis bindings

The [AIF paper](https://doi.org/10.1002/advs.76450) already addresses chemistry-aware interpretation and the distinction between numerical fit and trust. Thus a future contribution should concern consequential evidence acquisition, custody and bounded decisions, rather than claiming the first LLM phase interpreter. Its [public comparison archive](https://zenodo.org/records/21141588) is CC BY 4.0. Actual ZIP inspection finds 160 HTML fits and 146 PNGs in 80 sample folders, with no standalone CIF or raw XRDML; the advertised four files per specimen are not all present.

Four bounded HTML members were read as text and their Plotly JSON parsed without executing JavaScript. Full sample UUIDs in plot titles bind the following aliases to the raw release. Both specimens have 8,301 raw points, Cu Kα metadata and exact recipe / furnace / thermal history in the pinned ledger.

| AIF alias → raw specimen | Source synthesis | AIF-selected hypothesis | Minimum-Rwp hypothesis | Separate ledger author assessment |
| --- | --- | --- | --- | --- |
| PG_53 → PG_0734, UUID `f55b3f9f-1ab6-4aab-8bf6-52d1be6b72ec` | CaCO3 + NH4H2PO4; 200 °C; ledger dwell 60 min | CaCO3 + CaPO4, Rwp 7.80 | CaCO3 + H9C3N, Rwp 5.89 | Different four-phase manual fit, Rwp 7.84; accepted, quality history [1,2,2] |
| PG_65 → PG_1444, UUID `e370d7a3-3314-4590-9b20-b7ff99e06155` | Source formula `FeH4(CO3)2` + SnO2; 200 °C; ledger dwell 60 min | SnO2, Rwp 3.43 | Sn1.808O4, Rwp 3.40 | Different three-phase manual fit, Rwp 3.17; accepted, quality history [1,1] |

These are **competing source hypotheses, not adjudicated phase truth**. In particular, the AIF preference cannot replace the separate manual ledger assessment. The exact candidate identifiers, source titles, original fit labels, raw SHA256s, recipe records and verification histories are in [aif-raw-history-bindings.json](../reports/alab-xrd-source-research-001/aif-raw-history-bindings.json). All four plotted `Observed` arrays equal the raw counts **plus exactly one at every point**; their x coordinates differ by at most 0.00005426° from the raw start/end grid. This establishes a close numerical linkage while retaining a real transformation. The HTML array is not byte-identical instrument data, and no cause for that offset is asserted.

The separate [sample-bindings.json](../reports/alab-xrd-source-research-001/sample-bindings.json) provides PG_0102, PG_0103 and PG_0513 raw-to-ledger bindings. PG_0103 is another useful counterexample: a manually accepted same-scan fit has Rwp 6.56, while an automated alternative has 5.29 and no recorded review. Unreviewed is not rejected. Repeated scans do not establish independent preparations.

## Confounds and boundaries the importer must preserve

- **Identity:** AIF aliases, sample IDs, scan filenames/UUIDs, scan-list indexes, source `scan_index` and fit ranks are different identifiers. Bind exact filenames; never join solely by formula or shortened ID.
- **History:** PG_0102 and PG_0103 report dwell 240 in the ledger but 60 min in filenames. Their reported XRD masses are negative. Preserve both fields and flag unresolved history; do not execute a synthesis recipe inferred from the filename.
- **Units:** Source fields named `weight_percent` have values near fractions summing to one. Two fits sum to 1.4 and 0.2. Preserve numbers and metadata, flag them, and require an explicit reviewed interpretation before conversion or normalization.
- **Labels:** Original success, revised conclusions, manual acceptance, quality history, automated posterior and minimum Rwp are separate typed assessments. None becomes independent truth by renaming a field.
- **Physical alternatives:** Peak overlap, compositionally similar phases, cation disorder, impurity contributions, background/strain choices, preferred orientation, amorphous material and unrecorded handling can make phase claims underdetermined. The available records do not establish all those causes or provide new orthogonal tests.
- **Acquisition:** Existing scans and source spectra are finite recorded evidence. Requesting another historical scan is not a newly simulated reaction, independent preparation or experimental replication. An unavailable discriminating measurement must remain unavailable.

## Bounded next engineering milestone

Implement **ingestion and evidence admission only**, in new versioned modules:

1. Read checksum-pinned ZIP/XML/JSON using standard data parsers, bounded sizes and unique-member checks. No downloaded Python, pickle objects or HTML execution.
2. Produce two specimen bundles for PG_0734 and PG_1444, keeping original scan counts / axes / units, provenance, recipes, thermal-trace pointers, separate candidate hypotheses and distinct source assessments. Keep all candidate cases for each selected scan; do not select a winner using the evaluator label.
3. Emit an explicit capability report: `raw_pattern_available`, `candidate_atomic_structures_available=false`, `assessment_is_independent_truth=false`, `phase_refinement_enabled=false`, `new_measurement_provider_available=false`. Raw-quality and history conflicts should block claims they invalidate, not erase the source specimen.
4. Validate wrong UUID/member, changed source bytes, duplicate members, missing scans, nonfinite data, unsupported XML units, invalid fractions, alias collisions and mistaken plot-as-raw admission. Test that null review cannot be transformed into failure/success and that cached reads create zero new observations.
5. Before an executable task, obtain and review legally usable atomic CIFs with explicit mappings, hold out evaluator assessments, predeclare finite acquisitions and abstention scoring, and identify which measurements can genuinely discriminate hypotheses. Record missing orthogonal evidence rather than manufacture it.

The first task can evaluate **evidence-aware deferral and hypothesis comparison**, not exact phase purity or discovery. A later embodied extension could track powder custody, sample preparation, holder identity, diffractometer availability and acquisition/recovery. Synthesis outcomes must remain historical unless a separately qualified provider is built.

## Why this is relevant to a frontier laboratory

[Periodic's primary phase-analysis description](https://periodic.com/news/nature-is-our-learning-environment) emphasizes combining diffraction with synthesis and handling context and rejecting scientifically implausible interpretations even when fits look attractive. Its FrontierXRD examples and reported performance concern an internal harness and internal data; they are not a downloadable public benchmark or independent validation of our system. Our defensible connection is the same operational question—whether to trust a conclusion and what evidence to acquire next—paired with explicit physical custody and evidence costs. It would complement the existing mechanical-validity and CFPS-transfer applications without pretending that phase discovery is already implemented.

All retrieval receipts, member hashes, source documents and failed inspection boundaries are retained under [reports/alab-xrd-source-research-001](../reports/alab-xrd-source-research-001/). This report is a read-only research examination, not an owned production qualification.
