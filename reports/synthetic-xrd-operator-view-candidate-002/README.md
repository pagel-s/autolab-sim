# XRD operator view candidate002

New namespace preserving all six immutable001 sources and the independent001 findings. This revision changes only loopback Host validation and source/asset snapshot provenance, plus explicit version names/schemas. Scientific inputs, point results, full detector-bin plotting, scripted-policy labels and evaluator separation are unchanged.

`serve_xrd_operator_candidate_v2.py` validates exactly one `Host` equal to `localhost:<actual bound port>` or `127.0.0.1:<actual bound port>` **before the per-request manifest reader can open any file**. It rejects missing, duplicated, malformed, nonlocal and mismatched-port Host values and absolute-URI/query routes. Startup still independently validates the exact published manifest bytes; there is no repository-file API.

`export_xrd_operator_candidate_v2.py` takes one byte snapshot of all six source/asset files before data projection. Those same bytes supply the published HTML/CSS/JS and every `export_source_sha256` value. Current bytes are compared with that snapshot before output and after all output/checks; a mutation fails and its partial output is retained rather than relabelled successful. No late reread can attribute a newer source hash to an older asset body.

**17 pure tests, three Python syntax checks and bundled Node syntax validation passed. No actual projection/export, HTTP request, service/browser, SDK, acquisition, fitting or model call has occurred.** Tests use temporary fixture files and pure request parsing only; they do not bind a socket. `preflight-final.json` pins exact six current source files and immutable001 binding.

After root review/GO, an actual once-owned export can use:

```
.cache/python-stability-001/install/bin/python3.12 -S \
  reports/synthetic-xrd-operator-view-candidate-002/sources/export_xrd_operator_candidate_v2.py \
  --root "$PWD" --output "$PWD/outputs/synthetic-xrd-operator-001"
```

A separately owned future service uses `serve_xrd_operator_candidate_v2.py --bundle <actual exported directory> --port <unused approved port>`. Actual export/readset/published-alias, HTTP rejection/tamper and browser interaction/viewport qualification remain required. No existing8811/8812 service/source is replaced.

The viewer presents the actual eight scripted trajectories from four fixed synthetic TiO2 development cases: nominal467ticks/1scan versus joint reference-plus-broad-reacquisition7267ticks/3scans. Reported fractions are read directly from actual public `report_fraction` commands. Hidden seed/nuisance/latent means/private case files are never exported. The human-only post-episode truth/error panel is separate and collapsed; it is never an agent observation. Both policies are SCRIPTED/noLLM; there is no empirical phase truth, calibrated confidence interval, isolated-calibration-effect, optimal-policy, held-out generalization, discovery, GPU or full-room claim.
