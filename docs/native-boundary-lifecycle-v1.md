# Native boundary and reward lifecycle fixture

`integrations/arena/qualify_native_boundary_lifecycle_v1.py` is a short native
Arena integration test. It is not an autonomous experiment, a model comparison,
an elastic-solver qualification or evidence of a learned policy. Physical
qualification remains pending until its fresh owned run and independent audit
complete.

Two actual furnished worlds execute nine declared upstream environment steps:
both refuse weighing while ready; world0 explicitly stops unresolved and alone
resets into its second epoch; an idle step separates this from world1's stop and
selected reset; both then explicitly stop their second epochs, with intervening
idle steps. A final idle step tests both inactive worlds. There are four explicit
unresolved episodes and no successful scientific episodes.

The fixture uses the unchanged scientific skill ActionTerm and optional native
RewardManager configuration. Its explicit `DisabledUnusedAssay` has only reset
and empty render-request support. Any attempted `handle` or `solve` increments
the retained failure record and raises. It cannot produce a measurement or
silently stand in for a failed numerical provider.

The worker freezes the existing manager-room, network, backend and plan as inputs,
all owned application Python sources present at admission, and four actual
imported native SDK files. It owns the standard GPU lease. Snapshot records
retain actual physics counters, masks, epoch/reset state, public receipts,
reward-ledger state, rigid poses/joints and PhysX mass/inertia readbacks.

`labenv/native_boundary_lifecycle_audit_v1.py` independently reconstructs the
declared schedule, exact selected resets and preserved neighboring lineage,
unresolved event prefixes and every returned SDK reward. Each active step pays
only the declared simulated-time cost; unresolved completion pays zero; inactive
steps pay zero. No positive science reward, assay charge, omitted return or
hidden physical step may qualify. Every subordinate qualification flag is masked
by the complete assessment. The parent supervisor remains outside this worker's
terminal qualification boundary.

Seven CPU tests cover valid bounded arithmetic, forbidden provider execution,
positive or inactive reward contamination, reset/epoch/neighbor corruption,
dropped returns, wrong time units, forced success, substituted SDK/worker
interfaces and retained-copy path escape. These fixtures are not actual physical
execution evidence.

Owner102 is reserved. Admission must wait for the current profile attempt and
reviewer approval, and for all files captured by its full-application snapshot
to be stable. Do not run a prototype into an existing report directory or bypass
the GPU ownership queue. A failure remains a failure; it cannot qualify the
longer instrument workflow, actual scientific agent, numerical material model,
empirical fidelity or RL training.
