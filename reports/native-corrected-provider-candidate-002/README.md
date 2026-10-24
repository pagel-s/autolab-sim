# Candidate 002: operational proof corrections

This is a reports-only source candidate for future software gate 175. It has not
started a numerical worker, raw assessor, coordinator, simulator, or model job.
The seven Python sources are held pending root's independent review.

Candidate 001 and its 29-fixture record remain unchanged. The independent review
at `../native-corrected-provider-independent-review-001/review.json` identified
two promotion blockers. This version addresses those operational proof issues:

- `clean_owned_child` verifies the actual completed child and its parent identity.
  It does not claim that the still-running coordinator has exited.
  `clean_terminal` separately requires the actual outer Popen return code.
- A monitor thread retains the directly owned outer supervisor's raw PID,
  generation, parent, command, cwd, executable, selected CPU environment, and maps.
  After actual Popen completion it retains the original generation's inactivity
  and actual return code. Publication requires exact launch, live, postterminal,
  and observation-error artifact bindings. A missing capture fails publication;
  the original process remains tracked until terminal and is never retried.

Host capture, file hashing, and proof validation run outside the native control
callback. `poll()` only checks process/thread completion and returns the retained
monitor result. No timeout, termination, or retry API was added. Shared explicit
parent/user interruption and exception cleanup policies remain those of the
unchanged owned-command supervisor, and interrupted jobs cannot publish.

`preflight-final.json` records 38 passing pure fixtures, seven AST parses, exact
source hashes, and the retained diff. The new fixtures cover interrupted children,
unfinished/nonzero/signalled outer exit, missing/foreign live generation, absent
or premature terminal proof, continued-live state, and the monitor's success and
failure paths using fake Popen/readbacks. They do not create candidate processes
or observe a real SDK worker. The initial 38-fixture attempt failed because an
inherited fake interruption record omitted parent identity; that failure is kept
in `preflight-001.json` and `fixture-preflight-001.log`. The fixture was completed
without weakening the interruption rule.

The contract, numerical worker, and room adapter are byte-identical to candidate
001. The fixed 128/192 profile, 720 substeps, independent raw physics arithmetic,
144 model comparison, exact clocks, acceptance gates, posthoc V5 provenance, and
public/private boundaries are unchanged. Raw-assessor exceptions retain their
owned stderr and original raw inputs; a successful publication still requires a
complete independent result and closed ownership envelope.

Actual NativePort/body/sensor/filter readbacks, new native-core injection, the
solid scene, and an actual fresh instrument episode still require separate source
and execution qualification. Saved-frame presentation remains an explicit 512x
display of a fresh completed CPU job, with no two-way PhysX/Newton coupling.
Neither this candidate nor its fixtures establish empirical material accuracy,
BEAR crush energy, GPU support, a complete native room, or production promotion.
