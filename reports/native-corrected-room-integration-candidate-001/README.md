# Native furnished-room / fresh CPU instrument candidate

This is concrete **reports-only, unexecuted integration code**. It has not been promoted to `labenv`, `scripts`, or `integrations`, has not imported Isaac/Torch/Newton during its pure tests, and has not run a scene or solver. The separate CPU-provider candidate's 001 child-owner validation defect must be corrected in reviewed candidate002 before this room configuration can be admitted.

## Implemented code

- `sources/native_async_scientific_core_candidate_v1.py`: new literal clone of the frozen furnished scientific motor controller, with `jobs_factory` injected before controller/instrument construction, a stable world/epoch/operation assay command, and nonblocking `jobs.dispatch(step)`. Existing navigation, IK, grasp/release, contact-based weighing, support withdrawal, archive, and selected-world reset logic are preserved. The old core and all queued113/116/124 sources are unchanged.
- `sources/native_solid_port_candidate_v1.py`: actual PhysX root-view mass/inertia/COM/pose readers, actual six-partner sample contact and finger-joint readers, actual robot TCP clearance, observed guard/crosshead kinematic positions, actual cloned USD filter-target verification, and all19 registered robot/workstation collision sensors. The port checks released supported loading **before actuator motion**, before fresh submission, throughout waiting/presentation, and after reopening.
- `sources/native_solid_configuration_candidate_v1.py`: deferred native Arena task/action/configuration, real pre-controller body-property provision/readbacks, dependency source-package verification against the modules actually imported, neutral rewards, acquired-observation whitelist, and explicit owned-worker shutdown/drain hooks. It exposes engineering-reference start/idle only; there is no claim that an LLM or RL policy has controlled this new integration.
- `sources/stored_elastic_room_contract_candidate_v1.py`: fixed solid domain, explicit flexible protocol compilation, fresh stored-elastic J measurement projection, physical balance kg normalization and revision-aware acceptance. It never aliases BEAR absorbed energy or accepts BCC/Schwarz geometry.
- `sources/test_native_solid_room_candidate_v1.py`:24 pure fixture/source regressions. These establish input and source properties, not actual native Port execution or physical qualification.

## Actual interface / source dependency

`make_configuration(template, network, output, plan, registry=..., specimen_ids=[...], native_session_id=<admission UUID32>, backend=..., provider_package_binding={path,sha256})` returns an Arena Task/configurer. It must be invoked only in a newly reviewed native runner after software175, a qualified actual profile, and an ordinary GPU lease.

The provider package receipt schema is `native-cpu-contact-provider-package-candidate-1`. It contains `source_sha256` and the exact public module names `cpu_contact_contract_candidate_v1`, `owned_cpu_contact_jobs_candidate_v1`, `room_cpu_contact_adapter_candidate_v1`. Each actual imported module path/hash must be present in that manifest. This prevents a reviewed provider002 manifest from disguising an already imported provider001 module. Promotion can change the module namespace explicitly; this is not permission to silently change imports after admission.

Native core and instrument share **one** `FreshOwnedContactJobs` object/session. The future runner must call `request_provider_shutdown(env)` on completion/failure, then poll `poll_provider_shutdown(env)` until all workers are terminal and the verifier has drained, retaining any failed/cancelled ownership. This poll does not step physics or run a numerical solve. A timeout must not abandon or kill a solver. CPU and GPU ownership remain separate; the fresh CPU subprocess does not take the GPU lease, but actual furnished-room execution does.

## Geometry and clocks

The independently reconstructed144/145 CPU method has216nodes/625tets,8g,35×30×40mm, alpha.25,128substeps×192iterations,720actual steps, .09375s acquisition, zero gravity, the unchanged force/work gates and the original declared contact/material parameters. The provider must compute a **new** owned job; no145 measured energy is replayed as a fresh acquisition.

The rigid native handling box is centered in its **body-local frame** with actual8g root-view mass and the actual uniform-box rigid inertia. Its analytic intended values are separate from observed values. Its COM is not the CPU fixture-frame COM, approximately(0,0,.0203)m. `actual_geometry_contract` explicitly records the fixture→body translation and retains both the original144 model artifact and a real native root-view receipt. The CPU point-lumped inertia is distinct from continuum/rigid inertia. This does not establish exact dynamic correspondence.

A missing native zero-step receipt must not be replaced with analytic values labelled actual. The standalone `provision_native_readbacks` function supports a **separate future zero-step native qualification before ProfileRegistry assembly**; its raw output must receive independent source/ownership/readback review. Only afterward may a production geometry/profile receipt be assembled. Neither the pure projection helper nor these tests qualify those actual readbacks.

Native handling uses gravity−9.81m/s². CPU specimen deformation uses zero gravity under its qualified accelerated synthetic load path. During an acquired assay the native rigid proxy remains released on the actual pad, its crosshead collision pair is observed as filtered, and the CPU display mesh is noncolliding. The systems are **not two-way coupled**. Crosshead/guard are kinematic RigidObjects, not articulated torque-controlled motors; the robot still uses actual articulation joint/effort targets.

Saved CPU nodes are authored into a real per-world USD mesh and immediately read back from `GetPointsAttr`. The actual PhysX crosshead root transform and observed USD platen-child offset determine its recorded platen center. All720 real saved frames are applied without interpolation, one per8native steps at1/120s. Consequently48s of slowed display corresponds to.09375s of provider acquisition (512× display scale). Native physical elapsed time, numerical acquisition time and CPU wall compute time remain separate. Display is not a new solver run or evidence of coupled soft-body manipulation.

## Required next qualification, in order

1. Independently review provider002 and this candidate; promote only new reviewed names and source-bind all imports. Software175 must cover the newly promoted source/test inventory, independently of historical172/174.
2. Under the ordinary GPU lease, run a zero-step actual native property construction/readback qualification. Verify geometry, masses, inertias, COM frames,19sensor registration, cloned filter targets, native timestep/decimation and actual SDK APIs. Do not assemble an "actual" geometry profile from this document or its fixtures.
3. Assemble/freeze the exact profile from actualV5/144, independently qualified native geometry, provider package and software175. Run one **fresh owned CPU job** and independent all-step raw/model/contact/work/clock/terminal-owner assessment, preserving any rejection.
4. Run the furnished-room reference workflow with real grasp→balance→compression-pad load→fresh CPU job→actual USD/kinematic saved-frame readbacks→retract→archive. Independently audit complete contact/balance/support revision, body/source/nonce identity, actuator interlocks, archive custody and all frame readbacks. Validate reset and neighbor isolation separately; never inherit them from24pure tests.
5. Only then add explicit model skill boundaries / actual local-model validation and native reward qualification. General layouts, real material/rate validity, GPU Newton execution, architected BCC/Schwarz specimens and empirical crush prediction remain separate tasks.

The exact alignment/placement gates may refuse real manipulation that is outside this deliberately narrow coupon fixture. Such a refusal is retained; it is not authorization to relax a physical gate or call this room qualified.
