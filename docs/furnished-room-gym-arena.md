# Furnished laboratory Gym and Arena interface

Updated 23 October 2026. The user explicitly approved NVIDIA's Omniverse EULA
for this installed runtime. `reports/arena-runtime-import-002/approval.json`
records that reply; its import-only probe successfully imported the actual
upstream runner and bridge with CUDA hidden and no simulation app requested.
The historical approval rejection in `arena-runtime-import-001` remains unchanged.

The first physical attempt `native-room-arena-runner-001` received signal 15
during initial VectorEnv reset at 18,472 shared native steps. Owned cleanup is
confirmed; no complete episode/runner qualification is inferred. The issuer of
the signal is unknown. Its original records and separate
`arena-interruption-review-001` remain retained.

Four-room/two-epoch attempt `native-room-arena-runner-002` also received signal 15,
during the second physical episodes at 183,145 steps. Exact workers exited with
owned cleanup confirmed in `arena-interruption-review-002`. Three valid archives
and one intentional unscored control from the first epoch remain partial evidence;
the full eight-episode runner is unqualified. Its original owner 016 is retained.

**Completed qualification:** attempt `native-room-arena-runner-003` finished
**273,864 shared physics steps** across four furnished rooms and two epochs each.
The actual upstream runner entered and returned. Its independent native/delivery
audit passed **412 checks**: **seven valid archives, zero invalid conclusions and
one deliberate budget-exhausted, unscored control**. All eight episodes are terminal;
the four own-world resets and original policy/native-command correspondence are
preserved. This is a public-sensor reference policy, not an LLM or learned policy.

Read-only reassessment `arena-runner-review-003` passed eleven additional checks:
current sources match, the original evidence is unchanged, owned/native exits are
zero, and the old supervisor, coordinator and worker were absent at host inspection.
The retained interrupted attempts above remain unsuccessful.

[Open the completed room/material replay](http://127.0.0.1:8788/room.html?bundle=native-room-arena-observer-001).
Its current-viewer correspondence assessment passed **229 checks**. Select
**Robot & recovery** for 1013 actual pose samples per room, or **Inside material**
for the original six applied mesh/actuator states per job and matching native
images. Header and selected-room counts distinguish completed operations, invalid
science and unscored episodes. A sibling's unscored control no longer labels a
fully valid selected room as incomplete. This is recorded evidence, not live control.

The current integration is an external process bridge for upstream
`rollout_policy`, `PolicyBase` and metric schemas. It does not register the mobile
scene inside `IsaacLabArenaManagerBasedRLEnv` or its action manager, train motor
control, establish throughput, or demonstrate an LLM policy.

## Durable policy selections

Physical attempt 003 ran under supervised owner 030 after exact MPM diagnostic
owner 029. Its recorded dependency identity, ordinary GPU lease and frozen sources
were enforced. It has now completed and stopped cleanly, as recorded above.


The policy now atomically checkpoints `policy.json` after construction, every
reset notification and every action selection, before returning an action for
delivery. A stopped rollout retains its last selected commands. The record
explicitly states that selection does not establish delivery; the independent
Arena audit still compares every selection with native client journals and
separately evaluated terminal episodes. No successful action or episode is
inserted after interruption.

Two actual software tests verified interruption before delivery and protection
against caller mutation of already recorded commands. An actual upstream runner
probe with two software clients and two epochs passed ten correspondence checks
at `reports/arena-policy-trace-001`. CUDA was hidden and no simulation app was
requested. Its four software episodes are not physical room qualification.
Full source-bound software qualification 120 passed 582 tests, zero failures,
errors or skips, launched with declared CPU affinity 16–31. The subsequent complete
furnished-room bridge qualification is the 412-check physical result above; the
earlier software probe remains separate.

## Public environment contract

`labenv/room_gym.py` provides `NativeRoomEnv(client, ports)` and
`ConcurrentRoomBatch(environments, episodes_per_world)`. Layout geometry and
physical cases are frozen by the owning native session before clients attach.
Only public port names, device commands and released observations enter this
adapter. A Gym seed does not reauthor the physical experiment.

The serialized action contract includes its version, sorted port names and
stationary command table. Port order in JSON does not change action meanings.
Every active room can select every listed command; there is no state-dependent
mask or recovery substitution:

- Fresh weighing, support inspection, absolute support withdrawal and acceptance.
- Compression at 5%, 8% or 25% strain, including the unsupported request.
- Specimen transfer to every declared port, including inappropriate destinations.

Observations contain measured mass/support force/assay energy, presence/freshness
flags, numerical-domain status, episode/command budget, last operation result,
released sample location and custody. Hidden masses and scientific scores are
excluded. The vector interface adds an `active` flag; exhausted rooms receive no
further device commands.

## Episode scheduling and training data

The batch is a Gymnasium `VectorEnv` with declared `SAME_STEP` autoreset semantics,
batched action/observation spaces and per-world info masks. Policy steps have a
barrier, but each room's client performs its actual reset inside its own worker
as soon as that room terminates. A software scheduling test blocks one room's
command until its sibling reset finishes; this is not a native isolation result.

Returned observations after a reset belong to the new episode. Gym's
`final_obs`, `_final_obs` and `final_info` retain the previous episode's actual
terminal observation and independent evaluation, so learners need not mistake a
new episode for a terminal state. Native pre-action failures remain unscored
terminal records; no synthetic command or successful episode is inserted.
Nullable info values retain their original meaning: an unscored `None` following
another room's boolean scientific outcome is not cast into `False` or a numeric
placeholder. Operational completion, invalid science and unscored outcomes stay
separate in both the info interface and metrics.

The runner's total episode limit must equal the preprovisioned room capacity.
Invalid syntax is rejected for the whole action batch before any room changes.
Premature acceptance and unsupported scientific requests are valid syntax and
reach the native device unchanged. Closing adapters does not stop the shared
simulator; the owning session manages GPU lifetime and early-stop cleanup.

## Reproduce the Arena qualification

`integrations/arena/furnished_room.py` connects the public batch to the upstream
policy/metric interfaces. `scripts/qualify_room_arena_runner.py` is prepared to
run four furnished rooms and two epochs through the actual upstream runner, with
seven valid archives and one deliberately unscored refusal control as acceptance
targets. Attempt 003 met those targets; a new run must independently qualify them.

After the current GPU queue has cleared, reproduce with a fresh output on this
explicitly approved host:

```bash
env OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y \
  vendor/IsaacLab-Arena/.venv/bin/python scripts/qualify_room_arena_runner.py \
  --bundle reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/worlds.json \
  --require-episode-qualification reports/native-room-episodes-001 \
  --profile reset --episodes-per-world 2 --command-budget 12 \
  --output reports/native-room-arena-runner-004
```

The launcher does not set license-acceptance variables. It checks exact dependency
ownership, current physical qualification and source bytes before taking the GPU
lease. It records the actual upstream function entry/return, source snapshots,
policy/reset calls, native client journals and separate operational/scientific
metrics. The room auditor independently checks custody, contacts, instrument jobs,
freshness, own-layout resets and scientific scoring. A separate delivery audit
checks commands, public observations, policy notifications and terminal metrics.

The resolved approval/import record is
`reports/arena-runtime-import-002/qualification.json`. Readiness now selects
completed attempt 003 and passes the bounded external furnished-room runner gate.
Full native Arena manager/action-manager registration remains a separate open
extension in the overall tracker. No throughput advantage, general robot policy
or empirical material fidelity follows from this reference-policy result.
