# Evidence-observer digest reuse

The human-facing native catalogue previously read and hashed approximately 952 MB
of historical evidence on each refresh in the measured 83-run workspace.
`labenv/observer_digest_cache.py` now reuses file digests only while current device,
inode, size, modification time and change time remain identical. Reads spanning
a mutation are retried, and missing files cannot inherit an old digest. The
cache is bounded to 8,192 paths. Evaluators do not use it.

This relies on ordinary local filesystem metadata. It is not an adversarial
filesystem guarantee or an immutable-storage mechanism. Existing path ownership
and source/input digest comparisons remain in the catalogue.

`reports/observer-performance-001` records the actual local profile: approximately
1.136 s before the change, 1.083 s on a cold revised call, and 0.379–0.383 s on
three warm revised calls, with cProfile enabled. All static audit signatures
matched across those revised calls. The warm calls performed no additional
file reads for cached digest computations; current JSON metadata is still read.
A separate actual observer API response took 0.208 s and
correctly distinguished matching live processes from an unfinished result.

These are one-machine catalogue timings, not a measured physics-throughput or
agent-performance improvement. Mutation regressions cover same-length edits with
restored mtime, atomic replacement, symlink retargeting, deletion and changes
during a read. Qualification 071 passed 431 software tests. Qualification 072
subsequently hit a `deepcopy` TypeError in a protocol test;
the failed report is retained, its cause is unproven and no root-cause fix is claimed. The failing case
passed in isolation, and fresh full qualifications 073/074 passed 437 tests.
