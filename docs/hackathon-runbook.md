# Team runbook

Recorded 2026-10-20. Run commands from the repository root. Read the [plan](hackathon-plan.md) and [setup views](setups.md) first.

For the larger configurable rooms and their new operational API, use the [modular facility run instructions](modular-facility.md). Those contracts and scene renders are separate from the physical small-cell campaign commands below.

The facility handling revision also supplies `scripts/run_transfer_qualification.py` (nominal and `--fault misaligned_load`) and `scripts/run_guard_qualification.py`. Run them sequentially with the installed Isaac Python after building facility assets. Their reports validate isolated transfer and shield mechanisms, not mobile navigation or printer-part removal. See the facility guide for exact commands, thresholds and results.

## Watch or operate the physical cell

Use the [research console instructions](research-console.md) for camera-video replay
on port 8785 and a human-operated Isaac robot cell on port 8786.
The replay server can coexist with one GPU simulator; do not launch multiple
Isaac applications on this host. The large mobile rooms remain a separate
integration target, not a capability implied by these fixed-arm runs.

## 1. Get the prepared source

```bash
git clone --branch feat/three-benchmark-campaigns https://github.com/pagel-s/autolab-sim.git
cd autolab-sim
git rev-parse HEAD
git status --short
```

This is a private repository: each teammate needs access. Implementation baseline is `dbe6659`; subsequent documentation commits may follow. Record the exact revision used for every comparison. Do not reset a teammate's modified checkout.

On the prepared host:

```bash
cd /home/sebastian/Documents/Codex/2026-10-03/i-2/autolab-sim
```

## 2. Check runtime and data

```bash
nvidia-smi
command -v uv
python3 --version
```

For a new machine with Git and uv installed:

```bash
./scripts/setup_isaac.sh
git -C vendor/IsaacLab rev-parse HEAD
vendor/IsaacLab/.venv/bin/python --version
```

Expected upstream revision: `5870804e4f6aee57bdef68d59f67d328b990d1e1`; runtime Python 3.12. The setup uses the upstream frozen lockfile. Do not upgrade dependencies during the comparison. See [installation qualification](infrastructure.md) for host limitations. This runbook does not claim a clean-machine reproduction has already been performed.

The existing host's NVIDIA licence acceptance is recorded. On another installation, the responsible operator must accept the applicable licence before using the acceptance environment variable below.

Datasets are excluded from Git:

- Materials: obtain the authors' Crossed Barrel archive from the link on [their data page](https://www.kablab.org/data), as described in [materials data preparation](materials-episode.md). Place it at `.cache/datasets/CrossedBarrel.zip`. The provider verifies the pinned archive hash. A different archive must not be silently substituted.
- Biology and semiconductor: use the checked-in fetchers, requiring network access:

```bash
python3 scripts/fetch_biology_data.py
python3 scripts/fetch_semiconductor_data.py
```

Keep source licensing/provenance attached; do not publish the cached source archives automatically.

## 3. Fast software acceptance

```bash
python3 -m unittest discover -s tests -q
python3 scripts/run_campaign_contracts.py
python3 -c 'import json; d=json.load(open("reports/campaigns/contract-matrix.json")); assert d["status"]=="completed" and d["passed"] and len(d["cases"])==14; print("14 contract cases passed")'
```

Baseline expectation: 49 tests and 14 contract cases. Missing source data is a setup failure, not a reason to bypass checks. These commands exercise contracts, not GPU contact physics.

Reports use fixed names and can replace previous evidence. Before rerunning, preserve the existing campaign output:

```bash
mkdir -p .cache/run-archives
tar -czf ".cache/run-archives/campaign-evidence-$(date -u +%Y%m%dT%H%M%SZ).tgz" reports/campaigns reports/campaign-physics reports/probe-contact
```

Do this before step 3 if retaining the original contract reports matters. For concurrent team runs, use separate clones and one simulator process per GPU.

## 4. Physical smoke run

On a licence-accepted installation:

```bash
export OMNI_KIT_ACCEPT_EULA=yes
vendor/IsaacLab/.venv/bin/python -u scripts/run_multi_episode.py --config configs/materials.multi.environment.json --seed 301
python3 -c 'import json; d=json.load(open("reports/campaign-physics/materials.multi.environment-301/episode.json")); assert d["status"]=="passed"; print("Physical materials smoke passed")'
```

This transports two specimens through the configured cell. Look at the freshly written report and milestone images, not just the simulator process exit code. Isaac shutdown can mask harness errors.

## 5. Full reference campaigns

Run sequentially. These are deterministic reference policies, not LLM demonstrations.

```bash
vendor/IsaacLab/.venv/bin/python -u scripts/run_materials_campaign.py --physics --seed 401
vendor/IsaacLab/.venv/bin/python -u scripts/run_biology_campaign.py --physics --seed 501
vendor/IsaacLab/.venv/bin/python -u scripts/run_biology_campaign.py --physics --seed 907 --config configs/biology.evaluation.environment.json
vendor/IsaacLab/.venv/bin/python -u scripts/run_semiconductor_campaign.py --physics --contact-fault --seed 701
```

| Campaign | Report under `reports/campaigns/` | Inspect |
|---|---|---|
| Materials | `materials-development-401-physics.json` | `error` is null; result accepted; eight operational completions; correct analysis and best-tested selection |
| Biology development | `biology-501-physics.json` | `error` is null; `success` true; scientific score, waits and repeat requests |
| Biology alternate | `biology-907-biology.evaluation.environment-physics.json` | Same gates with alternate lysate and longer outage |
| Semiconductor recovery | `semiconductor-701-recovery-physics.json` | `error` is null; accepted outcome; 18 measurements; held-out error and selected film |

