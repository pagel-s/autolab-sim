# Finite specimen construction qualification

`scripts/probe_native_finite_construction_v1.py` checks the exact predeclared
resolution12 capped BCC and Schwarz-P specimens in the pinned Newton1.5.2 and
Warp1.16.0 CPU runtime. It builds two actual model worlds, finalizes the model and
reads its arrays. It creates no solver, collision pipeline or Kit process, takes
no GPU lease and advances no timestep.

The retained arrays bind exact connectivity, oriented boundary triangles,
float32 placement, world membership, rest inverse matrices, tetra material
parameters, zero surface/edge constitutive terms, free particle flags, radii,
initial motion, mass and inverse mass. Actual SDK graph coloring must keep all
four vertices of each tetrahedron independent. Rest volume, mass allocation,
COM and second moments are reconstructed from retained arrays.

The SDK's default mass allocation is used without rewriting it: each positive
tetrahedron contributes density times volume divided by four to its vertices.
This preserves total mass and COM but does not integrate quadratic moments
exactly. The report therefore retains both continuous tetra-volume inertia and
actual lumped nodal inertia, and reports their relative difference. Exact
PhysX/Newton dynamic-inertia correspondence is explicitly **unqualified**.

Tolerances are declared in `admission.json` before construction. Exact authored
connectivity and quantized float32 placement are required; continuous versus
float32 volume/mass/inertia use relative tolerance2e-5 and explicit small SI
absolute tolerances. These bound construction rounding. They do not loosen the
separate force/work/energy/convergence gates for a future material assay.

Sources and all four fixed input files are retained with current/copy hashes.
`model-arrays.npz` and `model-metadata.json` contain the actual SDK readbacks.
Unit tests use explicitly constructed array fixtures and an analytic
single-tetrahedron example; those fixtures do not qualify SDK execution.

Even a passing CPU construction report establishes no contact or force
acquisition, numerical convergence, empirical fidelity, soft-body handling,
cross-engine dynamic-inertia equivalence, or full native laboratory workflow.
Those remain separate fresh qualifications.
