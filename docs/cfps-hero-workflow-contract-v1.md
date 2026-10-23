# CFPS recipe transfer: a scientific application with a finite acquisition budget

The implemented application asks an agent to adapt a cell-free protein
expression recipe to two historical lysate contexts, choosing which observations
to acquire before recommending a recipe or abstaining. It is a **recorded-data
transfer evaluation**, with an explicit boundary between an active scientific
decision problem and physical laboratory execution. It is not a new biological
discovery, calibrated biochemical simulator or protein-sequence engineering.

The published foundation is [Borkowski et al., Nature Communications 2020](https://www.nature.com/articles/s41467-020-15798-5).
The authors optimized sfGFP expression through 11 buffer components, measuring
fluorescence with no-DNA/background and reference-composition controls. Their
workflow uses acoustic dispensing, 384-well plates and 10.5 µL reactions at 30 °C.
Different lysates motivate composition-specific adaptation. The paper also
separates within-lysate relative yield from a global reference needed for
cross-lysate output comparisons. These are properties of that published study;
our simulator does not reproduce all of its apparatus or biochemical behavior.

The exact source repository revision is
`52816965250802a9243183ee391da7c09f08f069`. The contract pins the original
AB, PS and DH5 processed endpoint CSV bytes to their known SHA-256 hashes. It
reuses the existing source parser without editing it. Correspondence requires
numeric equality across all 16 source fields; strings such as `50` and `50.0`
match as identities, while the original encodings remain visible. In particular,
the source's `DNA:50` is not silently relabeled as a final 50 nM concentration.

Each table has 115 source row groups. Two distinct groups share one composition
in each context. This first contract excludes both groups of that ambiguous
recipe, before looking at performance. Exactly 111 unique candidate recipes
remain shared across all three contexts. Controls are matched by complete
recipe signature; reused well letters on another plate do not establish a
control identity. Rejected readings and uncertain processed well assignments
remain explicit.

| Contract element | Implemented behavior |
| --- | --- |
| Scientific objective | Maximize the worst observed expression relative to each target context's own matched reference. The two targets default to PS and DH5; AB is conditioning data. |
| Design variables | Select among 111 published compositions; choose target context and which recipe or control observation to acquire. No unsupported new composition is generated. |
| Initial public evidence | All conditioning-context candidate endpoints and controls, plus candidate composition descriptors and target identities. |
| Held-out evidence | Target endpoint readings, controls, original source row and well information are withheld until the corresponding acquisition. |
| Resources | Default eight acquisitions. A new target recipe group costs one; a matched background/reference pair costs one. Cached rereads and deterministic analysis create no observations and cost no acquisition. These are declared evaluation costs, not calibrated physical throughput. |
| Decision | Recommend only after acquiring that recipe and controls in both targets, or abstain with a reason. No winner, exploration policy or recovery action is forced. |
| Independent units | Existing source reaction-well observations and source contexts. No newly prepared plate, empirical reaction or independent lysate replicate is manufactured by releasing a row. |
| Evaluator | Independently recomputes local normalization and worst-context score, replays every acquisition and response, enforces budget and terminal lineage, and computes full-source regret outside the actor projection. |

The metric is

`min_context[(mean(recipe)-mean(background))/(mean(reference)-mean(background))]`.

It rewards relative improvement over each context's reference. It does not rank
absolute protein output between lysates. No confidence interval, independent
batch variance or calibrated transfer prediction is claimed from two or three
reported reaction wells. The published dataset is public: blinding means an API
projection and restricted actor tool surface, not secrecy or a guarantee that
an LLM has never encountered these data. An eventual actor executor must expose
only `observe` and `apply`, without raw-source filesystem/network access or the
evaluator. That executor has not been run here.

A meaningful false win is selecting a recipe solely because it leads in AB,
then accepting the same claim for PS and DH5 without acquiring target evidence.
Another is calling repeated analysis, a cached reader value or three reaction
wells three new lysate preparations. The contract exposes these distinctions.
A model can acquire a contrasting recipe and the correct target controls,
revise its recommendation, or abstain when the budget cannot support its claim.
The actual data determine whether a ranking changes; the environment contains
no hard-coded reversal or diagnostic answer.

The existing biology campaign is complementary. Owner 053 physically executed
one new simulated prepared-plate workflow but then spent seven decisions on
unchanged analyses and finished unresolved. Owner 094 is a separate fresh
version with explicit data revisions, idempotent-analysis receipts and a pinned
AB 95 versus 114 contrast. Its source means are 2.66447 versus 2.62631 normalized
units; the approximate within-preparation technical contrast SE is 0.06902,
larger than the 0.03816 difference. That is a reproducibility challenge, not
active discovery: all 113 candidate source row groups were already visible.
Its endpoint sampler remains empirically unqualified. A shared positive control
denominator is monotone within one plate and cannot alone reverse its ranking.
The sampler's common multiplicative plate factor also cancels from matched
within-plate ratios; it is not a model of recipe-by-lysate interactions.

The new source-backed contract supplies those observed cross-context differences
without inventing reaction physics. Its CPU qualification uses a labeled
descriptor-order fixture and ends in abstention; no scientific actor or new
physical acquisition has been run. The implementation is
`labenv/cfps_lysate_transfer_v1.py`, with the evaluator in
`labenv/cfps_lysate_transfer_audit_v1.py`. Run the bounded contract check with:

```bash
vendor/IsaacLab/.venv/bin/python scripts/qualify_cfps_lysate_transfer_contract_v1.py \
  --output reports/cfps-lysate-transfer-local-001
```

The next integration must bind each agent-selected acquisition to a real device
job and source receipt, preserving the same public partition and units. A
physical read of an archived source-backed plate would still be recorded-data
acquisition, not a newly synthesized reaction. Acoustic dispensing, new-recipe
prediction, fresh lysate batches, mRNA/protein trade-offs, sequence/function
engineering and validated kinetic responses require their own data and
measurement contracts. They must not be inferred from robot animation or this
finite historical oracle.
