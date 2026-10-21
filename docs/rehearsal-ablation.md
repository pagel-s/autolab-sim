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

Two further observations shaped the controls:

- **The rehearsal brief was wrong but still changed behaviour.** It advised
  "prioritise specimens measured with zero support force", which is not an
  available choice. Its executor nonetheless inspected, withdrew and reweighed,
  so mentioning support interference may matter more than the rehearsal data.
  `placebo_brief` tests this.
- **Direct's two failures were early stops.** In `clear-b` and `shared-b` the
  agent measured everything, then chose `stop` instead of archiving and
  recommending. That is a protocol failure, now reported separately.

Rehearsal still corrected the *second* specimen in both shared-support cases.
The episode score hid this, because the first specimen was already compressed by
then. Re-scored from the retained runs
(`reports/expansion/final-controller-20261021-v2/specimen-audit.json`):

| Condition | Protocol completed | Scientifically valid | Biased specimens corrected |
|---|---|---|---|
| Direct | 2/4 | 1/4 | 0/2 (two runs had no scored masses) |
| Extra reasoning | 4/4 | 2/4 | 0/4 |
| Rehearsal | 4/4 | 2/4 | 2/4 |

One planning sample per condition; descriptive only.

## What changed

| Change | Where |
|---|---|
| Per-specimen correction and separate protocol completion in the audit | `scripts/audit_study_outcomes.py` → `specimen-audit.json` |
| Seeded sampled decoding (server, remote and local clients) | `labenv/remote_model.py`, `labenv/local_model.py`, `scripts/serve_local_quantized_agent.py` |
| Control arms: `oracle_rehearsal`, `oracle_brief`, `placebo_brief` | `labenv/planning_controls.py`, `scripts/plan_with_gpu_rehearsal.py` |
| New arm: `rehearsal_guard`, planner-written guards enforced during execution | `labenv/guards.py`, `scripts/run_full_cell_agent.py` |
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
| `rehearsal_guard` vs `rehearsal` | Does rehearsal help more when it produces enforced checks instead of advice? |

## Rehearsal that writes guards

Because the executor ignored correct prose, `rehearsal_guard` turns rehearsal
findings into checks the harness enforces. The planner rehearses as in
`rehearsal`, then returns up to three guards with its brief
(`labenv/guards.py`), for example:

```json
{"before": "pick", "from": "balance",
 "require": {"observation": "external_contact_force_N", "op": "<=", "value": 0.001}}
```

- `before`: `pick`, `start_job` or `recommend`, optionally narrowed by `from`
  (pick location) or `step` (start_job step).
- `observation`: `external_contact_force_N` (latest `inspect_support` for that
  specimen) or `measurement_current` (every released mass for that specimen is current).
- A violating action, or one whose observation was never made, is rejected with
  `code: guard_failed` and the reason; the agent must satisfy the guard and retry.
- Invalid guards are returned to the planner to correct within its call cap.
- Guards read only public observations. An over-strict guard can block the
  episode; that is scored, not repaired. Rejections are counted per run.

Replaying the retained `shared-a-extra_reasoning` trace, the force guard above
would have blocked specimen 0 from leaving the balance before any support
inspection, the specimen that was accepted 73% light
(`tests/test_guards.py`).

## Running (GPU host)

Both specs sample at temperature 0.7 with seeds 1–3. The ablation is 84 runs
(about 11 hours sequentially at ~8 minutes per run); weigh-all-first is 18.

### Parallel, one worker per GPU

Each worker owns one GPU running its own model server and one Isaac process at a
time (the pair used ~13 GB on a 16 GB card). Separate servers matter: inference
is 40–50% of each run, and per-process seeding keeps sampled runs reproducible.
With six GPUs the ablation should take roughly 2 hours.

```sh
# Starts servers on ports 8790+GPU and prints the --worker flags
workers=$(scripts/serve_agent_pool.sh pool-001 0 1 2 3 4 5)
python3 scripts/run_expansion_batch.py $workers \
  --remote-model qwen3-14b-nf4-thinking --remote-model-revision 40c069824f4251a91eefaf281ebe4c544efd3e18 \
  --spec benchmarks/full-cell-rehearsal-ablation-v1.json --batch-id rehearsal-ablation-v1 --skip-qualifications
python3 scripts/audit_study_outcomes.py reports/expansion/rehearsal-ablation-v1/status.json \
  --output reports/expansion/rehearsal-ablation-v1/specimen-audit.json
kill $(cat reports/agent-pool/pool-001/pids)
```

Workers set `CUDA_VISIBLE_DEVICES` and `AUTOLAB_GPU`; `labenv/isaac_gpu.py` pins
Kit rendering to that physical GPU and disables multi-GPU rendering. During the
first batch, check with `nvidia-smi` that each GPU hosts exactly one server and
one Isaac process. Without `--worker` the runner behaves exactly as before.

## Not yet validated

- None of this has run on Isaac. Software tests cover the choice masks, seeding,
  blinding and audit only.
- `--weigh-all-first` adds an unqualified `compression->balance` route (mirror of
  the existing approach). Qualify it physically with a scripted pick/place before
  running `full-cell-weigh-all-first-v1`.
- Parallel scheduling was tested on a laptop with stub jobs (72 tasks, three
  workers, correct GPU environment per job, results in specification order), not
  on Isaac. Isaac's GPU selection keys (`active_gpu`, `physics_gpu`, `multi_gpu`)
  follow the SimulationApp configuration and need confirming on the host.
- The model server now accepts `temperature` and `seed`; a greedy request is
  unchanged, so earlier studies reproduce as before.
