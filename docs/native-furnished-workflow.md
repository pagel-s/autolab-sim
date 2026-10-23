# Complete bounded workflow in native Arena managers

This is a new development qualification, separate from the already completed
external-interface physical workflows and the bounded native control/reset
tests. **Source construction and admission do not establish physical success.**

The environment uses the actual upstream `IsaacLabArenaManagerBasedRLEnv`.
Its `ActionManager` owns a per-world reference skill queue; the upstream
environment remains the only PhysX stepper. The controller does not run a nested
external laboratory simulator, move the robot by root-pose injection or replay
cached measurements as new experiment results.

The initial test uses two complete furnished compact rooms and two episodes in
each world. A declared 35 × 30 × 40 mm, 8 g solid proxy is physically:

1. Grasped bilaterally, lifted and transported from preparation to the balance.
2. Released onto the balance, measured through a stable force window, inspected,
   diagnosed through support withdrawal and measured again.
3. Regrasped, transported and released onto the compression port.
4. Tested at 8% strain with the physical guard and crosshead interlocks and a
   **fresh Newton Neo-Hookean device job** after verified loading and clearance.
5. Accepted with current mass/assay lineage, then transported to archive and
   released onto its actual supporting surface.

Full robot poses, link poses, joints, sample poses, contacts, custody events,
new job identities, solver traces and native mesh/actuator readbacks are saved.
The private scientific assessment is distinct from the public balance and
operation observations. Reset cancels only the selected world's pending jobs
and lineage and records immediate preservation of neighboring bodies, targets,
queues and results.

`integrations/arena/furnished_workflow_v1.py` contains the immutable reference
skills. The current composition is `furnished_workflow_scene_v3.py`, with both
kinematic actuators and all 19 robot/workstation contact sensors declared as
configuration class fields before Arena combines the scene. It checks actual
runtime entities, body primitives and expanded sensor/filter paths. The reset
wrapper saves neighboring mass, assay, revision and acceptance before/after,
alongside the core controller's physical, target, queue and job snapshots.

`furnished_workflow_audit_v2.py` retains the original independent custody, solver
energy, applied native state, science and episode checks, then adds exact accepted
measurement identity, intervention chronology, job/specimen/world identity,
archive ordering, template/joint validity and explicit reset lineage. Eight
adversarial software cases reject altered or stale mass, cross-world jobs,
misbound specimens, early archive and missing grasp evidence. Software fixtures
do not establish physical success.

`qualify_furnished_workflow_v3.py` freezes sources, geometry, protocol and SDK
files, then starts an owned worker under the normal GPU lease. It requires the
passed bounded control/reset qualifications before starting full-workflow
physics. Only the two obsolete decorative device joints whose targets no longer
exist are removed from the derived scene; the actual operational actuators remain
kinematic rigid bodies. The adjustment is saved and independently checked.

## Preserved attempts and current status

| Attempt | Actual outcome |
| --- | --- |
| `native-furnished-workflow-001` / 066 | Correctly refused to start after the prerequisite control qualification failed. |
| `native-furnished-workflow-002` / 082 | Failed construction: dynamically added actuator and monitor fields were dropped during scene composition. No workflow completed. |
| `native-furnished-workflow-003` / 084 | Declared actuator/monitor fields were present; validation failed because it compared expanded runtime paths to an unexpanded namespace macro. No workflow completed. |
| `native-furnished-workflow-004` / 087 | Actual pickup, mobile transport, docking, released weighing, support diagnosis/reweigh and compression loading ran. The numerical assay was correctly refused; archive and repeated episodes did not complete. Full qualification failed. |

Original sources, worker errors and parent refusals remain preserved. A zero
worker exit after SDK shutdown is insufficient: the parent explicitly checks
the saved execution status and reports its actual error before attempting an
evidence audit.

## Consequential mobile weighing and refused numerical process

In the actual fourth attempt, world 0's stable balance reading was **2.9483 g**
under **0.04958 N** external support. The reference requested a physical support
withdrawal, verified its endpoint, invalidated the earlier revision and obtained
a fresh **8.0000 g** balance reading. World 1's support was already parked: it
read approximately 8 g, measured zero external support, correctly treated the
withdrawal as having no effect and retained revision zero. Both specimens then
physically reached and loaded the compression station. These are engineering
reference results, not evidence of LLM diagnosis or rehearsal benefit.

The fresh 8% solid Newton jobs then failed the unchanged numerical energy gate:
external work / stored elastic energy was **1.68682** and **1.46564**, outside
0.8–1.2. Minimum deformation determinant was about 0.964 and hold force imbalance
about 0.00383, so the rejection concerns the work/energy domain. Earlier solid
qualification used 25% strain; the established 8% architected jobs use a different
numerical profile. Neither is evidence that this solid 8% profile is qualified.

`reports/native-furnished-solid-refinement-001` (owner 098) attempted a separate
fixed-physics temporal/iteration refinement probe. Its first three profiles all
failed the work/energy gate; the process fatally segfaulted on the fourth profile in Warp
argument packing during CUDA graph capture. The partial traces, fatal log and
SIGSEGV receipt remain preserved. The separate
`native-furnished-solid-refinement-closure-001` records that no finest-pair
qualification exists; it does not invent a final result for the crashed worker.

`reports/native-furnished-solid-refinement-002` (owner 103) is a fresh admitted
attempt with one separately owned native process per numerical profile. It uses
the same provider, seven profiles, actual loaded inputs, 1e6 N/m contact
stiffness, material, damping, actuator motion and scientific gates. The
coordinator passes its verified ordinary lease to each child; every signal,
nonzero exit and raw numerical result is retained. Both attempts use the exact
failed native runtime (Newton 1.5.2 / Warp 1.16.0), rather than the different
installed CPU environment.

Read-only analysis in `native-solid-contact-transient-001` finds that more than
99% of the final excess work in the 16/48 profile is already present around first
contact. The existing traces do not contain within-step kinetic/contact data, so
they do not establish the cause. The original scientific limits remain unchanged.
A refined full workflow will be admitted only after actual numerical
qualification. **No successful full native workflow or converged refined profile
is currently claimed.** The [explicit profile/factory contract](native-refined-profile-contract.md)
describes its source, input, independent nodal and training-return gates.

Actual failed-run robot poses, events and six native mesh/actuator snapshots per
world are inspectable in the separate [native-manager viewer](native-manager-viewer.md).

The workflow uses the same validated scientific-plan grammar and real device-job
interfaces as the broader laboratory. The native scene/task and reference skill
machine are separate components for future protocols and policies. The initial
qualification remains deliberately specific: fixed compact layout, privileged
odometry/IK reference manipulation, a rigid handling proxy and a separate fresh
synthetic elastic instrument model. It does not establish learned control,
perception-based docking, arbitrary-layout support, coupled deformable
manipulation, empirical material fidelity or improved LLM performance.
