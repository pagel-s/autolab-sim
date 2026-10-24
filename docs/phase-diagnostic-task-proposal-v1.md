# Next phase task: buy discriminating evidence before accepting a result

Research proposal, 24 October 2026. **This task is not implemented.** The current diffraction importer qualifies historical evidence ingestion, not phase inference. This proposal neither upgrades its claims nor supplies a new physics provider.

The most defensible immediate atomic inputs are an exact public-domain TiO2 prototype pair: **anatase COD1010942, archived revision201954**, and **rutile-type COD1530150, revision176429**. Their full atomic coordinates, occupancies and symmetry operations are present in the original CIFs supplied together by [XRED](https://github.com/WPEM/XRED/tree/916726657c44ef1ca30c475f136835a9f37393c4/biphase/TiO2Rutile%20Anatase). Each exact file explicitly dedicates its data to the public domain; the [COD policy](https://www.crystallography.net/cod/) specifies CC0. These are direct new-task inputs, **not substitutes for the PG/AIF specimens' ICSD structures**.

The retained [atomic-input bundle](../reports/phase-benchmark-source-research-001/tio2-public-domain-bundle/manifest.json) provides URLs, original revisions, file sizes, SHA256s and licenses:

| Input | Bytes | SHA256 |
| --- | --- | --- |
| Anatase, original XRED CIF | 2632 | `1675f18837fe80f413b9c2374998a9e254d39e2e21bbb4cefb86996584a18797` |
| Rutile-type, original XRED CIF | 2099 | `e0bbe47fbb0a23051cf6416cb6beab12d1abe53b26f2694e505cc53b972ffe34` |

Current direct COD copies were also retrieved and have different bytes. They do not silently replace the pinned originals. The old prototype lattice parameters must not be treated as calibrated to a modern physical specimen.

## The scientific decision

**Can the present diffraction evidence distinguish the intended phase state from a competing TiO2 polymorph sufficiently to accept the characterization, or should the laboratory spend another scan credit or defer the conclusion?** The immediate next experiment is a discriminating characterization acquisition. A decision to change an annealing recipe would require a separate, sourced process–phase relationship; no such kinetics provider exists here.

Both candidates have the same elemental formula. Buying composition information alone would not establish the polymorph. A good profile score is likewise insufficient if broadened peaks, background, limited angular coverage or weak minor-phase signal leave alternatives unresolved. Those mechanisms are proposed forward-model variations; they have not been demonstrated by a new run.

The first useful implementation would be a **declared synthetic evidence-allocation experiment**, not a toy label classifier:

- Construct virtual specimens from the exact atomic inputs, retaining construction truth only in a separate evaluator. No measured mixture composition is claimed.
- Give the agent the available observed counts, candidate structures, acquisition settings, remaining budget and explicit tool semantics. Hide specimen truth, future counts, simulator seeds and diagnostic answers.
- Permit bounded angle-range/exposure acquisitions through one common XRD interface. Reanalysis of cached counts yields zero new observations; a genuinely new simulated detector acquisition is a new observation of the same specimen, not a new preparation.
- Let the agent compare competing hypotheses, request informative data, accept a bounded phase conclusion or abstain. Do not supply a recovery recipe or force a diagnostic action.
- Measure false confirmation, missed phase, justified unresolved outcomes and acquisition cost on frozen held-out cases. Show the actual executed requests and evidence changes, rather than crediting a verbal plan.

A consequential result would be an agent declining to release a characterization after its first attractive fit, selecting another measurement, and then either supporting the phase conclusion or preserving ambiguity. That result must be earned. If the initial observation already separates all cases, the proposed diagnostic task has little value and should fail its design review before any agent comparison.

## Gates before implementation can count as a benchmark

1. **Atomic correctness:** independently verify symmetry/origin conventions, expanded multiplicities, occupancies, TiO2 stoichiometry and lattice units. Anatase uses an explicit origin setting; ignoring the supplied symmetry operations is unacceptable.
2. **Actual forward physics:** qualify reflection positions and structure factors against an independent crystallographic calculation. Declare wavelength, spectral components, broadening, background, texture, exposure and counting process. No hard-coded phase peaks or oracle label-to-spectrum shortcuts.
3. **Quantity meaning:** structure-factor amplitudes, intensity coefficients and mass fractions are distinct. A mass-fraction objective requires validated cross-phase scaling. Otherwise restrict the first task's claims to phase discrimination within the declared synthetic model. It would not establish real phase-fraction calibration.
4. **Identifiability:** reference policies must demonstrate cases with useful, costly diagnostics and cases that remain unresolved at the available budget. Freeze cases and nuisance distributions before actual calls; do not retain only seeds that make the agent look successful.
5. **Independent scoring:** reconstruct hidden construction labels and acquisition receipts separately from the actor. Retain all failures, incomplete decisions and abstentions. Held-out noise and model discrepancy must be declared; exact reuse of one forward model is not experimental validation.
6. **Execution contract:** no full-pattern, future-count or filename leakage; finite resource accounting; exact request/response lineage; cached analysis cannot manufacture evidence. Local models only.
7. **Laboratory integration:** qualify holder identity, loading/custody, instrument availability and the measurement-provider link before claiming an embodied phase workflow. A rendered diffractometer supplies none of those guarantees by itself.

## What the experimental sources can and cannot add

The XRED TiO2 directory includes a 2501-point experimental CSV associated with the two structures. It supplies no independent mixture fractions, specimen preparation record or header units. The README also describes background removal and WPEM processing. It is **experimental context for a future external stress test**, not unmodified raw instrument data or an adjudicated phase/fraction oracle.

A stronger future empirical task is the [2024 weighed-mixture study](https://doi.org/10.1107/S2052252524006766): its author repository contains32 experimental XY patterns and precise nominal recipe labels for calcite/gibbsite/dolomite/hematite. Two exact records and a pure reference were retrieved. The label basis is weighing rather than our diffraction fitting. However, the repository has no explicit license and its inspected simulation directory supplies only the calcite CIF. Rights for reuse and the other three exact atomic inputs remain unresolved; nominal weighings also do not establish uncertainty-free phase purity. The [feasibility report](../reports/phase-benchmark-source-research-001/feasibility.json) records these obstacles.

The IUCr round-robin is another strong source for **quantification of known component phases**, including an amorphous-content confound. It supplies atomic coordinates as text and weighed/XRF reference values, but not a ready licensed CIF package. Its original raw URLs returned403 during direct retrieval; the primary pages remain readable through the web tool. No raw-file checksum, converted CIF or completed benchmark is claimed for that route.

The decision is therefore to retain the clean atomic pair and this task specification, then earn the gates above. Adding a classifier or a new provider merely to mark a third workflow complete would weaken the project.
