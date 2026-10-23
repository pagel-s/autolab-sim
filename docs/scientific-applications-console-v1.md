# Scientific applications console

This is the application-oriented, read-only entry screen for the hackathon
platform. Its implementation is `labenv/application_evidence_v1.py`, the versioned
catalog is `configs/frontier-applications-v1.json`, and its assets are
`viewer/applications-v1.*`. Qualification and browser results belong in reports;
this document does not itself certify the service or a scientific result.

The two active applications ask **which result is worth trusting before the next
experiment?** The materials campaign selects published crossed-barrel designs
under a physical-trial budget. The biology campaign acquires blinded published
recipe/lysate records under an acquisition budget. A third, phase-discrimination
application is explicitly marked researched and unimplemented.

The application selection and scientific rationale are in
[frontier workflow selection](frontier-workflow-selection-2026-10-23.md). The
[overall tracker](expansion-status.md) owns development status.

## Open and inspect

The development service uses `http://127.0.0.1:8804/`. Select a scientific mission,
read its objective and failure mechanism, then inspect an actual decision. The
ledger presents the model's released explanation, selected action and tool
response separately. An intended action is never substituted for a different
actual choice. Use **Receipt** to inspect the original JSON bytes; each receipt
has the SHA256 of the displayed source snapshot. If a live report has advanced,
the old receipt request refuses and the viewer must refresh.

For materials, a trial table shows acquired mass, published absorbed energy and
their ratio. The embedded native room is a **separate engineering-reference
run**, with its own actual mass/support history and failed numerical assay.
Reference recovery is not attributed to the adaptive scientific model. This
separation remains visible even when both paths use the same types of devices.

For biology, the target table contains only released target observations from
the latest saved public projection. A just-completed tool response can be newer
than that table; it remains visible in the action ledger. Reported wells and
rejected/unreported wells are counted separately. Cached reads consume no new
source-acquisition credit and earn no independent-preparation credit. This
campaign creates no new reaction or empirical biological observation.

Assessment cards preserve separate flags for evidence integrity, scientific
recommendation, physical execution, numerical qualification and empirical
fidelity. They never infer general laboratory safety or process liveness from a
status string. Declared assessment input hashes are checked using the catalog's
explicit `root` or `folder` basis; the viewer never guesses between them.

## Start a fresh owned service

Check existing owner/runtime receipts first; do not launch a duplicate on an
occupied port. To reproduce the observer in a fresh output directory:

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_owned_command.py \
  --output reports/MY-APPLICATION-SERVICE-OWNER/command -- \
  vendor/IsaacLab/.venv/bin/python scripts/serve_application_evidence_v1.py \
  --output reports/MY-APPLICATION-SERVICE --port 8804
```

The server binds loopback, rejects untrusted Host headers, serves an explicit
report allowlist, and rejects all mutation methods. It starts no physics or
inference. Assets, catalog and imported owned sources are copied and hashed at
startup. Keep them unchanged throughout that service generation. Introduce a new
version and owned service when changing a live observer.

The server requires Python's standard library. Its native-room link requires the
separate observer on8803. Selecting an application does not start that observer
or launch a scientific campaign. New scientific workflows require a versioned
provider/task contract and qualification; adding a catalog card alone implements
neither a device nor a benchmark.

## Validate

`tests/test_application_evidence_v1.py` exercises actual temporary HTTP routes,
exact receipt bytes, stale digests, traversal/symlink containment, cache/new
acquisition accounting, rejected wells, missing conclusions and explicit
assessment path bases. Socket tests require host loopback access.

`scripts/qualify_application_evidence_v1.py` captures actual HTTP states, raw
source receipts and the actual service process generation. It independently
compares each displayed choice/explanation/response and acquired trial endpoint
to those captured bytes. Its presentation flag cannot qualify physics, scientific
success, agent benefit or empirical fidelity. Browser inspection must separately
check the room embed, mission switching, decision inspection and narrow layout.
