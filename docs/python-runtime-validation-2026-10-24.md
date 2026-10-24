# Isolated Python runtime validation

24 October 2026. Software qualification164 completed **1,191 tests**, with zero
failures, errors or skips and unchanged source membership and bytes. This pass
uses a separately built CPython3.12.14 and the existing CPU package directory.
It does not repair or replace the installed Python used by existing jobs.

The [full assessment](../reports/python-runtime-full-assessment-001/assessment.json)
retains the exact command, bootstrap/environment, interpreter SHA256, genuine
preterminal supervisor/worker generations, and terminal ownership. The
[qualification](../reports/software-qualification-164/qualification.json)
binds844 source files. Its source snapshot is identical to failed host run163.
The earlier debugger diagnostic005 covered fewer tests because44 later tests
were added; its test count must not be used as an interpreter comparison.

## What changed

The isolated interpreter was built from the official same-version source archive
with GCC15.2, without PGO, LTO or BOLT. Its explicit compiler optimization isO2;
this is not an unoptimized build. The archive hash and verified release-signing
fingerprint are retained in the [build record](../reports/python-stability-build-003/build.json).
Private headers/linker aliases and the installed prefix are under
`.cache/python-stability-001`; no system package, original virtual environment,
queued process or GPU lease was changed. The two unsuccessful build attempts
are preserved separately.

The build changes several variables, including compiler, build configuration
and standard-library extension dependencies. The observed pass therefore does
**not** identify BOLT, Clang, an extension or application code as the crash cause.

## Bounded comparison

Before the full suite, both interpreters ran the same ten-test assessment prefix
in16 fresh processes each:12 with the default allocator and4 with allocator
guards. All32 processes passed, with identical project sources and exact NumPy
native paths/bytes. The [100-check review](../reports/python-runtime-comparison-001/assessment.json)
reproduces those recorded results. The old crash did not recur in that bounded
comparison. Eight immediate process snapshots missed the post-exec argv, so
these are diagnostic results rather than strict ownership-qualified runs for
all32 workers. Qualification164 has its own complete preterminal observations.

## Use and limits

The tested executable is
`.cache/python-stability-001/install/bin/python3.12`. Its bootstrap explicitly
adds `vendor/IsaacLab/.venv/lib/python3.12/site-packages`, including the original
package-directory hooks. Set both paths explicitly when using it:

```bash
export AUTOLAB_ROOT="$(pwd)"
CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 \
  PYTHONPATH="$AUTOLAB_ROOT/.cache/python-stability-001/bootstrap:$AUTOLAB_ROOT/vendor/IsaacLab/.venv/lib/python3.12/site-packages" \
  "$AUTOLAB_ROOT/.cache/python-stability-001/install/bin/python3.12" \
  -X faulthandler scripts/qualify_software.py --output reports/MY-FRESH-SOFTWARE-CHECK
```

The HTTP tests require host loopback permissions. Use a fresh output directory.
The original qualification command is also preserved in the assessment.

This establishes a passing source/runtime combination, not indefinite stability
or scientific/physical qualification. New source files require fresh checks.
Existing canonical launch/audit interfaces may explicitly name the installed
interpreter: they cannot silently inherit this pass through an executable
substitution. A mixed-runtime validation must declare and audit each actual
actor, reviewer and token-worker runtime. Second-machine reproduction remains
deferred.
