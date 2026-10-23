# Diffraction disagreement explorer

This offline human review shows the two exact-identity specimen bundles from
[qualified ingestion](../reports/diffraction-evidence-ingestion-001/qualification.json).
It presents instrument raw counts, all8301 points of each source Observed and
Calculated curve, competing reported phase notations/Rwp, separate ledger
assessments and the complete original specimen histories. No downloaded HTML or
Python executes. No preferred phase, model decision, new fit or scan is supplied.

From the repository root:

```bash
python3 -m unittest tests.test_diffraction_review_view_v1 -v
python3 scripts/export_diffraction_review_v1.py \
  --output reports/my-diffraction-review
```

Use a fresh output directory. Open its self-contained `index.html` in a browser;
no network or JavaScript dependency is required. For a local HTTP preview:

```bash
python3 -m http.server 8805 --bind 127.0.0.1 \
  --directory reports/my-diffraction-review
```

Select a specimen, switch between raw and source-fit curves, zoom the angle
interval and inspect exact point values. The optional log view is explicitly a
display transformation. The complete original vectors remain in the JSON
download, with the same specimen/source identities. Exports copy their own
source code and assets and bind the completed ingestion bytes; the export
qualification covers integrity, with browser rendering checked separately.

All source Observed curves differ from raw by exactly +1; the cause remains
unestablished. Source plot ordinates are not relabeled as independently validated
instrument units. Ledger acceptance is a historical source judgment, not an
independent phase truth. CIF names in metadata are not supplied atomic structures.
This is a data/explanation component for the future phase-discrimination task,
not an implemented robot workflow or an autonomous materials discovery.
