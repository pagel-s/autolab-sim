# Derived audit packaging repair

The first Gym audit passed 97 checks but recomputed the base result after writing
the base auditor snapshots, so its returned dependency map omitted those source
copies. The readiness gate correctly rejected the incomplete binding.

`gym-audit-attempt-001.json` preserves that report. The repaired wrapper retains
the base writer's returned provenance and re-audits the same closed physical
evidence: 97 checks passed, three valid/one deliberately unscored outcomes, with
all twelve base auditor snapshots bound. No physics, model choice or acceptance
tolerance was changed or rerun. A regression test now exercises this packaging
against a temporary copy of the actual completed Gym run.
