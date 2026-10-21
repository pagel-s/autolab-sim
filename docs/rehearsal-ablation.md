# Rehearsal ablation

Follow-up to `final-controller-20261021-v2`. That study scored direct 1/4, extra
reasoning 2/4 and rehearsal 2/4 scientifically valid, but the traces show three
separate problems that the episode score mixes together:

1. **Planning ran once per condition.** Greedy decoding and a case-independent
   planning prompt gave all four rehearsal runs the identical plan and brief.
2. **Agent-designed rehearsals never tried the fix.** Every plan was
   `inspect_support, reweigh, inspect_support, reweigh`; none withdrew the support.
3. **The executor ignores advice.** The extra-reasoning brief described the
   correct procedure, yet its executor never used a diagnostic tool.

Rehearsal still corrected the *second* specimen in both shared-support cases
(2/4 biased specimens corrected, against 0/4 for extra reasoning). The episode
score hid this, because the first specimen was already compressed by then.

## What changed

| Change | Where |
|---|---|
| Per-specimen correction and separate protocol completion in the audit | `scripts/audit_study_outcomes.py` → `specimen-audit.json` |
| Seeded sampled decoding (server, remote and local clients) | `labenv/remote_model.py`, `labenv/local_model.py`, `scripts/serve_local_quantized_agent.py` |
| Control arms: `oracle_rehearsal`, `oracle_brief`, `placebo_brief` | `labenv/planning_controls.py`, `scripts/plan_with_gpu_rehearsal.py` |
| `--weigh-all-first`: compression waits for all masses; a waiting specimen can return to the balance | `labenv/public_affordances.py`, `scripts/run_full_cell_agent.py` |
| Repeats per seed and the new flags in batches | `scripts/run_expansion_batch.py`, `scripts/summarize_expansion.py` |

Control arms carry blinded public labels (`rehearsal`, `briefed`), because the
execution agent reads the planning record.

## Comparisons

| Comparison | Question |
|---|---|
| `oracle_brief` vs `direct` | Will the executor follow a correct procedure at all? |
| `placebo_brief` vs `direct` | Does a warning alone, with no data, change behaviour? |
| `oracle_rehearsal` vs `rehearsal` | Do rehearsals fail because the agent omits the corrective action? |
| `rehearsal` vs `extra_reasoning` | Rehearsal benefit at matched planning call cap. |

## Running (GPU host)

Both specs sample at temperature 0.7 with seeds 1–3. The ablation is 72 runs
(roughly 10 hours at the previous ~8 minutes per run); weigh-all-first is 18.

```sh
python3 scripts/run_expansion_batch.py --model-endpoint http://127.0.0.1:8790/v1 \
  --remote-model qwen3-14b-nf4-thinking --remote-model-revision 40c069824f4251a91eefaf281ebe4c544efd3e18 \
  --spec benchmarks/full-cell-rehearsal-ablation-v1.json --batch-id rehearsal-ablation-v1 --skip-qualifications
python3 scripts/audit_study_outcomes.py reports/expansion/rehearsal-ablation-v1/status.json \
  --output reports/expansion/rehearsal-ablation-v1/specimen-audit.json
```

## Not yet validated

- None of this has run on Isaac. Software tests cover the choice masks, seeding,
  blinding and audit only.
- `--weigh-all-first` adds an unqualified `compression->balance` route (mirror of
  the existing approach). Qualify it physically with a scripted pick/place before
  running `full-cell-weigh-all-first-v1`.
- The model server now accepts `temperature` and `seed`; a greedy request is
  unchanged, so earlier studies reproduce as before.
