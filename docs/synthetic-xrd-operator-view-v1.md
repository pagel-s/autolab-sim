# Synthetic diffraction: can we trust the result?

Open **<http://127.0.0.1:8813/>** on the host running this project. This is a read-only view of eight completed scripted episodes, not a live instrument controller or an LLM result.

1. Choose **Case 2**. The nominal policy reports **6.30% anatase**; the joint reference-and-reacquisition policy reports **35.17%**. The recorded command contains the exact latter value, 0.35169758360668324.
2. Compare the resource cards: one scan/467 declared ticks versus three scans/7,267 ticks. One tick is an idealized 0.05 seconds, not measured instrument throughput.
3. Under **Recorded method**, choose nominal. Its partial scan contains all 267 acquired bins. The timeline preserves acquisition, analysis and the terminal report.
4. Choose the joint method and inspect its known-reference and broad unknown scans. Each contains all 3,250 detector bins. Toggle the logarithmic count axis and move across the spectrum to inspect bins.
5. Expand **Post-episode evaluator** to inspect the separately labelled 35% synthetic construction truth and the 28.70 versus 0.17 percentage-point errors. This truth was absent from the policy observations. The view draws no confidence interval because coverage is unqualified.
6. Expand **Evidence and provenance** for exact original public trace bytes, their hashes and the published-file manifest. Private case/seed/nuisance records are not routes on this service.

Case 4 exposes the other nominal false acceptance. Cases 1 and 3 keep the cost of extra measurement visible even when the nominal report already meets the declared tolerance. All four cases were declared development fixtures. The comparison combines reference calibration **and** broader unknown reacquisition; it does not isolate either effect or demonstrate agent benefit.

The synthetic provider uses public-domain anatase/rutile crystal structures, atomic structure factors, mass-mixture ZMV scaling, finite detector windows and conditional Poisson acquisition. It is not an experimentally calibrated diffractometer, an unknown-phase classifier or truth for the separate historical PG/AIF specimens. There are 12 unique case-seed/acquisition-index pairs across 16 acquisition commands because the policies share their initial draw; there are zero independent preparations.

Evidence:

- [Original task outcomes](../reports/synthetic-xrd-benchmark-validation-001/outcome.md): 16 tests, six acceptance checks and eight original scripted trajectories.
- [Independent task review](../reports/synthetic-xrd-benchmark-independent-result-review-001/review.json): 29 checks.
- [Exact receipt hardening](../reports/synthetic-xrd-benchmark-hardening-validation-002/validation/qualification.json): 26 tests and exact replay of all eight saved trajectories; two wrong-science outcomes stay wrong.
- [Independent hardening result review](../reports/synthetic-xrd-hardening-independent-result-review-002/qualification.json): 113 checks; no new acquisitions or actor observations from audit recomputation.
- [Actual HTTP assessment](../reports/synthetic-xrd-operator-http-independent-001/qualification.json): 151 checks/29 requests, including all 28,136 retained bin entries and denied routes.
- [Browser assessment](../reports/synthetic-xrd-operator-browser-001/assessment.json): 16 control/layout checks, including narrow-screen stacking and zero console errors.

Owner 149 retains the actual service command, input hashes and original live process generations in [its report](../reports/development-owned-qualification-149/launch.json). The exact public bundle is in `reports/synthetic-xrd-operator-export-001/bundle`. The six renderer/export/server sources are held in `reports/synthetic-xrd-operator-view-candidate-002/sources`.

Keep the original owner, source and bundle immutable while the service runs. A restart must use a fresh owner/output and a new explicit admission rather than rerunning the once-only 149 launcher. The older 8805 historical evidence explorer and 8812 material replay remain separate views and executions. No video or paper figure was generated.
