# Software regression crash investigation

This is a runtime-specific development blocker, not a failed scientific
experiment. The installed runtime's intermittent crash remains unexplained.
The isolated GCC runtime now has a separate passing complete source
qualification; do not describe that pass as repairing the installed runtime or
qualifying scientific/physical execution.

## Preserved evidence

| Run | Actual result | Interpretation |
| --- | --- | --- |
| `reports/software-qualification-160` | 1,136 tests passed; unchanged source membership and bytes | Passed checkpoint before the later finite-construction probe and launcher additions |
| `reports/software-qualification-161` | Worker SIGSEGV; no final test result | Failed regression, despite no source changes during execution |
| `reports/software-crash-diagnostic-001` | Three repetitions of the first 234 tests passed with Python allocator guards | A bounded prefix diagnostic; neither full qualification nor a repair |
| `reports/software-qualification-162` | Worker SIGSEGV at a different later deepcopy; no final result | Crash reproduced with allocator guards; one HTTP test also hit the sandbox's socket restriction |
| `reports/software-qualification-163` | Host worker SIGSEGV after3.3s during an earlier adaptive-campaign deepcopy; source membership and bytes unchanged | Local HTTP permission was not the cause; no complete result and no new model validation |
| `reports/software-crash-kernel-diagnostic-001` | Original CPU fixtures, 384 sentinel-backed kernel launches and repeated XRD deepcopies passed; 7,709 checks | No detected corruption in these exercised accesses; does not establish general memory safety or identify the crash cause |
| `reports/software-crash-diagnostic-002` | Debugger could not trace in sandbox | No tests executed |
| `reports/software-crash-diagnostic-003` | Inferior refused a mismatched parent identity | No tests executed; parent guard was not bypassed |
| `reports/software-crash-diagnostic-004` | Debugger reproduced a null indirect call in the Python evaluator during CFPS tests | Crash occurred before the acquisition kernel tests; the tested kernels cannot be assumed to be the cause |
| `reports/software-crash-diagnostic-005` | All1,147 tests passed under the debugger, zero failures/errors/skips and unchanged sources; inferior exited normally | A complete diagnostic pass; does not explain the intermittent crashes. The debugger returned1 because subsequent register inspection had no live inferior |
| `reports/software-crash-stdlib-diagnostic-001` |55,404 deepcopies completed across installed debug/default allocator conditions and a different system-Python control | No pure-stdlib reproducer; neither an application nor an interpreter bug is established |
| `reports/software-crash-import-diagnostic-001` |52,162 deepcopies passed after isolated NumPy, Torch, USD and combined imports | Import-only stress did not reproduce the fault |
| `reports/software-crash-alias-diagnostic-002` |64,874 deepcopies passed in a fresh stdlib-only process with the exact builtin object/alias graph of the smaller failing fixture | The captured input alone does not reproduce the failure |
| `reports/python-runtime-comparison-001` |32 fresh ten-test processes passed,16 per runtime, sharing the same NumPy native bytes | The bounded comparison did not reproduce the old crash; no causal or repair result |
| `reports/software-qualification-164` |1,191 tests passed on isolated GCC CPython3.12.14, zero failures/errors/skips; source snapshot identical to163 | A passing source/runtime combination, with genuine preterminal supervisor/worker observations; installed runtime remains unchanged and unresolved |

The new native source-model assessment also retains a narrower intermittent
deepcopy crash with only NumPy's two extension modules loaded. Its host preflight002
subsequently passed19 tests in each runtime without source changes. Both outcomes
are retained; a later pass is not a repair.

The debugger's own zero exit status in diagnostic004 is **not** a passing worker
result. Its log explicitly contains the inferior SIGSEGV. Diagnostic005 prepared
signal forwarding for a crash, but its inferior instead completed the entire
suite. Its nonzero debugger status and successful test result are retained as
separate facts.

Debug compilation, sentinel guards and static array bounds inspection all failed
to reproduce an acquisition-kernel overflow. That is evidence about the exercised
fixtures only. An interpreter or extension interaction remains a hypothesis until
there is a discriminating reproducer. No existing captured application source was
changed to hide the failures.

The sentinel diagnostic's process IDs are explicitly namespace-local. Its actual
CPU arrays and checks are retained, but it has no host-generation qualification.
The regression worker162 has a separate genuine preterminal host-generation
snapshot. These receipts must not be substituted for each other.

## Next acceptance boundary

Use the separately qualified isolated runtime only through explicit runtime-aware
launch and audit contracts. Preserve all failed attempts and keep investigating
the installed interpreter independently. New source/runtime combinations need
fresh qualification with the HTTP permissions the suite needs. A later pass
alone does not establish a repair, qualify native physics or validate the
scientific applications. See the [runtime validation record](python-runtime-validation-2026-10-24.md)
for the build, comparison and exact execution boundary.
