# Native training utility and independent scientific metrics

The new reward implementation is optional training infrastructure. It does not
establish that a policy was trained or that general robotic control works.
Actual native RewardManager integration still requires its fresh physical
qualification. The independent scientific assessor remains authoritative.

## Declared utility

| Component | Amount | Trigger |
|---|---:|---|
| Valid result and qualified archive custody | +1 | Once per native world/epoch |
| Accepted invalid result or failed archive custody | −1 | Once per native world/epoch |
| Explicit unresolved abstention | 0 | Once per native world/epoch |
| Fresh assay attempt | −0.01 | Once per actual submitted job |
| Active simulated time | −0.0001 / second | Actual native environment steps |

Repeated readings, inspections and cached analysis earn no progress bonus. A
reward reset does not re-enable a terminal payout: the selected native epoch
must genuinely advance. Unselected neighboring worlds retain their ledgers.
Inference wall time is reported separately from simulated physical time.

This composite utility keeps two independent facts visible:

- **Measurement validity:** current accepted mass, physically recorded body-mass
  agreement within the declared 5% bound, matching completed fresh assay, and no
  later intervention invalidating those observations.
- **Archive custody:** own-world/epoch transfer after acceptance, declared position
  tolerance, released fingers, and support force within 90–110% of body weight.

A biased mass can coexist with a correctly archived specimen. A valid
measurement can coexist with poor archive custody. Both receive invalid composite
utility; their scientific and handling metrics remain different. These checks
cover declared conditions, not all hazards or empirical material fidelity.

## Actual SDK evidence

`NativeScientificReward` returns an explicit rate. The upstream manager's
timestep scaling must yield the declared per-step payout. `RewardReturnAudit`
calls the native step exactly once and observes the returned value without
replacing it. It binds pre-reset world/epoch, active status, one reward computation,
actual physical decimation and timestep. Every return is written to
`training-rewards.jsonl`, with a rolling SHA-256 and row count in the execution
report. Mismatched or nonfinite returns are recorded before the run is rejected.

The independent assessor reopens that complete stream and reconstructs payouts,
fresh job costs, simulated-time costs, terminal evidence and resets. Aggregate
totals alone are insufficient. Reward fields, true body mass and evaluator
validity do not enter the scientific model's observation or prompt.

Source: `labenv/native_reward_contract_v1.py` and
`integrations/arena/native_reward_terms_v1.py`. Six pure-contract tests include
invalid/stale measurements, independent custody, repeated reads, one-shot payouts,
selected reset isolation and explicit time units. Native physics and trained
policy performance require additional evidence.
