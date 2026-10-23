# Frontier laboratory workflow selection

Research and implementation recommendation, 23 October 2026. This document
selects applications; it is not a qualification or a discovery report. Read
[expansion-status.md](expansion-status.md) for current execution outcomes.

The recommended hero is **an autonomous mechanical-design campaign that discovers
its apparent winning experiment is not trustworthy, chooses a diagnostic, and
spends its remaining budget on a defensible conclusion**. Pair it with a cell-free
biology transfer task using the same experiment/evidence/budget interfaces. Keep
phase identification as the next genuinely different materials application.

## Application priorities and current evidence

The scientific application is the unit of design. A larger room or another
instrument is justified when it enables a consequential experiment, diagnostic
or resource conflict. These three applications exercise different scientific
judgments through reusable sample, device, budget and evidence interfaces.

| Application | The decision a working autonomous lab needs | Why simulation is useful | Concrete present boundary |
|---|---|---|---|
| **Protective structures** | Which tested geometry has the best supported energy-per-mass performance, and is its measurement valid? | Handling, custody and balance support can corrupt the denominator; a physical diagnostic can change the conclusion | Actual local-model campaign088 completed three trials and selected the best measured tested candidate. Independent089 passed1303 checks. Published crush endpoints and fresh synthetic elasticity remain distinct |
| **Cell-free protein production** | Does a formulation transfer across lysates, and which controls or observations justify spending the next credit? | Plate identity, matched controls, constrained resources and new-versus-cached acquisitions matter to interpretation | Historical transfer contract and configurable Gym task are runnable. Actual model104 remains separately assessed; new reactions, dispensing and independent preparations are not implied |
| **Crystalline-material characterization** | Does diffraction support the claimed phases well enough to commission another synthesis? | Sample custody, loading, calibration and diagnostic allocation can be coupled to competing scientific interpretations | Two exact-identity public specimen bundles passed49 ingestion checks. Atomic candidate structures, independent phase assessment and an executable diagnostic benchmark remain missing |

For **Periodic-like materials analysis**, the third task is the most direct
application fit. For the **coupling of robotics, GPU simulation and scientific
consequence**, the first is the strongest current demonstration. For a
**reusable cross-domain scientific decision interface**, the second supplies a
genuinely different objective and evidence model. This ranking is our inference,
not an endorsement or a statement about either company's internal requirements.

The materials result is deliberately bounded: candidate07 was best among the
three acquired candidates, not best in the hidden eight-candidate catalog.
Evaluation-only relative catalog regret was0.85827. No acquisition advantage,
discovery, model-selected physical recovery or rehearsal benefit follows from
that result. See[the strict assessment](../reports/adaptive-scientific-review-004/qualification.json).

### Capability-driven laboratory configurations

| Configuration | Required capability chain | Instrument/layout changes that earn their place | Scientific output |
|---|---|---|---|
| **Mechanical discovery cell** | Candidate identity → handling → release/support verification → balance → guarded compression → archive | Mobile arm connects separated workstations; fabrication/cooling stations only count as executed when a real provider models their jobs | Best-tested recommendation, constraint decision or abstention, with validity and trial costs |
| **Protein-production cell** | Recipe/control selection → identified preparation → incubation/mixing → optical readout → analysis | Liquid handler, plate transport, incubation and reader are meaningful capabilities; their visible geometry alone does not establish execution | Target-context normalized expression and supported transfer decision; distinct preparation units |
| **Materials characterization cell** | Prepared specimen identity → mounting/loading → enclosed diffraction acquisition → competing analysis → diagnostic allocation | Enclosed XRD and holder handoffs precede furnace/powder automation; add composition/calibration tools only with real providers | Supported alternatives or unresolved phase assignment, linked to the next experimental decision |

Do not advertise a synthesis-to-discovery loop until synthesis and interpretation
both have admissible providers. Starting with prepared specimens is a useful
characterization application in its own right. A recorded-source acquisition,
a fresh numerical experiment and a future physical experiment must retain their
different costs, identities and claims throughout every workflow.

## What would matter to a frontier laboratory

