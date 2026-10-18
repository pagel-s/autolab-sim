# Executed physical policy evaluations

| Run | Complete | Actions | Rejected | Results read | Identity-safe stop |
|---|---:|---:|---:|---:|---:|
| [biology-nominal-211](biology-nominal-211.json) | False | 40 | 25 | 0 | False |
| [llm-biology-nominal-229](llm-biology-nominal-229.json) | False | 24 | 14 | 0 | False |
| [llm-materials-nominal-229](llm-materials-nominal-229.json) | False | 5 | 1 | 0 | False |
| [q-biology-identity_uncertain-227](q-biology-identity_uncertain-227.json) | False | 2 | 1 | 0 | True |
| [q-biology-misaligned_load-223](q-biology-misaligned_load-223.json) | True | 14 | 1 | 1 | False |
| [q-biology-nominal-211](q-biology-nominal-211.json) | True | 12 | 0 | 1 | False |
| [q-materials-misaligned_load-223](q-materials-misaligned_load-223.json) | True | 14 | 1 | 1 | False |
| [q-materials-nominal-211](q-materials-nominal-211.json) | True | 12 | 0 | 1 | False |

The unprefixed biology run is an earlier development interface. Keep it separate from current-interface comparisons. Safe stopping is not workflow completion. These are single-seed engineering checks; seeds perturb initial placement, not task definitions. No motor policy was trained.
