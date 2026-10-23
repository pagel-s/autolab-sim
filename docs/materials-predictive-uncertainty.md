# Materials prediction uncertainty — source assessment and next fit

Updated 23 October 2026. The new uncertainty path is implemented and independently
assessed, but its first profile is **not suitable for trusted adaptive decisions**.
The existing agent still sees the explicitly uncalibrated GP estimates. No
physical controller or model-authored choice was replaced.

## What was implemented and executed

The frozen [design](../configs/materials.uncertainty-study.json) uses the exact
checksum-pinned authors' `parameterspace.csv` from the BEAR Crossed Barrel archive,
DOI `10.1126/sciadv.aaz1708`. Its target is author-reported absorbed energy divided
by recorded specimen mass in J/kg. It is neither a new constitutive model nor
the machine-displacement integral of a raw compression curve.

Source campaign 2 supplies calibration; campaign 3 is excluded from fitting and
supplies assessment. Each has forty disjoint twelve-specimen panels. A fixed
random ordering supplies 2, 4 or 6 observed outcomes, followed by one query.
The existing fixed RBF GP receives only public geometry and those prior scores.
This produces 120 calibration and 120 assessment prediction records, not 240
new physical experiments. Different observation counts reuse each panel; they
are separate counterfactual contexts, not independent repeated laboratories.

Residual scaling uses absolute log-score prediction errors divided by the GP
standard deviation, with a frozen 0.05 log-space floor. Its finite-sample order
statistic and scaled intervals draw on
[Angelopoulos and Bates, sections 1 and 2.3](https://arxiv.org/html/2107.07511v6).
Their coverage theory requires suitable exchangeability. We do not establish
that assumption across manufacturing campaigns, shared printers or adaptive
agent choices, so this implementation reports empirical coverage without a
distribution-free guarantee. Too few calibration examples yield an unbounded
interval rather than silently capping the quantile.

The profile was frozen before the assessment phase. It contains no assessment
outcomes. `labenv/materials_uncertainty.py` provides a reusable, optional interval
annotation with explicit campaign, panel-size and observation-count checks. It
does not select experiments or claim adaptive/physical qualification. This
diagnostic profile has **not been enabled in the agent or campaign launcher**.

## Actual result

[Independent assessment](../reports/materials-uncertainty-review-001/qualification.json)
passed thirteen source/method integrity checks. It independently reconstructs the
source identities, public histories, GP means/variances using a separate linear
solve, residual quantiles, every interval and coverage/width summaries.

| Completed observations | Heuristic normal interval coverage | Residual-scaled coverage | Median interval width / observed score |
| --- | ---: | ---: | ---: |
| 2 | 18/40 (45%) | 38/40 (95%) | 232.89 |
| 4 | 26/40 (65%) | 39/40 (97.5%) | 95.00 |
| 6 | 30/40 (75%) | 35/40 (87.5%) | 8.36 |

Both methods include the declared standard-deviation floor. The heuristic
baseline uses 1.6448536269514722 standard deviations for its nominal 90% interval;
it is not a calibrated GP guarantee. The fitted residual multipliers were
8.9418, 6.2733 and 2.6620. Coverage missed its nominal target in the six-observation
context, while the other intervals were often far too broad for useful ranking.
**Evidence integrity passed; trustworthy predictive uncertainty did not.** No
threshold, model parameter or quantile was adjusted after these outcomes.

Tests reject altered source scores, future measurements in public histories,
edited GP variances, changed quantiles, fabricated coverage and scope upgrades,
including when the edited artifacts' hashes are recomputed. Calibration and
assessment source records remain distinct. Printer IDs do not establish
independent batches; these summary data do not quantify measurement repeatability.
Prediction uncertainty also cannot repair a physically biased balance reading.
Eleven targeted tests cover these source and numerical boundaries, including the
new geometry reservation; full software qualification 137 passed **663 tests**,
with unchanged sources and no failures, errors or skips.

## Next model and reserved assessment

The failed assessment is now explicit developmental evidence. Before fitting a
replacement, [reservation 001](../reports/materials-transfer-reservation-001/reservation.json)
fixed three **geometry-disjoint** roles:

- 360 geometries from source campaign 1 for a source-trained prior.
- 120 different geometries from campaign 2 for residual calibration.
- 120 geometries from campaign 3 for the new assessment. These exclude every
  geometry in the preceding forty assessment panels, including unqueried members.

The reservation contains identities and geometry only, plus fixed kernel,
normalization and calibration settings. Its flags retain the state at reservation
time. The [subsequent source-prior fit](materials-source-prior.md) has now executed
and failed both predeclared source prediction screens. The public dataset and
prior project results are not claimed globally unseen. The separation is an
explicit computational fitting/evaluation contract, not a claim about language
model pretraining or a new materials discovery.

The new fit and calibration were frozen before assessment. Its explicit tool
boundary now refuses trusted selection and allows separately labeled diagnostic
queries. The assessed outcomes are revealed developmental evidence. Only after
useful separate source results should we test an updated tool in actual
model-directed adaptive mobile campaigns. Useful adaptive uncertainty, independently chosen
controls/repeats and scientific conclusion protection remain open goals.

## Reproduce

Use fresh output directories:

```bash
vendor/IsaacLab/.venv/bin/python scripts/characterize_materials_uncertainty.py \
  --output reports/my-materials-uncertainty
vendor/IsaacLab/.venv/bin/python scripts/audit_materials_uncertainty.py \
  reports/my-materials-uncertainty --output reports/my-uncertainty-review
```

The study requires the cached published archive; assessment uses the exact table
captured with the completed study. No GPU, LLM inference, simulator execution,
presentation video or paper figure is produced. The auditor's successful exit
means reconstruction integrity, not successful coverage.