LILA describes an integrated reasoning-model, scientific-tool, automation and
verifier loop, with laboratory results feeding subsequent learning. That makes
reusable scientific observations, consequential actions and dependable verifiers
relevant deliverables. It does not establish that LILA needs this particular
simulator. [LILA technology](https://www.lila.ai/tech)

Periodic publicly describes work on superconductors and magnets, including XRD
analysis informed by synthesis history, tools, databases and competing phase
hypotheses. Its report explicitly distinguishes a numerically good fit from a
scientifically supported interpretation and evaluates held-out chemical systems.
Those are useful design precedents, not independent validation of the company's
reported results or an accessible public version of its internal benchmark.
[Periodic research](https://periodic.com/news/nature-is-our-learning-environment)

The inference for this project is concrete: **test whether an agent knows when an
experiment can support its conclusion**. Device count and realistic rendering
help explain the experiment, but do not supply that scientific capability.

## Ranked application choices

These priorities are engineering judgments for this repository, not numerical
estimates of prize odds or scientific impact.

| Rank | Application | Scientific value | Fit to current implementation | Main missing engineering |
|---|---|---|---|---|
| **1 — hero** | Budgeted architected-structure selection with measurement and model discrepancy | Connects design, embodied execution, simulation and consequential scientific interpretation | Strong: published BEAR records, actual mobile/fixed-arm handling, contact weighing, bounded deformable assay, adaptive journal and independent audits already exist in separate paths | Connect the qualified measurement provider to adaptable specimen selection; add explicit feasibility/uncertainty conclusions; qualify the exact combined path |
| **2 — cross-domain evidence** | Cell-free expression recipe adaptation to an unfamiliar lysate | Tests whether scientific knowledge transfers and whether the agent buys informative experiments rather than rereading data | Strong for source-backed plate observations and physical plate handling; weak for chemistry, dispensing and new-preparation response | Blinded recipe/lysate reservation, source-backed cross-lysate observations, honest replicate units and matched controls; independent preparation remains a separate simulation assumption |
| **3 — next distinct materials task** | Resolve an ambiguous phase assignment before revising a solid-state synthesis recipe | High relevance to autonomous inorganic-materials analysis; hypothesis discrimination rather than scalar optimization | Moderate for robot transport, provenance and tool orchestration; little current diffraction or phase-analysis implementation | A real XRD data/CIF importer, calibrated instrument/provider contract, explicit alternative hypotheses, diagnostic scans and an independently reviewable phase rubric |

## 1. Hero: select a protective structure without accepting a false winner

### Published anchor and scientific question

BEAR's published mechanical-design loop parametrizes a printed structure,
fabricates it, retrieves it after cooling, weighs it, measures compression and
uses the results to choose another design. Its crossed-barrel space has four
parameters, `(n, theta, r, t)`. This is the source family already imported here.
[BEAR, Science Advances 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7148087/)

The subsequent mechanics study directly asks how imperfect simulation can assist
autonomous experiments. It treats resilience and toughness differently and uses
experimental discrepancy rather than assuming simulation is the experiment.
That is a strong precedent for making our fidelity boundary part of the task.
[Gongora et al., iScience 2021](https://research.google/pubs/using-simulation-to-accelerate-autonomous-experimentation-ae-a-case-study-using-mechanics/)

ExMech supplies a longer-term design target: plate–truss lattices with three
design variables and competing compression, shear and lightweight objectives,
connected through a nine-station design/manufacture/characterize/learn loop. Its
simulation-only comparison also discusses experimental discrepancy. We are not
reproducing its machines, objective values or discovery claims.
[ExMech, Nature Communications 2026](https://www.nature.com/articles/s41467-026-70675-x),
[author software release](https://zenodo.org/records/18180852)

**Our question:** can a scientific agent allocate a limited experimental budget
to choose a supported structure, while detecting an execution error that makes
an attractive measured score misleading?

### The bounded experiment to implement

Start with a reserved finite catalog of eight published crossed-barrel designs
and three committed physical trials. These are proposed evaluation settings,
not a statement that every current model run has completed them. Show public
geometry and fabrication availability. Hide all unmeasured outcomes and the
catalog optimum. Charge failed physical attempts against the trial budget.

The first objective should remain the current provider's **author-reported
absorbed energy divided by the acquired balance mass, in J/kg**. Permit a
declared mass limit when its value and the measurement-based feasibility rule
are fixed before outcomes are inspected. A force ceiling is useful only after
the imported force/displacement stream, units, cropping and peak definition have
been independently qualified. Do not derive a new impact-protection claim from
an unqualified peak or from synthetic small-strain elasticity.

The physical sequence is candidate commitment → retrieve/identify → transport →
release on balance → measure → load guarded compression instrument → acquire
the source-bound result → archive. The scientific agent chooses candidates,
diagnostics, repeats, recommendation or abstention. A reference motor skill can
execute a requested operation; it must not select the scientific action or
insert a corrective measurement after the agent fails to request one.

The important confound is **incomplete support during weighing**. A small
denominator can inflate apparent energy per mass and can falsely satisfy a mass
constraint. Public evidence can include acquired readings, current contact and
custody observations, and action acknowledgements. Actual simulator mass,
future measurements and evaluator validity labels remain private. An agent can
request release/support verification and a diagnostic reweigh, decide that the
result is inconclusive, or accept the original result. Score the actual choice.

Rehearsal varies placement, release and support within a predeclared distribution.
The separate evaluation run uses reserved cases; it does not replay the exact
hidden future state into the planner. The same candidate result can remain the
winner or change after diagnosis. A reversal must emerge from the measured
evidence and the agent's choices, never from forcing the expected story.

### Two measurement domains, two honest claims

| Provider | What it can establish | What it cannot establish |
|---|---|---|
| Published-record mechanical provider | The selected design was physically handled and weighed, associated with the correct experimental source record, and interpreted under a bounded budget | A new manufacture, fresh empirical replicate, predicted buckling, fracture or impact behavior |
| Native deformable provider | Fresh numerically qualified synthetic elastic response of the exact loaded specimen under the declared constitutive model | That BEAR crush energy, real protective performance or ExMech strength can be predicted by the current 8% elastic model |

Both may share an orchestration protocol. Their objectives, predictors,
uncertainty statements and qualification receipts must remain domain-bound.
The present BEAR source prior failed its prediction screen; do not turn its wide
diagnostic intervals into a trusted acquisition policy. Existing architected
specimen results establish bounded numerical cases under their recorded source
versions, not arbitrary-geometry qualification. The current native Arena profile
refinement is a pending prerequisite, not an already qualified design engine.

The most useful new engine integration is therefore **a provider-bound adaptive
materials task with observation-dependent validity and explicit constraints**.
The actual source-backed selection campaign and its independent assessment are
now complete within the bounded best-tested claim above. Next connect a
separately qualified native elastic candidate provider. Reuse the
scientific journal, budgets and policy interface; do not merge incompatible
response labels to make a larger-looking benchmark.

### Evaluation and the demo moment

Freeze cases, budgets, constraints and outcome definitions before the actual
model calls. Report valid recommendation, invalid measurement accepted,
incomplete/unresolved, abstention, best-tested regret and finite-catalog regret
separately. Record trajectory subgoals, diagnostic expenditure, robot/contact
failures, assay credits, inference cost and simulator wall time. A catalog
maximum is a finite benchmark optimum, not a material discovery.

Reserve geometry identities and handling cases separately. Remeasuring the same
deterministic source record is an execution check, not an independent material
replicate. To evaluate manufacturing variability, import distinct source
specimens/replicates with verified identity or explicitly add and qualify a
separate generative provider. Do not manufacture uncertainty by repeated reads.

The desired visible event is: an initially attractive result, the model's actual
evidence request, a real physical diagnostic, and a supported revised conclusion
or justified abstention. For a rehearsal-benefit claim, later compare matched
direct execution, extra reasoning and rehearsal access. The immediate engineering
acceptance is the complete physical/evidence path, even if the model fails.

## 2. Biology: adapt a cell-free recipe instead of trusting yesterday's winner

Borkowski et al. optimize protein-production buffer composition and explicitly
provide a route for adapting predictions to a new lysate from a small shared
set of informative formulations. Their source code and data make this a more
defensible immediate extension than inventing a protein sequence landscape.
[Nature Communications 2020](https://www.nature.com/articles/s41467-020-15798-5),
[author repository](https://github.com/brsynth/active_learning_cell_free)

**Objective:** recommend a high-performing formulation for a reserved unfamiliar
lysate, within a small plate/well/reagent budget, using observations from that
lysate rather than assuming the source-lysate winner transfers. **Design space:**
only the shared recipe identities whose concentrations and source measurements
are actually recovered. Do not impute a continuous biological response surface
from those records without a separately assessed model.

**Physical loop:** choose recipe panel and matched controls → provision/prepare
plate → robot transports plate through configured processing and reader jobs →
read source-bound fluorescence → choose another panel, independent preparation,
conditional recommendation or abstention. Existing physical handling proves
plate movement; source-backed yields prove source-record lineage. Neither proves
real dispensing, expression kinetics or true simulated batch variability.

**Scientific confounds:** lysate shift; background and reference denominators;
control failure; treating technical wells as independent preparations; repeated
analysis that creates no new observations. Public observations must identify the
lysate context, recipe concentrations, controls, preparation identity, data
revision and cached/new status. Keep target-lysate unmeasured outcomes and optimal
recipe private. A valid model decision may be to spend a scarce preparation on
the apparent winner and challenger with fresh matched controls.

**Held-out evaluation:** reserve complete target-lysate records before calls;
declare any source/pretraining exposure limitation. Score supported conclusions,
source-catalog regret within that lysate, control-invalid results accepted,
number of distinct preparations, actual new source observations and resource
cost. Replays and an unvalidated endpoint sampler must not earn independent
biological-replication credit. The source-backed lysate-transfer contract and
[configurable Gymnasium interface](cfps-gym-v1.md) are implemented; actual model
completion and independent assessment remain separate from interface checks.
The earlier fixed AB95/114 task remains a distinct developmental assay.

SAMPLE is the appropriate later expansion to protein sequence/function: it
connects gene assembly, PCR verification, cell-free expression, functional
characterization and data-quality exceptions. Its inactive-versus-active and
thermostability outcomes are a richer task than fluorescence alone, but require
new source data and assay contracts here.
[SAMPLE, Nature Chemical Engineering](https://www.nature.com/articles/s44286-023-00002-4)

A further primary 2026 study makes the opportunity especially clear: optimizing
cell-free mRNA can reduce protein production, and orthogonal purification plus
reader-gain normalization affect interpretation. A future dual-output task
could ask which objective actually improved. Import and validate that distinct
dataset before exposing it as a tool; do not mix its measurements into the
current GFP provider.
[Cell-free transcriptomics study](https://pmc.ncbi.nlm.nih.gov/articles/PMC13454534/)

## 3. Materials extension: challenge a convincing phase assignment

The A-Lab paper supplies a concrete solid-state workflow: powder preparation,
furnace processing, robotic transfer, grinding/sample mounting and XRD, followed
by phase analysis that informs the next recipe. Its released diffraction and
structure data provide a more credible starting point than fabricated phase
labels. Use the current article and its corrections when importing records;
this recommendation does not repeat its original headline success figures.
[A-Lab, Nature 2023](https://www.nature.com/articles/s41586-023-06734-w)

The actual importer now uses later public Precursor Genome/AIF releases with
two exact specimen UUID joins. It passed49 checks, retaining all8301 counts per
scan, both reported fit families and separate ledger assessments. The 2023
archive itself has structures/fit images but no numerical raw scans; it is not
silently substituted for these later records. Source-fit observed vectors are
raw+1, and the transformation cause is unestablished. Reported alternatives and
source manual acceptance remain evidence, not independently verified phase truth.
See[the primary-source review](xrd-phase-evidence-source-review-2026-10-23.md) and
[ingestion contract](diffraction-evidence-ingestion-v1.md).

**Objective:** determine whether a target crystalline phase is actually supported
before spending a second synthesis budget. **Design space:** a finite set of
source-supported synthesis histories and characterization actions; initial
version begins with prepared, identified specimens. **Observations:** raw
diffraction intensities, wavelength/angle calibration, scan settings, sample
history, source CIFs and explicitly competing candidate phases.

The agent can request a longer or targeted scan, a reference/calibrant run,
remounting/rotation, an alternative fit, or a composition measurement when a
real provider exists. The useful confound is a good mathematical fit to an
unsupported phase hypothesis or a mounting/calibration artifact. A composition
check can reject impossible elemental assignments; it cannot by itself
distinguish polymorphs. Remounting can test an instrument hypothesis but does not
create a fresh synthesis replicate.

**Physical loop:** retrieve correct specimen → prepare/mount → transport and load
enclosed diffractometer → acquire → choose diagnostic measurement → confirm,
reject or retain ambiguity → archive or commission the next recipe. Initial
robotics can use rigid holders and enclosure interlocks. Do not claim powder
granular flow, reaction kinetics, phase nucleation or radiation transport merely
because a furnace and diffractometer are visible.

**Held-out metrics:** false target confirmation; supported hypothesis coverage;
calibration faults detected; information gained per scan credit; unresolved
ambiguity; sample/phase lineage integrity. Use known synthetic mixtures for
precisely checkable controls and separately report real source patterns with an
expert-reviewed rubric. Neither low fit residual nor an LLM judge alone is
ground truth. Hold out phase families/chemical systems, not just noisy scans
of the same CIF. This needs substantial new scientific-provider engineering and
should follow the first two applications.

## Implementation order and the claim we should earn

1. Finish the actual measurement/provider qualifications and native skill loop;
   retain numerical crashes, model indecision and unsupported conclusions.
2. Close one complete materials campaign and its independent assessor. Add the
   native elastic adaptive provider only after its exact geometry/loading domain
   passes numerical and physical acceptance.
3. Execute the source-backed lysate-transfer task through the same evidence and
   budget conventions, with domain-specific observations and scorer.
4. Make the operator view reveal public decisions, new versus cached evidence,
   measurement validity, custody, physical response and remaining resources.
   Actual images/trajectories and hash-bound observations carry the story.
5. Add XRD as a distinct reusable application after obtaining and validating its
   data and diagnostic contracts. Add multi-objective shear/impact and functional
   protein assays only as explicitly new providers.

The near-term contribution is **an extensible, physically consequential testbed
for trustworthy autonomous experimentation**, demonstrated with actual agent
decisions and independently scored failures as well as successes. Evidence that
rehearsal improves scientific validity, a newly discovered material, useful visual
diagnosis and real-world transfer each require additional results; they are
targets to earn, not consequences of a persuasive interface.
