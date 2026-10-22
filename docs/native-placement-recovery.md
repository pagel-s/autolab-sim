# Physical loading recovery and native visual control

The public protocol-2 action `recenter_on_balance` requests a real robot regrasp.
It opens the gripper, approaches the observed specimen, closes with bilateral
contact, lifts, moves to the qualified loading position, releases and verifies
the deposit. The skill uses exact simulator pose and IK, as do the existing
reference manipulation skills. It does not write a corrected specimen pose.

The action does not lower the separate fixture support or acquire measurements.
Starting recovery invalidates previous mass and assay observations. The legacy
public `support_revision` field now also advances for this loading intervention.
A refused recovery does not invalidate measurements without physical action.
Old measurements remain visible as history, with freshness reported separately.

The capture volume is bounded to 40 mm horizontally and 8 mm vertically from the
loading position. The robot must be within 15 mm of its measurement dock with
yaw error at most 0.03 radians. These are engineering limits, not calibrated
hardware specifications. More general grasping and recovery remain open.

## Physical cases and evidence

`native-placement-cases-1` freezes one private X loading offset per world in
0–24 mm. Balance fixtures initialize that condition at episode startup. In the
full workflow, the robot physically deposits at the perturbed target. A deposit
outside the original tolerance is recorded as unverified; the tolerance is not
relaxed and the operation is not falsely labelled a successful handoff.

The four development cases cross clear/21 mm overhanging placement with supplied
direct/regrasp procedures. Every commanded operation consumes budget. The direct
overhang control repeats refused acceptance until truncation; this is an explicit
bad reference procedure, not a model or an automatic recovery.

- `native-placement-fixture-001`: **88 checks passed**, three valid outcomes and
  one deliberate unscored overhang control. Both physical regrasp cases recorded
  bilateral finger contact and about 100 mm specimen lift. The unrecovered
  overhang produced a stable 2.509 g reading for the authored 8 g specimen and
  failed the instrument loading precondition. Regrasp followed by separate
  support withdrawal and fresh acquisition produced valid 8.000 g readings.
  Four worlds executed 13,728 shared physics steps; monitored workstation-contact
  peaks were zero. This is a balance/robot fixture qualification.
- `native-placement-mobile-001`: SDK process exited with signal 11 before
  readiness or live physical observations. The failed launch is retained.
- `native-placement-mobile-002`: full preparation → measurement → archive
  qualification passed **92 independent checks**, with three valid archived
  outcomes and one deliberately unscored overhang control. Four worlds executed
  **67,616 shared physics steps**, with zero monitored workstation contacts.
  Both supplied regrasp cases completed physical contact, lift, release, fresh
  measurement and archive handoff. These are supplied reference procedures,
  not model-selected recovery or evidence of visual benefit.

```bash
vendor/IsaacLab/.venv/bin/python scripts/qualify_native_placement.py \
  --stage balance --output reports/native-placement-fixture-my-run
vendor/IsaacLab/.venv/bin/python scripts/qualify_native_placement.py \
  --stage workflow --output reports/native-placement-mobile-my-run
vendor/IsaacLab/.venv/bin/python scripts/audit_native_session.py \
  reports/native-placement-mobile-my-run
```

## Gym action interface

`NativeScientificEnv(client, recovery=True)` exposes ten stationary actions.
IDs 0–8 retain their original meanings; ID 9 requests the physical regrasp.
The default remains the compatible nine-action space. There is no validity mask
or automatic intervention; stale measurement masks still come from the public
instrument state. This is a high-level scientific-skill interface using the same
privileged IK robot skills, not learned motor control.

```bash
vendor/IsaacLab/.venv/bin/python scripts/qualify_native_placement.py \
  --interface gym --stage balance --output reports/native-placement-gym-my-run
```

The Gym qualifier additionally records every encoded observation and action ID.
Its separate `gym-audit.json` compares all of them against the actual native
client journal, including post-intervention freshness. Mutation unit checks
reject a substituted action and a fabricated post-regrasp mass.
`native-placement-gym-fixture-001` completed **97 checks**, with three valid and
one deliberately unscored outcomes across 13,728 shared physics steps. Both
recovery cases delivered action IDs `[9, 2, 0, 3, 8]`; all recorded encodings match
the actual client observations. This qualifies the fixture/Gym bridge, not a full
mobile Arena manager task. An initial derived report omitted the base auditor
source bindings; readiness rejected it. That attempt is retained, and the repaired
report binds all source dependencies without rerunning or editing raw physics.

## Native Cosmos development

`NativePlacementVisualAgent` has all nine rotating command choices: the previous
eight, including unsafe loads and premature acceptance, plus physical regrasp.
There is no recovery mask, repair substitution or inference retry. The pinned
cached `nvidia/Cosmos3-Edge` checkpoint receives three actual own-world native
views. A public visual description and actual command selection are separately
costed calls. The description prompt no longer incorrectly demands a nonexistent
menu choice; decision requests still use explicit finite-choice syntax.

Exact sample positions and low-level deposit records are removed uniformly from
model input. Initial nonvisual observations therefore match across the paired
cases, apart from world identity and menu numbering. Raw API observations remain
in the evidence journal. Later measurements and device refusals remain available.
Private case offsets, true mass, source-case identities and evaluator labels are
not supplied to the model. No force measurement is inferred from image appearance.

The launcher requires the completed, hash-bound full mobile reference placement
qualification before starting physical/model work. One owner shares its inherited
GPU lease between SDK and cached model; inference is serialized through one local
service, with independent per-world contexts. At most two visual worlds are
currently provisioned. A 7 GiB free-memory preflight after SDK startup is an
engineering guard, not a throughput or peak-memory guarantee.

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_native_placement_visual.py \
  --stage workflow --require-qualification reports/native-placement-mobile-my-run \
  --output reports/native-placement-visual-my-run
vendor/IsaacLab/.venv/bin/python scripts/audit_native_placement_visual.py \
  reports/native-placement-visual-my-run
```

`native-placement-visual-001` completed with **206 integrity checks passed**.
Both experiments exhausted their twelve-command budgets and remain unscored;
neither reached archive. In the overhang world, Cosmos selected and physically
executed **three regrasp operations** but repeatedly inspected without withdrawing
support, acquiring the required observations and accepting. In the clear-loading
world it repeatedly weighed a still support-biased specimen. The robot capability
worked; scientifically useful model recovery did not qualify.

The run executed **61,408 shared physics steps**, with zero monitored workstation
contacts. Forty-eight actual model calls used 104,534 input and 9,422 output
tokens. Both model and SDK shutdowns were confirmed. The audit separately verifies
camera bytes, checkpoint identity, exact unmasked choices, public projection and
physical operation outcomes. Initial recovery-action selectivity was false.
No comparative visual benefit, reliable autonomy or successful experiment is claimed.

The [native lab wall](http://127.0.0.1:8788/?view=nativeLabs) shows actual initial
loading views, current simulator frames, measured repositioning, per-world
termination and independent audit bindings. Its scientific timeline links actual
support forces, intervention invalidations and subsequent acquisitions to recorded
physics steps and original events. Contact monitor coverage is explicitly bounded.
Reference camera capture is not
labelled model input. These human evaluator routes are not agent tools.