Check report modification times against run start. Adjacent `.json.gz` files contain detailed evidence; inspect contacts and recovery there. An accepted operational result does not automatically imply a scientifically optimal recommendation.

Optional physical gates:

```bash
vendor/IsaacLab/.venv/bin/python -u scripts/run_physical_gates.py --case clearance
vendor/IsaacLab/.venv/bin/python -u scripts/run_physical_gates.py --case orientation
vendor/IsaacLab/.venv/bin/python -u scripts/run_physical_gates.py --case drawer
```

## 6. Existing agent interface versus event work

The existing transport environment has a loopback HTTP service:

```bash
OMNI_KIT_ACCEPT_EULA=yes vendor/IsaacLab/.venv/bin/python scripts/serve_agent.py --port 8782
```

In a second terminal at the repository root:

```bash
python3 scripts/agent_client.py --run-baseline
```

This is the existing transport baseline, not a unified scientific-agent service for all three campaigns. Follow [agent interface documentation](agent-environment.md). Campaign-level scientific tool wiring and comparative LLM evaluation remain event tasks.

Agents must receive only public observations and released measurements. Use bounded result paging, not full compression traces inserted into every prompt. Keep evaluator reports, hidden outcomes and backend errors out of the agent context.

## 7. Demo procedure

1. Load a fixed development case and show the scientific objective and budget.
2. Show the agent's next action alongside the physical scene.
3. Introduce the declared failure; show rejected action/contact or instrument downtime.
4. Identify whether recovery was chosen by the agent or implemented inside a skill.
5. Show released measurements, recommendation and separate operational/scientific scores.
6. Show the comparison table and limitations. Label saved replay footage and reference-policy footage explicitly.

The current [setup guide](setups.md) embeds saved Isaac images. It is an evidence review, not a live simulator or the earlier Three.js instrument gallery.

## 8. Troubleshooting and handoff

| Symptom | Action |
|---|---|
| Missing archive/checksum mismatch | Restore the pinned source; do not disable verification |
| Runtime/extension failure | Compare pinned revision and host qualification; preserve the log |
| Process exits zero but result absent or failed | Treat as failed; inspect fresh report and full trace |
| GPU out of memory | Stop competing workloads; run one simulation at a time; preserve configuration for comparisons |
| Blocked placement/contact | Read physical evidence; do not loosen tolerances solely to obtain a passing run |
| Old screenshot/result appears | Check seed/configuration directory and modification time; archive before reruns |

At handoff record: code revision, machine/GPU/driver, runtime revision, dataset hashes, commands, seeds/configuration, start/end time, report paths and any failures. For agents add model identity, prompt/tool configuration, tokens and cost where available. Never commit credentials.

Before submission confirm current deadline/format and prepared-code rules, disclose the preparation baseline, verify the video against recorded evidence, and review what may be made public. The repository remains private.

## Updated facility preparation scope (2026-10-20)

The enlarged rooms now have eight benches each. Biology runs dispensing → sealing → incubation → peeling → reading contracts with finite tips/reagents/seals and waste capacity. Materials adds an inspection checkpoint at release, supply storage and quarantine. Both have separate quarantine destinations; quarantine is not successful completion. See [the facility guide](modular-facility.md#preparation-and-recovery-extension) for implementation boundaries and references.

Rebuild configuration with `python3 scripts/configure_facilities.py`, rebuild both USD rooms using the commands in the facility guide, then run both `scripts/run_facility.py` configurations and the full test suite. Rendering requires the Isaac environment; contract runs do not. Inspect fresh report hashes rather than assuming old physical acceptance covers new stations.

Do not present preparation jobs as liquid physics, inspection completion as a defect verdict, or recorded biology yields as predictions from arbitrary recipes. The existing detailed browser-gallery robot has not been ported to this USD prototype. Physical replenishment and autonomous quarantine/replacement policies remain follow-up work.

## Protocol mission rehearsal

Run `python3 scripts/run_protocol_benchmark.py` and inspect `reports/protocol-benchmark/summary.json`. This exercises 16 public cases with two deterministic policies (32 runs). Keep protocol, operational, deadline and scientific scores separate. An expected fixed-policy failure demonstrates a gate; it is not an LLM result.

Start the external agent boundary with `python3 scripts/serve_protocol_benchmark.py --domain materials --level operational_adaptation --port 8784`. Read `/observe` and `/actions`, submit a valid plan, then issue facility actions. See [protocol missions](protocol-missions.md) for interpretation submissions, the 16 KiB request bound and all evidence limitations. The server does not start Isaac or a model. Freeze prompts/policies before using evaluation cases.

## Rehearsal milestone

The mission API now exposes pre-commitment `rehearse` calls. Run `python3 scripts/demo_rehearsal.py` to verify paired scenario comparisons and final-episode isolation. The [build log](build-log.md) records UTC milestones and remaining work. Current rehearsal evidence is contract-level and deterministic; it is not an LLM comparison or a physical rollout.
# Rehearsal experiment entry point

The new contact-physics and real-LLM experiments, commands, limitations and remaining
integration gates are documented in [rehearsal experiments](rehearsal-experiments.md).
Use that guide for the “rehearse before you experiment” research track.
