# Absolute support endpoint — bounded physical qualification passed

The new `native-support-absolute-1` contract is implemented in the native runner,
public observations, Gym encoding and independent episode/room audits. The
two-world/two-epoch Gym profiles at `reports/native-support-endpoint-002` and
`-003` each passed **83 checks and four scientifically valid episodes** under
their captured sources. This does not establish model improvement or a full-room
scientific pass. Attempt 001 was interrupted while queued, before physical work;
its stale original status and verified exit are retained in `interruption.json`.
Keep all active sources frozen until their owners exit.

The previous `native_lab_runner.py` implemented `withdraw_support` by subtracting
30 mm from the support's position at the start of **each command**. Repetition
therefore moves it farther down, advances the dependency revision and invalidates
fresh measurements again. The public command has no distance parameter and is
described as withdrawing the support, making a bounded absolute device endpoint
the more realistic interface to investigate. The earlier full-room model failure
involving repeated withdrawal retains its original semantics and score.

The implementation establishes an absolute parked endpoint 30 mm below the
episode's initial support pose. Actual motion invalidates mass/assay freshness;
an observed already-parked support returns `no_effect` without moving or changing
revision. Public state and evaluators use versioned physical-effect events;
legacy journals keep their original action-count semantics. Gym result code 4
exposes no-effect separately while retaining earlier result/action codes.

The passed bounded physical checks establish:

1. First withdrawal physically moves the support, changes the relevant dependency
   revision and requires a fresh measurement. Actual actuator pose/contact
   observations establish completion.
2. Repetition at that endpoint produces an explicit refusal or no-effect response,
   with no further physical movement or silently inserted recovery.
3. Measurement freshness changes only under the new declared dependency contract.
   A no-effect command cannot repair an already biased reading, missing assay or
   unverified release. Regrasp/reseat continues to require fresh measurement.
4. The public observation projection and independent evaluator use the same
   versioned physical-effect events; counting command strings is insufficient.
   Old reports and source snapshots retain their old contract, without rescoring.
5. Per-world reset restores the endpoint, fixture and dependency history without
   affecting sibling laboratories.

Next, execute the model's actual retained
procedure under the new interface in fresh cases. Do not substitute commands or
promise improved model performance before observing it. This is a device-semantics
change, so comparisons must use consistent interfaces and source versions.
