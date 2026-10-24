# Strict outer-owner closure for the structured CFPS actor

This addendum introduces a separate CPU-only composition layer. The original
[structured actor](cfps-structured-agent-v1.md), scientific audit and token
assessment remain unchanged. A fresh independent replay can establish recorded
execution integrity; the new wrapper additionally binds actual preterminal
host observations to exact terminal actor and token-worker generations.

Use `campaign_command()` and `supervisor_command()` from
`labenv.cfps_structured_terminal_v1` when launching a fresh actual validation.
The canonical child includes every configured context, budget, cost and output
limit explicitly. Its supervisor uses `run_owned_command.py --output
OWNER/command --cwd ROOT -- ...`. An equivalent-looking command with aliases,
missing/duplicate flags, another service or workspace fails exact binding.

Start the reviewer while the actual actor is live, with fresh output:

```bash
vendor/IsaacLab/.venv/bin/python scripts/review_cfps_structured_terminal_v1.py \
  --campaign reports/MY-ACTUAL-STRUCTURED-CFPS \
  --owner-record reports/MY-ACTUAL-OWNER/launch.json \
  --after-owner-record reports/MY-ACTUAL-OWNER/launch.json \
  --output reports/MY-FRESH-TERMINAL-REVIEW
```

The optional wait target must be the same exact owner record. The reviewer
captures supervisor and actor through real `/proc` stat/start/argv/cwd reads,
then waits through the existing pidfd dependency helper. A CPU observer also
captures the source-token worker when it starts, including its PPID relationship
to the actor. It never interrupts a process, acquires a GPU lease, calls a model
or changes a service. Failure to observe an actual live generation fails closed.

For a review launched only after exit, omit the wait option and provide the
previous genuine observations at `OWNER/preterminal-live-generations.json` and
`OWNER/token-preterminal-live-generation.json`. These are not fabricated from
terminal PIDs. The reviewer copies its actual observations into its own output;
it does not rewrite the owner's existing receipts.

Final assessment checks exact raw observation/snapshot bindings; positive start
ticks and actor/token PPIDs; canonical commands, service and configuration;
clean return0/stopped lifetimes with no interrupt or termination signal; temporal
bounds; and that the recorded generations are no longer active. It freshly
recomputes the complete source/wire/token/scientific assessment, compares the
original saved assessment, and rehashes current and retained admitted sources
and inputs. The wrapper itself must be in the original actor source admission.

Any ownership/currentness failure masks nested qualification flags. The original
evidence and scientific outcome remain visible: abstention or unresolved
completion can pass execution integrity but earns no recommendation, scientific
reasoning, empirical calibration or agent-benefit claim. Host observation and
token consistency are not cryptographic authentication of model generation.
No actual model campaign is performed by the authored CPU receipt tests.
