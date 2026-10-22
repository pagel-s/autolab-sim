# Restricted regression attempt

All 19 errors were `PermissionError: [Errno 1] Operation not permitted` from
the restricted runtime's loopback socket/process access. No assertion failed.
The same 353-test source set was rerun with required access in
`native-labs-software-036`: zero errors/failures/skips, sources unchanged.
The original failed report and log are retained.
