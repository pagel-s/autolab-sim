# Contact-force history: current qualification boundary

Source review on23 October identified a concrete force-acquisition problem in the
legacy spatial providers. It must remain visible when interpreting earlier
numerical receipts and recorded demonstrations. This notice does not edit their
original results or retroactively assert a measured causal effect.

`spatial_process.py`, `spatial_process_refined_v1.py`,
`spatial_process_refined_v2.py` and`spatial_process_protocol_v1.py` pass
`solver.body_q_prev` to the private rigid/soft force harvester **after**
`solver.step`. Installed Newton1.5.2 rigid finalization advances that history. Its
documented force-collection API instead requires the effective pre-step history.
The shared contact law uses history for relative motion, so the legacy channel
can misreport damping/friction contributions and derived platen work. The
geometric normal-penalty term is a distinct part of the law.

The original and independently reviewed source observations are recorded in
`reports/contact-force-history-source-inspection-001/inspection.json` and the
native development review. The installed1.6.1 SDK also documents pre-step
history; SDK versions remain separate qualification domains.

**What this establishes:** the old force channel is not qualified merely because
its saved energy/work ratio or force-balance threshold passed. The new107
independent assessor permanently keeps
`force_history_acquisition_qualified=False` and its eligible-protocol list empty,
even if a nominal loading-profile gate passes. Raw nodal/work arithmetic and
numerical acceptance are reported separately.

**What it does not establish:** this source finding has not been shown to cause
the roughly4mJ hold energy discrepancy. It does not by itself disprove the
recorded robot motion, contact-derived balance readings or independently
recomputed nodal elastic energy. Historical archive/validity counts remain the
outputs of their recorded scorers; they are not a new force-fidelity
qualification. Any new full-workflow claim must pass the corrected measurement
and numerical chain.

The next separately admitted comparison retains legacy-private,
corrected-private and public-API force/work channels on identical new simulated
states, with pre-step history and bounded individual contact inputs retained.
Input-record overflow must refuse qualification. It must independently
reconstruct normal, damping and friction contributions rather than treating
agreement between two calls to the same implementation as sufficient evidence.

The public coupling notification can also update effective solver history and
body velocity. Therefore comparing an old run against the new public-API run is
not automatically a pure sensor-only intervention. Actual trajectory/history
comparisons and this causal limitation must accompany any claimed improvement.
All contact/preload work and the original acceptance limits remain in force.
