# Local CPU iteration-method comparison

The NEW `probe_native_contact_relaxation_cpu_v1.py` implements the reviewed
reports-only design in `native-contact-stationarity-conditioning-design-001`.
It is **not yet executed**. It must wait for the next complete software gate
and parent authorization before any new SDK step.

Three isolated workers use factors1,.5,.25 with public input notification and
corrected/public force acquisition. Each performs one held-pose priming step
and one first-contact drive from the exact112-reviewed107 row1689→1690 source.
The whole matrix is bounded to **six actual CPU steps** with unchanged
material/contact/timestep and96original iterations per step. A factor below1
explicitly changes the numerical iteration method; this is not called an
unchanged solve or passive observation.

The original iteration executes once. Before any method change, selected
iterations save actual Q0/D0,Q1/D1 and collision reference plus original native
contact buffers/history. Factor1 launches **no** relaxation kernel and must
bitmatch the independently reviewed132 public-mode raw observations and actual
step outputs. Other factors set `D=D0+alpha*(D1-D0)` and `Q=collision_reference+D`,
then copyQ to `state_out.particle_q`. This preserves the internal displacement
invariant rather than modifying only the visible position.

After the deliberate numerical stage, the immutable132 observers write only
private arrays. Their solver-buffer guards remain active. Actual raw arrays
are saved before method, parity, metric or write-guard assertions, including
original unrelaxed outputs if the new stage fails. All three factors and all
failures remain visible; no result is automatically replaced by a better case.
Cooperative elapsed budget checks occur only between SDK steps and never send
signals. Existing explicit-interrupt/exception cleanup invalidates the attempt
and never triggers a restart.

The exact132 independent raw readset and terminal closure are frozen along
with the107 inputs. Source/runtime/SDK copies and genuine owned host process
generations must be recorded in the actual attempt. The new GCC interpreter
uses the explicit native-package bootstrap; this does not declare the old
interpreter repaired.

Even improved local residuals do not qualify full-protocol work/energy closure,
GPU force acquisition, a material provider or a room workflow. Those flags
remain false. A separately reviewed full protocol/refinement experiment would
still be required.
