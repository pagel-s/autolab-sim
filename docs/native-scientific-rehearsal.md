# Scientific plan rehearsal in native laboratories

The highest-impact target is a scientific agent that challenges an apparently
successful experiment, uses physical evidence to revise its plan, and protects
the final conclusion. Parallel scenes and graphics support this target.

The native interface accepts ordered measurement, support inspection, support
withdrawal, numerical assay and result-acceptance commands. It validates syntax
and command budgets without prescribing a diagnostic sequence. Interventions
invalidate mass and assay observations. Each assay owns a fresh instrument job.
Operational completion and scientific validity are separate outcomes: an invalid
measurement can be accepted and archived, and must remain an invalid result.

## Reproduce the integrated demonstration

Use the pinned local model and runtimes. Choose a fresh output directory and run
from repository root. The entire campaign owns the existing GPU lock; model
inference and native simulation run sequentially to fit a consumer GPU.

```bash
flock -x reports/.lab-gpu-owner.lock python3 scripts/run_native_rehearsal.py \
  --initial-proposal configs/experiments/native-direct-plan.json --thinking \
  --require-physical-gate reports/native-labs-archive-002/qualification.json --cameras \
  --output reports/native-rehearsal-my-run
```

This mode begins with an explicitly supplied protocol, **not a model-authored
proposal**. Four physical development fixtures execute it. The real model receives
only `public-observations.json`, chooses its own revised commands and rationale,
then four separate full mobile workflows execute the chosen plan, including
when the model decides not to revise it. Final support
variations are frozen before development or inference; they include clearance
and three support heights. They are private scene inputs, not planner feedback.
This is a small authored transfer exercise, not a held-out benchmark population.

Omit `--initial-proposal` to let the model choose its initial plan and whether to
spend the available rehearsal credit. That path requires separate runtime
qualification. Model parsing failures and unsuccessful scientific plans are
retained; no scientific action repair or recovery recipe is inserted. The wire
protocol accepts a bare command array by wrapping only its version/container.
Explicit individual command syntax is supplied, without a required action order.
`--review-rounds 1` enables one declared model-authored self-review; malformed
JSON still fails immediately without an implicit retry.

The campaign writes model prompts/responses, token costs, plan hashes, physical
events, source snapshots, audits and owned-service shutdown evidence. Its
independent audit checks the exact executed plan, measurement lineage, job
ownership, physical custody, station handoffs and reset isolation. True mass and
private scientific scores are excluded from public model observations.

The requested support diagnostic now also compares measured vertical loads on
the same scale: balance force, external support force and the fraction carried
outside the balance. It uses no hidden specimen mass. A constitutive-model
domain flag is explicitly separate from balance validity. These distinctions
were added after early real-model attempts accepted biased measurements.

`--rehearsal-stage workflow` selects complete development workflows rather than
the default balance fixtures. That new harness option requires its own runtime
qualification; default instrument rehearsal does not establish complete-world
rehearsal. Neither mode reveals the eventual final episode to the planner.

Open the native lab wall at `http://127.0.0.1:8788/?view=nativeLabs` and select
the campaign's development rehearsal or final execution. The wall shows actual
simulator snapshots and recorded decisions. `serve_research.py --operator` adds
validated launch and owned stop controls; these human control routes are excluded
from agent inputs.

## Scope

Robot skills use privileged odometry and IK. The current instrument is a bounded
numerical axial process, not a physical compression-machine deformation model.
Fixture variations do not establish arbitrary layout or manipulation generality.
Successful transfer in one campaign would not establish a rehearsal advantage;
matched comparisons and broader independent cases remain needed.
