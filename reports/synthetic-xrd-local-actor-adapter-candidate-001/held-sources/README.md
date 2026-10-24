# Public XRD actor adapter candidate 001

This is a runnable, reports-only observation/tool adapter for the **unchanged**
synthetic XRD acquisition contract 1. It does not call a model, simulate an
acquisition, fit a spectrum, authenticate a domain episode, or qualify an LLM.
No recovery, recommendation, action ranking, or scientific policy is supplied.

`public_adapter.py` imports only the standard library. `PublicToolAdapter`
uses only `backend.observe()` and `backend.step(command)`. It never accesses
the backend's evaluator record, private truth, seed, expected counts or atomic
model. A future actual runner must bind that backend to the frozen source and
private case; this candidate deliberately cannot authenticate arbitrary objects
that implement those two methods.

## Public observations and exact retention

The prompt projection retains **every** acquired scan identity/settings/source
hash, full actual analysis/calibration result, original configuration, four
original action descriptions, remaining resources, current data revision,
original final command and terminal flags. Analyses retain their own original
data revisions, input IDs and input-object hashes. Fitted calibration is actual
public acquired-data analysis, never relabelled true instrument parameters.
No confidence interval, empirical calibration or coverage claim is added.

Count and edge vectors are **explicitly omitted** from the compact projection:
each has an exact canonical digest, length/range and count summary. All their
bins remain accessible through the existing-data tool below. This is not a
top-k selection or outcome-dependent crop. The complete original environment
receipt, original public state and every actual retrieved vector remain in
the retained audit transcript. Compact interaction history retains every
attempted command, accepted/refused effect, error and retrieval-range digest;
it does not repeat old vectors. An actor can read any earlier acquired range
again, subject to its declared interaction budget.

Nested exact-field/type guards refuse unknown/private state extensions,
nonfinite data, altered input bindings and promotion of interval coverage.
`projection_manifest` binds complete acquired/analysis IDs, original object
hashes and exact projected bytes. These are disclosure/representation checks,
not proof that submitted values originated from a genuine simulator.

## Domain costs versus cached-data retrieval

| Operation | Adapter interactions | Original domain decisions | New scans | Original simulated time |
|---|---:|---:|---:|---:|
| Original acquire/analyze/report/abstain command | 1 | Unchanged actual receipt | Unchanged actual receipt | Unchanged actual receipt |
| Refused original domain command | 1 | Unchanged actual receipt | Unchanged actual receipt | Unchanged actual receipt |
| Accepted `read_scan_bins` | 1 | 0 | 0 | 0 |
| Refused `read_scan_bins` | 1 | 0 | 0 | 0 |
| Call after episode termination/truncation or adapter exhaustion | 0; refused | 0 | 0 | 0 |

The read command is exactly:

```json
{"action":"read_scan_bins","scan_id":"scan-000","start_bin":0,"count":128}
```

`start_bin` is a zero-based integer, `count` is an integer from 1 through 128,
and the complete requested range must exist. Extras, booleans, unacquired IDs,
oversize/out-of-range requests are refused, **never clipped**. A response returns
the original counts and their `count + 1` original edges, source object/vector
digests and a slice digest. Repeating a read returns the same acquired data;
it performs no domain step, RNG draw, fit, new preparation or new measurement.

The separate adapter budget is public and configurable. Its default depends
only on the public configuration: original decision budget plus acquisition
budget times `ceil(maximum admitted window bins / 128)`. For the retained
default configuration this is 14 + 8 × 26 = **222** interactions. This allows
one complete read of every maximum-size admitted scan plus every original
domain decision. It neither enlarges the original 14 decisions/8 scans/time
budget nor makes arbitrary repeated reads unlimited. Changing this budget in
a future actual campaign must be predeclared, not selected after outcomes.

The original four command objects are delegated unchanged. Invalid or refused
commands, cached analyses, final fractions and unary abstention are never
rewritten or replaced by a suggested action. The model explanation will remain
separate from the command in a future actual actor.

## Context and independent checks

`context_admission` checks **actual** tokenizer prompt count plus reserved output
against pinned capacity, failing closed without trimming IDs/history/analyses.
It does not contact the tokenizer itself. A future runner must retain the real
template/tokenizer exchanges and enforce that gate before inference.
`bounded_projection_bytes` is a separate transport-size gate and explicitly
does not estimate token use or qualify context fit. No actual model context
fit or inference is claimed by this candidate.

`audit_public_adapter_transcript` deterministically replays representation and
bounded-bin retrieval against the full retained public objects. It compares
complete entries exactly and extracts the unchanged original domain trace.
**The domain receipts are unauthenticated inputs to this pure audit.** That
extracted trace must separately pass the frozen strict domain replay against
the privately admitted case, and actual model messages/tokens/ownership need
their own future audit. A fabricated but consistently represented domain
receipt can never earn domain-execution qualification from this adapter.

The pure tests reopen only the checksum-pinned **public** JSON trace from
actual synthetic validation case 001. A read-only recorded-transition backend
cannot generate scans or fits. Constructed initial/cache/refusal fixtures are
explicit test objects, not additional historical or experimental observations.
Tests reconstruct all bins/edges, check full receipt forwarding, cache/refusal
and budget boundaries, private-field injection, context refusal, exact public
transcript replay and mutation rejection. No private evaluator file is opened.

## Remaining actual-actor gates

1. Independent source review and root admission of this candidate.
2. Actual runner binding: exact frozen environment/private-case source, isolated
   CPU stack, predeclared interaction/domain/time budgets and complete schema.
3. Exact native template/tokenizer preflight of every complete prompt; no
   silent projection or history truncation.
4. One real request/response per actual decision, retained structured command
   and separate explanation, full source/token/host-generation provenance.
5. Adapter replay + strict domain replay + original independent numeric scorer,
   keeping integrity, abstention/unresolved and scientific correctness distinct.

All actual model execution remains **unimplemented/unrun** here. This candidate
is synthetic characterization infrastructure, not experimental phase truth,
new synthesis, calibrated device physics, confidence coverage or discovery.
