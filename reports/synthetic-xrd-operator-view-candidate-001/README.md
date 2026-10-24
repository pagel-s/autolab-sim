# Synthetic XRD operator view candidate

This candidate implements one interactive, public-evidence view of the **eight actual recorded scripted trajectories** from `synthetic-xrd-benchmark-validation-001`. Its source is ready for review. **No actual projection/export, server, HTTP request, browser run, acquisition, fit or model call has been executed for this candidate.** Existing8811/8812 sources/services are untouched.

The main view has four case tabs, nominal versus joint reference-and-broad-reacquisition result cards, explicit scan/time costs, a selectable full-resolution acquired spectrum, linear/log counts, exact-bin hover, and the recorded method timeline. Human-only post-episode truth/error is in a separate collapsed evaluator panel. Provenance is collapsed; the main view avoids private debug dumps. Every result fraction comes from the actual public `report_fraction` command, never truth±absolute error.

Both routes are labelled **SCRIPTED**. The results are four fixed synthetic TiO2 development cases, with idealized conditional-Poisson counts/costs/atomic model. There is no LLM benefit, empirical phase truth, uncertainty-coverage, discovery, optimal-policy, isolated-calibration-effect, held-out generalization, GPU or full-room claim. The joint route uses both a known reference and a new broad unknown scan; the intervention components are not separated. Nominal467ticks/1scan versus joint7267ticks/3scans is reconstructed from recorded receipts, not a cosmetic cost.

## Candidate source

- `sources/export_xrd_operator_candidate_v1.py`: fixed source read/projection/export. Hard-pins the independently reviewed original result receipt (`e11beb6d…`), reopens each exact public trace against that receipt, and checks actual command fractions/costs/scans against independent scalar results. It whitelists public scan arrays and method fields; post-episode evaluator values are an explicit separate projection. The original evaluator/private case records, latent means, true nuisance settings and seeds are never copied or served.
- `sources/xrd-operator-candidate-v1.{html,css,js}`: responsive operator view. It checks the exported data checksum, uses full counts and detector edges without downsampling, constructs DOM text safely, and resets selected scan on every case/method change. It draws no theoretical mean or new fitted curve.
- `sources/serve_xrd_operator_candidate_v1.py`: future read-only localhost server, restricted to the exact exported manifest aliases. It verifies bytes at startup and each request, refuses unknown/private/traversal/query/write routes and has no repository file API or proxy. This server has not been launched.
- `sources/test_xrd_operator_candidate_v1.py`:12 pure fixture/source tests of fraction provenance, complete bins/counts, hidden-field exclusion, cost timelines, source mutation/path confinement, and read-only manifest access. These do not qualify the actual export or browser.

## Next action after root review and explicit go

The exporter should run once under a fresh owned command, using the isolated stdlib interpreter and a fresh confined output directory. Example shape (not executed):

```
.cache/python-stability-001/install/bin/python3.12 -S \
  reports/synthetic-xrd-operator-view-candidate-001/sources/export_xrd_operator_candidate_v1.py \
  --root "$PWD" --output "$PWD/outputs/synthetic-xrd-operator-001"
```

Then independently reopen all original/public-copy hashes and projected scalars/full scan bins, inspect the exact manifest for absence of private artifacts, and run a separately owned localhost service on an unused root-approved port. Test HTTP route rejection and tamper refusal, then actual browser case/method/scan/log/evaluator controls at desktop and mobile widths. Keep any failed export/HTTP/browser attempt separate. No existing service needs replacement.

The provenance links serve only original **public** trace JSON and a sanitized independent-review summary. The digest of the original independent review is shown as provenance; its raw file/readset is not served. The exported manifest describes only published files, not a generic route to original project files.
