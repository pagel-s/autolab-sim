# Optional public protocol inspection

The `evidence-ledger-3` authoring interface adds an agent-selectable
`inspect_draft` tool. It checks an unexecuted command prefix against public
operational contracts. It is not a physical rehearsal, proof of safe motion,
measurement validation or a replacement execution policy.

The public task explicitly declares the balance port from the initial delivery
route. Compression/archive ports, connectivity, target strain and instrument
strain bounds already come from public capabilities. No poses, true masses,
support-height cases, evaluator scores or other laboratories enter the checker.
Ports and routes can vary with the configured environment.

The tool reports:

- Missing station/route preconditions and unsupported operation syntax or strain.
- Whether current mass and assay observations are scheduled before acceptance.
- Whether a planned assay matches the requested strain.
- Commands scheduled after terminal acceptance.
- Unresolved freshness when absolute support withdrawal might move the fixture
  or merely observe its already-parked state.

Freshness is conditional rather than guessed. An earlier mass or assay may become
stale after support movement; a no-effect command preserves it. Without execution
the tool cannot select that branch. A current or fresh reading may still be biased.
Its `scientific_validity` and `physical_feasibility` stay `not_assessed`.

State transitions are conditional on the planned operation succeeding. Robot
reachability, contacts, deposition, stability, instrument loading and dynamic
refusals require real execution. A report with no definite contract conflict is
therefore not a certificate that the experiment will complete or be trustworthy.

## Tool and audit semantics

The author chooses `{"tool":"inspect_draft"}` through the same unmasked menu.
It consumes one authoring decision, appends no device command and spends no
physical-rehearsal credit. The exact response is saved on that decision and
appears in the next prompt. The last requested report remains explicitly labelled
as such; it is not automatically refreshed after additional commands. Its
`commands_checked` count and complete per-command records identify the inspected
prefix.

The tool does not provide recommended commands, insert transfers/reweighs,
delete invalid operations or force itself to be called. Every original device
choice remains available, including premature acceptance and unsupported strain.
Skipping the tool or exhausting the decision budget remains possible.

The independent authorship audit rebuilds each requested report from the exact
prefix, then checks the subsequent full model prompts and wire identities.
Changing the inspected prefix, returned report or chosen commands fails the
assessment. Software tests cover uncertainty, custom port names, stale results,
wrong strain/routes, invalid syntax and uncorrected unsafe choices.

## Integrate and qualify

Use `--public-presentation evidence-ledger-3` with either the inference-only
`scripts/probe_room_decision_workspace.py` or full physical
`scripts/run_room_tool_campaign.py`. Older presentation versions retain their
original menus; the full campaign's default remains `structured-json-1`.

The actual local 14B probe at `reports/room-decision-workspace-002` completed with
26 calls. It selected `inspect_draft` on the empty prefix and later chose physical
rehearsal. Its final draft still lacks fresh reweighing and compression transfer.
The independent `room-decision-workspace-audit-003` passed 95 checks. Tool use is
verified; useful planning, physical revision and scientific success are not.

The exact version-3 full-room campaign at
`reports/native-room-plan-campaign-tools-002` physically rehearsed the flawed draft:
four unscored episodes with 165 execution checks. Revision then exhausted its
32 decisions (27 record inspections, four commands and one draft inspection).
No final execution ran. Fresh Arena validation is running after its owners exited.
SDK approval has been received and upstream import passed. Queue integrity does
not establish physical execution or rehearsal benefit.
