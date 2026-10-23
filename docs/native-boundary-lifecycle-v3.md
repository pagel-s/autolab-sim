# Native boundary lifecycle v3

This fresh version repairs actual attempt108's readout failure. A native PhysX
root view returned genuine Warp arrays for mass and inertia; the older facade
unwrapper left those arrays unchanged and then called `.cpu()`, which Warp arrays
do not provide. The original failed102 and108 records stay unchanged.

`native_array_readback_v1.tensor` explicitly accepts actual Torch tensors,
Torch-backed SDK facades, and Warp arrays via public `warp.to_torch`. Unsupported
objects are refused. Snapshot metadata records actual runtime types and preserves
mass/inertia values. The installed upstream active-episode mask and reset IDs are
already Torch tensors. A separate real Warp CPU probe also reproduced scalar
indexing failure in the old reward term's terminal mass readout. The fresh
`native_reward_terms_v2` uses the same explicit adapter for that actual mass,
native masks and reset-array conversion. Its weights, terminal oracle, ledger,
clock costs and returned-reward audit remain unchanged; no payout is added.

CPU tests reproduce the old error using a real installed Warp CPU array and test
mass/inertia, existing Torch masks/reset IDs, no data mutation, exact metadata,
and rejection of changed owner, invented backend identity and rehashed positive
reward. These are software checks, not physical qualification.

The fresh native run uses two real worlds, two explicitly unresolved episodes per
world and the same nine-action schedule, complete unused constructor plan, real
upstream stepping, unchanged reward contract and independent lifecycle oracle.
The disabled assay refuses every handle/solve request. No scientific result,
deformable response, model policy, complete workflow or RL training is inferred.

Run only after whole-application source capture is coordinated:

```bash
vendor/IsaacLab-Arena/.venv/bin/python \
  integrations/arena/qualify_native_boundary_lifecycle_v3.py \
  --output reports/native-boundary-lifecycle-003
```

Source/input copies, exact four imported SDK modules, actual root-view types,
every returned SDK reward, selected resets and unresolved outcomes must all pass
the fresh independent assessment. Native shutdown exit zero alone is never used
as evidence of success. Actual exceptions retain a traceback in `execution.json`.
