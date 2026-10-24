# Independent bounded CPU short-cycle assessment

`contact_short_cycle_audit_v1.py` reads retained arrays and never imports Newton,
Warp, the producer's contract, its energy function, or its gates. The separate
CLI creates a fresh report. It starts no model, instrument, service or SDK step.

The assessor fixes the approved .25 method and all four64/128substep ×96/192
iteration profiles. It reconstructs actual model identity, material parameters,
unfixed8g nodal allocation, controller poses, drive/acquisition clocks, coherent
float32 displacement updates, source/runtime bytes and clean owned generations.
It independently expands every retained vertex/platen contact's normal,
compression-damping and regularized-friction forces and body torque. Consumed
pre-finalize and finalized rigid histories are compared separately. Unsupported
contacts, overflow, missing/nonfinite arrays or input drift refuse qualification.

All physical steps contribute to strain/kinetic/contact storage, boundary work,
left/right/trapezoid sensitivity and endpoint-law material/damping/friction work.
The remaining ledger difference is **unaccounted**, not measured heat. Endpoint
law work does not establish a closed discrete energy law. Every step contributes
to the minimum deformation determinant, and every actual substep in38/960–50/960s
contributes to the maximum axial imbalance. Common960Hzhold means use exactly13
samples. The unchanged strict .8–1.2work/energy,5%imbalance,.1determinant and2%
single-parameter refinement gates must all pass in the full four-case matrix.

The journal retains each step's last iteration and the selected iterations at10
predeclared physical times. These arrays verify the retained Q/D updates and
write guards. They do not represent a dump of every intermediate state. Original
iteration and deliberate relaxation counts are separately bound to the admitted
source and actual execution. Scheduled frozen residuals remain separate from
the solver's staggered color-time right-hand side.

The owning observer supplies an ordinary reports JSON manifest containing
`preterminal_paths` (existing genuine-host observation files) and
`postterminal_path` (the terminal host-absence record). All outer, coordinator and
four worker PID generations must bind exact commands, parents, workspace,
selected CPU environment, runtime mapping and clean lifetimes. Interruptions,
signals and forced cleanup invalidate the attempt even with a zero exit code.
Elapsed budgets are cooperative and introduce no timeout or retry policy.

```bash
python scripts/assess_native_contact_short_cycle_cpu_v1.py \
  --campaign reports/MY-CAPTURE \
  --owner-record reports/MY-OUTER-OWNER/launch.json \
  --host-observations reports/MY-HOST-PROOFS/manifest.json \
  --output reports/MY-FRESH-INDEPENDENT-ASSESSMENT
```

A passing result qualifies only this bounded accelerated synthetic CPU numerical
cycle. GPU acquisition, empirical/rate validity, the original107protocol,
architected candidates, room integration and causal whole-protocol improvement
remain false and separate. Producer summary flags never provide qualification.
