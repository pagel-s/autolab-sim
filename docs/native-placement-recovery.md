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

`native-placement-visual-001` started after verifying the reference mobile qualification.
No model-selected regrasp, useful visual diagnosis or successful visual recovery
is claimed yet. The new audit separates input provenance, exact selected actions,
scientific validity, actual recovered loading and initial action selectivity.
Comparative visual benefit remains a separate unproven question.

The [native lab wall](http://127.0.0.1:8788/?view=nativeLabs) shows actual initial
loading views, current simulator frames, measured repositioning, per-world
termination and independent audit bindings. Reference camera capture is not
labelled model input. These human evaluator routes are not agent tools.
