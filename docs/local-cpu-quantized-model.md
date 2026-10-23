# Larger local model without taking the physics GPU

The new CPU-only native backend is running Qwen3-14B in Q4_K_M on loopback
port **8799**. It is a separately verified deployment, not a replacement inside
the already frozen 4B rehearsal campaign. No external model endpoint or API key
is used. The current campaign still uses its original service on 8796.

## What actually ran

- The clean llama.cpp source is pinned to
  `f64a49819ccbf67a710f9a1927080e25775651ef`. The CMake build disables CUDA and
  Vulkan. The actual compiled executable and shared libraries are hashed.
- The already cached official `Qwen/Qwen3-14B` checkpoint is pinned to
  `40c069824f4251a91eefaf281ebe4c544efd3e18`. Its eight tensor shards were
  checked against official anonymous Hugging Face metadata. Owned F16 conversion
  and Q4_K_M quantization both exited normally; the source checkpoint and
  converter stayed unchanged.
- The resulting GGUF has **9,001,753,248 bytes**, SHA-256
  `1f266b51b14337ad4a80ec2ce8741be11f2c4fdfc36b195bf834bac7c247a3fc`.
  It is our conversion of the pinned source, not a claim of byte identity with a
  separately distributed GGUF.
- Readiness binds the actual post-exec process generation, command, mapped GGUF,
  native-library hashes and its own loopback listener. The process had no mapped
  CUDA/Vulkan backend. `--n-gpu-layers 0` is also explicit. Eight CPU threads are
  configured, within affinity 0–15; the service takes no simulator GPU lease.
- Two real native inference calls consumed **4,365 prompt tokens** and generated
  **44 tokens**, taking **134.64 seconds** combined. The frozen context was a
  previously exposed public lab record, not hidden evaluation data. The model
  chose `inspect_support`; no laboratory action was executed. Its explanation
  referred to fixture stability but did not establish the weighing-bias mechanism.

This qualifies the local serving/inference path. It does **not** establish
physical recovery, scientific success, model superiority or rehearsal benefit.
The existing strict 4B campaign wire auditor is not automatically applicable to
this native API. A new campaign must explicitly bind this deployment and its
native request/reply format before it can count as scientific agent evidence.

## Evidence

| Record | Scope |
|---|---|
| `reports/cpu-quant-build-001` | CPU build configuration, native identities, actual owned build exit |
| `reports/cpu-quant-quantizer-build-001` | Actual quantizer build exit |
| `reports/cpu-gguf-preparation-001` | Official source digests, captured converter, conversion/quantization exits, resulting model digest |
| `reports/local-cpu-quant-agent-001/ready-proof.json` | Point-in-time post-exec process, mapped model and owning socket proof |
| `reports/development-owned-cpu-quant-001/launch.json` | Exact live service supervisor generation |
| `reports/cpu-quant-diagnostic-001` | Exact public context, template inputs/outputs, native requests/replies, generated token IDs and timings |
| `reports/cpu-quant-diagnostic-owner-001` | Diagnostic process exit 0 |

Three regression tests exercise the binary bootstrap: absent ownership and
digest mismatch refusal, actual hash-pinned execution, and actual post-exec child
termination when its parent is killed. Final source qualification **150 passed 766 tests** with unchanged sources and
no failures/errors/skips. Its source manifest includes the diagnostic script,
which was also actually executed as recorded above.

The official `Qwen/Qwen3-30B-A3B-GGUF` Q4_K_M artifact was also downloaded
anonymously at revision `e4d4bafdfb96a411a163846265362aceb0b9c63a` and checked
against its official byte count and SHA-256. This is only a **cached option**:
it has not been loaded, run or qualified. See
`reports/cpu-quant-model-download-001/download.json`.

## Operate and reproduce

Do not rebuild the native library directory or modify captured launcher/helper
sources while this service is live. Read and verify the saved PID/start ticks
before stopping a process. An observation timeout is not evidence of an exit.
Large model and build-cache files stay outside Git.

The existing deployment can be checked without inference:

```bash
curl --fail http://127.0.0.1:8799/health
```

Native build configuration, using the isolated CMake installation:

```bash
.venv-cpuquant/bin/cmake -S vendor/llama.cpp-cpu -B vendor/llama.cpp-cpu/build-cpu \
  -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=OFF -DGGML_VULKAN=OFF \
  -DGGML_NATIVE=ON -DLLAMA_OPENSSL=OFF -DLLAMA_BUILD_TESTS=OFF \
  -DLLAMA_BUILD_APP=OFF -DLLAMA_BUILD_EXAMPLES=OFF \
  -DLLAMA_BUILD_SERVER=ON -DLLAMA_BUILD_UI=OFF
.venv-cpuquant/bin/cmake --build vendor/llama.cpp-cpu/build-cpu \
  --target llama-server llama-quantize --parallel 4
```

Conversion requires the pinned original checkpoint cache, the pinned vendor
checkout and converter dependencies. The actual run used Python 3.13 in
`.venv-cosmos3`, with `sentencepiece`/`protobuf` in the separate
`.cache/llama-convert-libs` target. Set `PYTHONPATH` to that target for conversion;
the native service itself does not import those Python packages. Fresh output
names are mandatory; preserve earlier failures instead of overwriting them.

```bash
CUDA_VISIBLE_DEVICES='' OMP_NUM_THREADS=4 \
PYTHONPATH="$PWD/.cache/llama-convert-libs" \
  .venv-cosmos3/bin/python scripts/run_owned_command.py \
    --output reports/NEW-prepare-owner/command -- \
    .venv-cosmos3/bin/python scripts/prepare_cpu_gguf.py \
      --output reports/NEW-preparation
```

After verifying the existing port is unused, an operator can start a fresh owned
service from a completed preparation:

```bash
CUDA_VISIBLE_DEVICES='' taskset -c 0-15 \
  vendor/IsaacLab/.venv/bin/python scripts/run_owned_command.py \
    --output reports/NEW-service-owner/command -- \
    vendor/IsaacLab/.venv/bin/python scripts/serve_quantized_cpu_agent.py \
      --prepared reports/cpu-gguf-preparation-001 \
      --output reports/NEW-service --port 8799
```

The read-only archived-context diagnostic can then be reproduced with a fresh
owned output and `scripts/probe_quantized_cpu_agent.py --service ... --output ...`.
It makes two actual inference requests and never executes a device command.

Upstream references: [llama.cpp build documentation](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md),
[native server API](https://github.com/ggml-org/llama.cpp/blob/master/tools/server/README.md),
[official Qwen GGUF repository](https://huggingface.co/Qwen/Qwen3-14B-GGUF).
Exact local source captures, rather than evolving upstream pages, bind this run.
