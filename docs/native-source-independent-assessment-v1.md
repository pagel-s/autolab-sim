# Independent assessment of native published-source execution

This assessor is for the predeclared engineering reference in `qualify_native_source_workflow_v1.py`: two native laboratories, two episodes per laboratory. A passing source-only preflight is not a passing native workflow.

The experiment combines actual rigid handling, contact-based weighing, support withdrawal, guarded loading and archiving with a **historical published absorbed-energy measurement**. It does not simulate a new crush curve. The scientific quantity is the published energy in joules divided by the newly acquired simulated balance mass in kilograms. The historical source mass remains evaluator-only.

`labenv/native_source_episode_assessment_v1.py` independently parses the original selected archive members and the retained parameter/curve/provider files. It reconstructs millimetre/kilonewton conversion, the author-reported energy, specimen identity and source mass. It independently replays every retained balance input, the first accepted 15-force window and its 30 Hz cadence, and reconstructs intervention currentness, custody, guard timing, acceptance and archive evidence. Currentness and accuracy are assessed separately.

`integrations/arena/native_source_workflow_audit_v1.py` adds the actual imported SDK pins, frozen source/input copies, native body properties and units, per-job loading and guard readbacks, source dispatches, monitored contacts and selected-world reset isolation. It requires four complete scientifically valid reference episodes. Every qualification flag is masked on a missing or failed required check. An optional exact outer owner record additionally requires the retained preterminal host observations and matching terminal supervisor/child generations.

After an actual run, use the pinned native interpreter from the repository root:

```python
from pathlib import Path
from integrations.arena.native_source_workflow_audit_v1 import audit

root = Path.cwd()
result = audit(
    root / "reports/<actual-source-workflow>",
    root,
    owner_record=root / "reports/<actual-owned-launch>/launch.json",
)
```

The runner's in-process assessment cannot qualify its own still-running outer supervisor; that flag remains false until a separate postterminal assessment. A failed native run must retain its original output and failure. A later source-only reread cannot upgrade it.

The targeted tests use hand-authored evidence and adversarial mutations. The separate report `reports/native-source-independent-preflight-001/assessment.json` independently rereads two real retained source records: 3.0122 g and 3.1658 g, 4.31146103 J and 13.71296025 J, and 18,517 and 16,669 raw curve rows. It explicitly qualifies no native execution or new measurement.

This reference assessor does not establish actual model control, model-selected recovery, comparative rehearsal benefit, new material response, constitutive fidelity, empirical validation or RL training. Those require their own actual executions and independent evidence.
