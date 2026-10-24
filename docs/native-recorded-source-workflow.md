# Native room with a published-record instrument

This is a separate application domain from the fresh Newton elastic instrument.
Its intended qualification uses actual native robot movement, released custody,
contact weighing, support inspection/intervention, reweighing, guard actuation
and archive handoff. Compression energy and curves come from the pinned BEAR
Crossed Barrel archive. They are historical observations, not new measurements
or a simulated constitutive response. The native source workflow is not yet
physically qualified by the source-only preflight.

The source quantity is **author-reported absorbed energy in joules**. The curve
contains time, machine-coordinate displacement and force. Its machine-work
integral must not replace the authors' reported energy or be described as strain.
The physical specimen is an explicitly declared 35 × 30 × 40 mm rigid handling
envelope with the selected record's actual mass and uniform-envelope inertia.
It does not reconstruct crossed-barrel mechanics.

## Integration API

`RecordedCompressionFactory(native_specimens)` accepts the private
`native-specimens-1` document. Its `.contract` contains `native_specimens`,
`masses_kg`, flat-nine-component `inertias_kg_m2`, source `bindings`, and
`measurement_kind = bear-recorded-specific-absorption`. Provision those actual
native properties before constructing the workflow/action term. The factory
requires genuine SDK readbacks to match; configuration values alone cannot
satisfy it.

The callable uses the ordinary instrument factory keyword arguments:
`network, scene, sim, sample, origins, report, output, event`. The returned bridge
implements `reset`, `handle` and `solve`. Its command is exactly
`{kind: assay, recorded_compression: true}`. It closes and verifies the physical
guard, requires the crosshead to remain retracted, retrieves the source record,
opens the guard, and rechecks custody before releasing the result. It never
drives source displacement or source force into a native deformed mesh.

The result schema is `native-recorded-compression-observation-1`, with
`author_reported_energy_J`, own-world/reset-epoch/job identity, `source_kind:
recorded_data`, and relative `source_result_artifact`, `curve_artifact` and
`source_parameters_artifact` references. Source CSV files retain their original
units; explicit SI column descriptions do not rewrite their bytes.

`verify_observation(observation, *, specimen, world, epoch, job_id, output)`
reopens authoritative source data and retained files, checks exact source and
acquisition lineage, and confines every artifact to the native report root.
Its `source_binding_verified` result does **not** certify balance accuracy,
robotic safety, custody or an elastic model. Independent final scoring must
check those separately from raw native evidence.

## Agent observation boundary

The full contract, source-result JSON, original parameter table, recorded mass,
actual SDK mass, private source parameters, scientific grade and unacquired
outcomes are evaluator inputs. They must not be released through generic event
projection or agent-readable evidence paths. In particular, private
`assay_submitted.parameters` and full `assay.result` events are not public
observations.

After physical retrieval, the public interface may release acquired energy,
quantity/unit, recorded-data provenance, curve lineage and the source limitation.
Balance mass remains the agent's acquired physical observation. A current
measurement can still be biased; source binding must not automatically correct
or prevent the agent from accepting an invalid normalization.

Preflight: `reports/native-recorded-source-preflight-002/qualification.json`.
The eight parser/lineage/interlock-boundary tests and exact published member
checks are source-only preparation. Native room execution, independent scoring,
explicit skill qualification and model validation require separate fresh runs.
