# Development observatory

The read-only observatory brings actual recorded decisions, the local CPU
contact diagnostic and an earlier native room into one screen. These remain
**separate executions**. A biology decision is never attributed to the room's
robot, and the four-step contact probe is not presented as a qualified full lab.

The default catalog selects software165, the terminal structured CFPS133/134
campaign, and CPU132's public-notify case. Refresh rereads their actual JSON
records. Empty records remain pending; supported scientific recommendation,
execution integrity and physical qualification are displayed separately. The
iteration plot uses measured maximum position updates; its neighbouring table
uses frozen-state force residuals with their stated interpretation.

Public receipts contain only the displayed projection, bind the original input
digests, and have their **own** SHA256. They never return arbitrary catalog-file
bytes. Stale requests fail with409. Integrity/qualification flags require the
review's input hashes to bind the displayed records; stale bindings remain
unresolved. Evaluator reports supply only selected summary flags and hashes;
their private payloads have no public receipt route. The service accepts no experiment
commands and starts no model, GPU or instrument work. The native-room controls
belong to the separately owned read-only8803 observer.

To start a fresh observer, first check the desired port and existing owner.
Launch `scripts/serve_development_observatory_v1.py --output
reports/FRESH-OBSERVER --port 8806` through the project's owned-command helper.
Its selected assets, modules and optional catalog are copied/hashed at startup;
changed source bytes refuse subsequent requests. Keep an active generation's
sources immutable. The server binds loopback.

A new report selection does not require a new renderer. Supply `--catalog
configs/MY-OBSERVATORY.json` with this structure and all six existing aliases:

```json
{
  "schema_version": "development-observatory-catalog-1",
  "records": {
    "software": "reports/software-qualification-165/qualification.json",
    "biology": "reports/cfps-structured-agent-001/agent.json",
    "biology_review": "reports/cfps-structured-agent-review-001/qualification.json",
    "physics": "reports/native-contact-stationarity-cpu-001/qualification.json",
    "physics_case": "reports/native-contact-stationarity-cpu-001/public_notify/qualification.json",
    "physics_review": "reports/native-contact-stationarity-cpu-independent-review-002/review.json"
  }
}
```

The selected records must retain the expected field/unit semantics. A new
measurement or task domain needs its own adapter and qualification; changing a
catalog does not supply either. New catalogs cannot enable evaluator receipts.
