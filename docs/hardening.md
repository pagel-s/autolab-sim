# Benchmark hardening pass

This pass addresses incorrect reuse of measurements and evidence, terminal backend failures, and bounded agent data access. It does not change the robot geometry, force thresholds or motion controllers.

## Changes

- Probe contact loss clears both acquisitions and requires repositioning. New contact attempts clear the acquisition pair; a new dark reading invalidates the earlier illuminated reading. Results cannot be released using a stale pair.
- Exceptions from probe positioning/contact operations terminate the campaign and are recorded in evaluator-only `backend_errors`. The public response exposes a generic failure and `finished=true`. Invalid agent requests remain ordinary rejected actions.
- The contract matrix requires a new report from every subprocess, imposes a 300-second timeout, and records a non-passing aggregate state before starting. A failed or missing result cannot silently reuse earlier success. Previous reports are preserved if no replacement is produced.
- Measurement storage deduplicates identical payloads. Defaults cap retained serialized data at 64 MiB across 128 results, with 8 KiB metadata summaries. Invalid data and oversized metadata fail before allocating a handle. Page limits and mutation isolation remain enforced.
- Material experiment and candidate budgets require integers; booleans and fractional counts are rejected before loading sources.
- Biology screenshots are now separated by seed and configuration, preventing alternate evaluations from overwriting earlier image evidence.

## Verification

49 software tests pass, including controlled backend failures, contact loss between acquisitions, stale-report prevention, repeat-read storage, storage exhaustion and non-finite inputs. All 14 fixed contract cases pass with the updated runner and acquisition rules. Controlled backend tests validate the new state transitions; they are not new physical probe experiments. Existing physical probe evidence remains applicable to the unchanged mechanics.

The alternate biology physical evaluation uses seed 907 with ORI/AB/DH5 and the extended reader outage. Its report is `reports/campaigns/biology-907-biology.evaluation.environment-physics.json`; the run passed with zero unintended contacts, one recovered placement rejection and two wait actions. All 237 formulations were ranked correctly, normalization and uncertainty RMSE were zero, and both repeat requests were identified without false requests. New screenshots are in `reports/campaign-physics/biology-907-biology.evaluation.environment/`.

This remains a reproducible baseline suite, not proof of LLM performance or arbitrary-layout robustness. Scientific-agent tool wiring and comparative evaluation remain open.
