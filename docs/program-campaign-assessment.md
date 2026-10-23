# Full rehearsal-campaign assessment

The terminal assessment in `labenv/program_campaign_audit.py` joins actual model
authorship/tool use, fresh physical rehearsals, record inspection, revisions and
separate final evaluation. It is implemented and tested; **a complete actual
campaign has not yet passed it**.

`program-evidence-watch-001`, owned supervisor 041, is a read-only CPU process
watching the exact supervisor generation of campaign 039 through a pidfd. It
does not call the model, control devices, restart workers or insert a recovery.
It captures changing completed inference prefixes with the existing independent
reviewer. Failed captures remain under its own `captures/` and `capture-owners/`.
Only passing copied prefixes are published, after a second reconstruction, as
`program-rehearsal-prefix-program-evidence-watch-001-*` for the operator view.
Its first capture passed 142 request-prefix checks, with two actual calls and
zero completed rehearsals. This repeats the request evidence; it is not a new
physical experiment or independent sample of agent performance.

After the actual campaign supervisor exits, the watcher requires a captured
finalized agent prefix and a completed unsignalled owned coordinator exit. It
independently checks:

- Original source/input hashes and manifests against the captured live prefix.
- Exact final agent, model wire calls and final program, with no extra model call
  after finalization or substituted graph.
- All and only requested rehearsals and one separate final execution, using the
  matching frozen cases and actual native case readbacks.
- Recomputed native custody, contact, device/job, observation and program-branch
  evidence for every world in every phase.
- Separate valid, invalid and unscored counts, shared physics steps and model
  inference/token costs. Four worlds do not become four independent model agents.

A changed program is not proof of a correct diagnosis. Reading a record before
submitting a revision establishes an observed ordering, not causal influence or
useful reasoning. Four valid final results can qualify that transfer; they do not
establish comparative rehearsal benefit. That requires a separate controlled
evaluation. Both `comparative_rehearsal_benefit_established` and
`mechanistic_diagnosis_qualified` remain false in this assessment.

Software qualification 147 passed **763 tests**, including eight new tests for
cross-phase graph/world/count mismatches, missing finalization, unscored outcomes,
invalid-but-physically-complete results and rejection of the actual request-only
prefix as whole-campaign evidence. Fixture phase linking does not execute physics.

Inspect `reports/program-evidence-watch-001/watch.json` for current observations,
and its eventual `qualification.json` for terminal results. All reported process
and phase states are point-in-time evidence. The parent campaign and native
workers continue independently; a watcher error does not stop them.

To start another evidence watcher while its exact campaign is live, use fresh
directories and the owned wrapper:

```bash
vendor/IsaacLab/.venv/bin/python scripts/run_owned_command.py \
  --output reports/my-campaign-watcher-owner/command -- \
  vendor/IsaacLab/.venv/bin/python scripts/watch_program_rehearsal_evidence.py \
  --campaign reports/program-rehearsal-campaign-001 \
  --owner reports/development-owned-qualification-039 \
  --output reports/my-campaign-evidence-watcher
```

Do not start another watcher for routine status checks. Read the existing files
or the [control room](http://127.0.0.1:8797/). Keep all source bytes captured by
the watcher unchanged until its terminal review finishes.
