# Explicit mixed-runtime CFPS validation

This is a small runtime contract around the **unchanged** structured actor,
source provider,337-command codec, native client, token entry and scientific
audit. It does not migrate any past choices or claim that the installed Python
crash has been repaired.

Software164 passed1191 tests under isolated CPython3.12.14 built with GCC, with
the existing CPU packages loaded through an explicit bootstrap. That qualifies
the recorded runtime/application check, not the newly added v2 wrapper or
arbitrary future configurations. V2 still needs its focused review and next
whole-source gate before an actual campaign.

| Role | Actual interpreter and contract |
| --- | --- |
| Actor and outer supervisor | Isolated `.cache/python-stability-001/install/bin/python3.12`; unchanged `run_cfps_structured_agent_v1.py` and scientific arguments |
| Independent reviewer | Same isolated interpreter; new `review_cfps_structured_terminal_v2.py` and explicit runtime profile |
| Token worker | **Existing installed Python**, exactly as the unchanged v1 actor really launches it; unchanged source-token review and native model service |

The legacy token interpreter remains a known stability risk. A failure is
retained and refuses qualification; no automatic alternate runtime, model
retry or scientific repair is introduced. This deliberately bounded mixed
configuration avoids copying the scientific workflow or weakening its audit.

## Prepare and launch

`prepare_cfps_runtime_profile_v2.py --output reports/FRESH-PROFILE.json` must run
under the qualified isolated interpreter with the explicit bootstrap environment.
It freezes actor/reviewer/token executable paths and hashes, bootstrap and
environment controls, the exact164 gate inputs and its own builder sources.
It never starts a model or GPU. Existing runtimes, packages, services and queued
jobs remain unchanged.

The launcher should use `labenv.cfps_runtime_binding_v2`:

```python
profile = prepare_profile()
child = campaign_command(campaign, service, profile,
                         configuration=configuration, max_output_tokens=512)
supervisor = supervisor_command(owner_record, child, profile)
review = review_command(campaign, owner_record, review_output, profile_path, profile)
child_environment = environment(profile)
```

Persist the profile before launching. The actual owner `launch.json` must include
`runtime_binding: {"path": ABSOLUTE_PROFILE_PATH, "sha256": PROFILE_SHA256}`
along with the exact job PID/start/command and campaign output. Pass the returned
environment to supervisor and reviewer processes. The environment helper scopes
changes to those children and their inherited token worker; it does not mutate
the launcher's environment or the already-running native model service.

All contexts, budgets and costs remain the existing explicit `TransferConfig`.
The model receives all111 identities, source observations and337 unfiltered
commands. The scientific design stays v1 because its objective, evidence units,
acquisition/reward rules and stopping boundaries have not changed.

## What v2 independently verifies

The actual host observations additionally read `/proc/PID/exe` and only the
declared environment controls, bound to the same raw start-tick/PPID frames.
Unrelated environment variables and credentials are never retained. Binary
hash, bootstrap bytes, exact profile, role-specific command and environment
changes fail closed. The reviewer also binds its own live runtime role; it does
not qualify its own terminal supervisor while still executing.

The strict v2 assessment verifies the isolated actor/supervisor and the real
installed token worker independently. It then invokes the unchanged v1 core
scientific/wire/token audit **on the original evidence**, including that audit's
unchanged legacy token-command check. It never rewrites receipts, monkeypatches
an old checker or replaces failed check flags. The immutable v1 **outer**
canonical command is intentionally not satisfied; `v1_outer_canonical_qualified`
stays false. The v2 outer result is a separate explicit contract.

Source/input currentness, full native token/schema evidence, clean owned
lifetimes, cached-read/refusal accounting and independent scientific arithmetic
remain required. Passing ownership can accompany abstention or unresolved
completion. It establishes no better scientific reasoning, causal harness
benefit, new reaction, physical laboratory acquisition or biological discovery.
