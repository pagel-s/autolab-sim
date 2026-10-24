# Import-only crash diagnostic

Four fresh installed CPython3.12.14 processes imported explicit native-package groups, then copied the exact retained initial/final CFPS public JSON and a synthetic nested plain-container payload for20seconds each. Each ran with `-S`, an explicitly added installed site-packages path, `PYTHONMALLOC=debug`, `MALLOC_CHECK_=3`, empty `PYTHONPATH`, and hidden CUDA devices. No application, Warp, Newton or Isaac modules were imported; no scientific action, kernel, solver or GPU computation ran. Each actual imported Python/native module file and mapped binary was SHA256-pinned. Raw module/maps inventories are retained before imports, after imports and after stress. All selected groups retained the same mapped-file membership through stress.

| Explicit import group | Iterations | Deepcopies | Worker exit |
| --- | ---: | ---: | ---: |
| NumPy2.5.1 | 6,697 | 13,394 | 0 |
| Torch2.11.0+cu130 | 6,365 | 12,730 | 0 |
| pxr.Usd, UsdGeom, UsdPhysics | 6,574 | 13,148 | 0 |
| NumPy → Torch → pxr.Usd/UsdGeom/UsdPhysics | 6,445 | 12,890 | 0 |

The total was52,162 deepcopies without reproducing the native crash. Genuine host PID/start-tick/argv/cwd/PPID observations and clean terminal process receipts are retained separately for all four workers. The drivers and source inputs are bound in the report; no application/test source was changed.

This is a bounded import-only discriminator, not a full-suite qualification, runtime repair, or causal diagnosis. Package imports alone plus this workload did not reproduce161/162/004. The diagnostic does not reproduce the full discovery graph, actual preceding tests, extension operations, allocator history, or timing of those crashes. It cannot rule out interpreter optimization, native-extension corruption, extension interactions, or an application-triggered execution path. The prior crashes remain unresolved and all original artifacts remain intact.

`summary.json` contains exact commands and observations. Per-group `diagnostic.json` contains runtime/compiler configuration, exact input hashes, imported/native-file pins, iteration progress and specialized `copy.deepcopy` disassembly. `stdout-stderr.log` and all three actual `/proc/self/maps` captures remain available.
