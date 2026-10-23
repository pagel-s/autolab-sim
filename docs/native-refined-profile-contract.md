# Native solid numerical refinement and explicit device dependency

This is preparation for a new qualification, not a successful native workflow.
The actual `native-furnished-workflow-004` remains failed: both physically loaded
8% solid assays exceeded the unchanged work/elastic-energy gate. Its successful
mobile weighing and physical support intervention remain inspectable separately.

`native-furnished-solid-refinement-001` preserved three failed profiles and a
fatal fourth-profile CUDA graph-capture crash. Fresh owner 103's
`native-furnished-solid-refinement-002` repeats the original two loaded inputs in
the exact native Newton 1.5.2 / Warp 1.16.0 runtime, one owned process per profile.
Its seven profiles retain the
same material, geometry, mass, damping, contact stiffness, motion and acceptance
limits. The finest 32-substep/96-iteration and 64-substep/96-iteration pair must
both pass in both worlds and agree within 2% in energy, reaction and work. A
passing coarse profile cannot replace a failed finest profile. Every attempted
profile and its raw traces remain in the report.

`labenv/native_spatial_profile_v1.py` refuses construction until that complete
probe actually passes. It independently recomputes energy and volume ratios from
every frame's tetrahedral nodes, verifies trace numerics, source copies, input
identities and runtime, and binds all raw artifacts including coarse failures.
The resulting factory performs a fresh solve for every new physically loaded
job. Every new job must match the declared physical parameters; a specimen ID
changes with the actual world and epoch. This bounds qualification to this solid
profile, rather than generalizing it to arbitrary materials or geometry.

The constructor dependency is explicit:

```python
from labenv.native_spatial_profile_v1 import QualifiedInstrumentFactory
from integrations.arena.furnished_workflow_scene_v4 import configuration
from integrations.arena.native_reward_terms_v1 import configure_rewards

factory = QualifiedInstrumentFactory(repo_root, numerical_probe, qualification_sha256)
task, configure = configuration(
    template, network, output, plan,
    instrument_factory=factory,
    reward_configure=configure_rewards,  # optional private training utility
)
```

`furnished_workflow_core_v2.py` preserves the v1 motor, custody, support,
acquisition and science methods. Its constructor receives the factory before
constructing an instrument. `furnished_workflow_scene_v4.py` retains the actual
v3 declared geometry, all nineteen contact monitors, registration assertions and
scientific reset wrapper. No old instrument is constructed and replaced, no
imported global is modified, and no solver method is patched at runtime.

The future `qualify_furnished_workflow_v4.py` binds every existing owned Python
source and the actual imported Arena/Isaac SDK entrypoints. It uses the native
Arena submodule's `manager_based_rl_env.py`, correcting the earlier attempt's
incomplete SDK provenance. When enabled, `RewardReturnAudit` observes the real
RewardManager return before upstream rollout; it never adds a simulator step or
changes the returned reward. The independent audit retains the earlier physical,
lineage, native-readback and numerical checks and adds numerical-profile and
training-return evidence.

Its two initial control prerequisites are typed rather than status-only:
`native_control_prerequisites_v1.py` requires the exact thirteen repeated-control
and thirty isolation gates, verifies their terminal owned worker identities,
recomputes raw motion/reset evidence and reruns the independent isolation audit.
`control-prerequisites.json` binds original and copied qualification, admission,
source, scene and raw-evidence bytes. The actual prior control runs were
revalidated and fifty-one artifacts copied in
`reports/native-control-prerequisite-binding-002`; nine disposable-copy tests in
`native-control-prerequisite-tamper-002` rejected altered receipts, omitted
evidence, arbitrary passed JSON, absolute/parent source paths, symlinks replacing
retained copies and invalid terminal worker identities. They started no
new physics and do not qualify a complete workflow.

When training utility is enabled, `training-rewards.jsonl` preserves every actual
SDK return, including ordinary time costs and inactive worlds. The independent
audit reconstructs event prefixes, episode/reset identities, fresh assay costs,
one-shot terminal payouts and totals with a separate arithmetic ledger. The
declared private terminal oracle is shared; the separate scientific and physical
assessments remain mandatory. Any full evidence gap masks all subordinate
qualification flags. An actual accepted/archived native execution is still
required before claiming qualified training returns.

Neither a passing numerical probe nor these software tests qualifies the fresh
full-room execution. That requires actual pickup, transport, weighing,
intervention, a fresh accepted process, physical archive, two distinct epochs in
each native world, selected reset isolation and an independent final assessment.
No learned robot policy, calibrated material, arbitrary layout, coupled
deformable handling or improved LLM result is claimed by this interface.
