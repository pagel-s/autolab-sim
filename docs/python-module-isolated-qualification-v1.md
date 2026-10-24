# Complete software qualification with module isolation

`scripts/qualify_software_isolated_modules_v1.py --output reports/software-qualification-172`
is a new execution architecture. It does not modify `qualify_software.py` or claim
that either installed or isolated long-lived Python runtime is repaired.

The production supervisor freezes the original `source_manifest` membership and
bytes. Its owned coordinator imports no tests and executes every current
`tests/test_*.py` file in exact sorted order, once, in a fresh owned Python
process. Each process loads only its exact selected module through the normal
unittest loader. There are no retries, exclusions, test replacements, monkeypatches
or automatic timeout termination. Existing explicit interruption/exception
cleanup remains owned-process hygiene and cannot qualify an interrupted run.

Each module retains its process generation, exact discovered IDs, flushed
test-start/finish events, full unittest output, fatal stdout/stderr, final result
when available, and owned exit/signal receipt. The first nonzero, signal,
interruption, source change, missing result, skip or incomplete ID sequence stops
the campaign before another module. A crashed module has an unknown aggregate
test count; completed counts and all partial evidence remain separately visible.
Entry interpreter bytes/version and selected runtime environment must match the
admission in every fresh worker. Artifact hashes bind each completed or partial
module's retained logs and receipts. A second invocation of an already started
module is refused without overwriting its original evidence.

Only complete module coverage, unique actual IDs/counts, zero failures/errors/
skips, exact source bytes and membership before/after, and all original1311 IDs
may pass. The baseline is the complete failed170 log, SHA
`7331728fe93b24c9695e4acd5d9340336e6531a10f02988e9498d28b9c9abc35`.
Its234 modules and1311 IDs are unique, including the failed process-exit test.
Inline test output does not remove six IDs from the baseline. Added tests count
in addition to that inventory; an omitted ID cannot be replaced by a new one.

The top-level `status`, `test_count`, `source_sha256`,
`sources_unchanged_during_run` and clean owned `supervision` remain available.
`qualification_mode` explicitly identifies `fresh_process_per_test_module_v1`;
module inventory, actual worker counts, partial counts and ID coverage expose the
new scope. A passing result qualifies this process architecture for the exact
sources and runtime. It is not a long-lived runtime stability or causal repair
claim, nor scientific or physical qualification.

Focused tests use the same coordinator and worker entry with temporary toy
modules under an explicit fixture scope. They exercise real fresh processes,
failure/signals, skips, changed sources, omitted membership and ID tampering.
Fixture results always have `production_full_suite_qualified=false` and never
recursively execute the production suite.
