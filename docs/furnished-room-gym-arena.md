# Furnished laboratory Gym and Arena interface

Updated 22 October 2026. The user explicitly approved NVIDIA's Omniverse EULA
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

The current integration is an external process bridge for upstream
`rollout_policy`, `PolicyBase` and metric schemas. It does not register the mobile
scene inside `IsaacLabArenaManagerBasedRLEnv` or its action manager, train motor
control, establish throughput, or demonstrate an LLM policy.

## Durable policy selections

Fresh physical attempt `native-room-arena-runner-003` is queued under supervised
owner 030 after exact MPM diagnostic owner 029. The dependency owner and its
post-exec command/start identity were checked against the OS. It has not yet
executed physical episodes or qualified the full runner. Its ordinary GPU lease,
source guards and native parent-death cleanup remain in force.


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
errors or skips, launched with declared CPU affinity 16–31. The complete native
furnished-room runner remains open after the retained interrupted attempts.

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

## Prepared Arena qualification

`integrations/arena/furnished_room.py` connects the public batch to the upstream
policy/metric interfaces. `scripts/qualify_room_arena_runner.py` is prepared to
run four furnished rooms and two epochs through the actual upstream runner, with
seven valid archives and one deliberately unscored refusal control as acceptance
targets. Those targets are not results.

The command used on this explicitly approved host was:

```bash
env OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y \
  vendor/IsaacLab-Arena/.venv/bin/python scripts/qualify_room_arena_runner.py \
  --bundle reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/worlds.json \
  --require-episode-qualification reports/native-room-episodes-001 \
  --after-owner-record reports/development-owned-qualification-015/launch.json \
  --profile reset --episodes-per-world 2 --command-budget 12 \
  --output reports/native-room-arena-runner-002
```

The launcher does not set license-acceptance variables. It checks exact dependency
ownership, current physical qualification and source bytes before taking the GPU
lease. It records the actual upstream function entry/return, source snapshots,
policy/reset calls, native client journals and separate operational/scientific
metrics. The room auditor independently checks custody, contacts, instrument jobs,
freshness, own-layout resets and scientific scoring. A separate delivery audit
checks commands, public observations, policy notifications and terminal metrics.

The resolved approval/import record is
`reports/arena-runtime-import-002/qualification.json`. Readiness keeps complete
furnished-room runner qualification pending until its physical audit passes. Full native Arena manager/action-manager
registration remains a separate open extension in the overall tracker.
