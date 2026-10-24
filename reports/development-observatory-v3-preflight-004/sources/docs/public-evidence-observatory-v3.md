# Observable evidence state and action effects

V3 adds a typed, reusable public receipt-effect projection and a CFPS evidence
state adapter. It changes no scientific task, model prompt, command, policy,
source dataset or running experiment. Existing V1/V2 source and services remain
unchanged. The renderer is a read-only operator view.

| Actual receipt | Operator effect | Evidence meaning |
|---|---|---|
| No step receipt yet | Pending | Counts are unknown, not zero |
| `refused_*` | Refused | A completed model call did not produce an accepted operation |
| Accepted with explicit `cached:true` and all zero deltas | Cached read | No new acquisition or preparation |
| Accepted with a positive observed evidence delta | New evidence | Declared units and provenance still matter |
| Accepted with no new evidence and no cache flag | Accepted, no new evidence | Includes derived analysis; not labelled as a cached acquisition |
| Accepted with incomplete evidence deltas | Accepted, effects unknown | Missing values are never presented as zero |

The generic receipt projection retains observed outcome, cache flag, actual
resource/evidence deltas and whitelisted source identifiers. Missing deltas stay
unknown. Contradictory cached/refused positive deltas fail closed. This is a data
contract, not a policy or action recommendation. Other instrument domains need
an explicit adapter for their own receipt semantics.

The CFPS state projection reads the actor's actual recorded public observation:
encoded post-step Gym observations or decoded pre-decision observations. It
never infers acquired evidence from a requested command. The view distinguishes
conditioning observations from acquired target controls and recipes, displays
the actual budget unit, and separates reported source groups/well values from
fresh preparations. Unknown independent lysate replicate count remains unknown.
No candidate ranking, hidden scorer field, inferred concentration unit or next
action is added.

Source DOI/revision, source member/hash/line/well identifiers and the exact
before-decision/after-step basis remain inspectable. A selected actor changing
between two reads refuses the mixed snapshot. New display receipts use
`observatory-public-projection-receipt-2`, hash their own displayed body and bind
the original source inputs. Private evaluator payloads are never served.
Integrity remains unresolved until the strict audit binds the displayed actor;
a selected `recommend` command is not a supported final conclusion.

For a fresh separately owned observer:

```bash
python3 -S scripts/serve_development_observatory_v3.py \
  --catalog reports/development-observatory-catalog-002/catalog.json \
  --output reports/MY-FRESH-EVIDENCE-VIEW --port 8809
```

Inspect existing port/owner identities first and use a fresh output directory.
The service copies/hashes the selected catalog, all imported observer modules,
the typed projection and all V1/V2/V3 assets. Held-source changes refuse requests.
It binds loopback and exposes no experiment/model/physics launch controls. Its
native room remains an explicitly separate recorded reference.
