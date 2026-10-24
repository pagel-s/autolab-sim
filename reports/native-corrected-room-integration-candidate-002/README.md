# Room candidate 002: configuration corrections

This new reports-only candidate fixes the two startup blockers recorded in
`../native-corrected-room-integration-independent-review-001/review.json`.
Candidate 001, its five source files and its 24-fixture record remain unchanged.
No application source was promoted or edited, and no native scene, SDK, fresh CPU
job, model or physical episode was executed.

Only configuration and fixture source differ from candidate 001:

- Configuration explicitly sets the new room's physics timestep to **1/120 s**
  and decimation to **8**, after the immutable base configurer sets its legacy
  1/240 s value. The fixture extracts and executes the actual base configurer's
  assignments with fake configuration classes, then checks the final composed
  settings. It does not import or construct an SDK scene.
- The runner must provide an existing, repository-confined room report directory.
  The CPU jobs queue receives its distinct, fresh `cpu-jobs` child as a canonical
  `reports/...` relative path. Absolute or relative room input paths normalize to
  the same result. Existing/dangling-symlink jobs namespaces and outside/missing
  room directories are refused. The helper creates or overwrites no directory.

**The room timestep differs from the legacy controller's physical execution.**
Tick-based motion durations, feedback behavior and real contacts must receive new
physical qualification; no old controller or furnished-room success is inherited.
The immutable CPU solver method, its 1/7680 s timestep, 720-step path, material and
contact parameters, numerical gates and 512x saved-frame display contract remain
unchanged. Core, actual Port and stored-elastic domain source are byte-identical
to candidate 001.

`preflight-final.json` records 28 passing pure fixtures, five AST parses, exact
held source/provider002 hashes, the two changed files and original source checks.
`changes-from-001.diff` retains the complete change. The new four fixtures cover
actual base-configurer composition, existing room output with a fresh child,
out-of-root/missing/root-only output and a dangling jobs symlink. These fixtures
establish no actual SDK or physical behavior.

All actual admission prerequisites from candidate 001 remain: a separately owned
zero-step native geometry/property/SDK readback qualification before assembling
the profile; source gate 175 covering new production paths; actual cloned-world
axes/COM/principal axes, scale and pad/CPU-frame alignment; native contacts and
filters; a fresh independently assessed CPU job; actual 720 saved-frame
readbacks; and independent complete room/reset/neighbor qualification. Analytic
box fixtures are never labelled actual PhysX geometry. The rigid native coupon,
zero-gravity CPU instrument and noncolliding preview remain separate models,
with no two-way coupling or empirical/full-room qualification claim.
