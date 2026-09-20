# Baseline 2: detector + rules (no VLM)

Generated: 2026-09-20T06:45Z

I01–I04, T01–T03, V01–V03. Occupancy from detector boxes or last-frame tracks; same deterministic policy as the proposed stack. No VLM. `adjudicator=rules` (no Jev). This table is **not** an F1 result. This is **not** the 50-image ≥80% count gate.

Default operator runs keep fixtures so Suite B/C/D gold cannot drift. This eval clones each scenario and drops `perception_fixture` / `tracks_fixture`. YOLO on synthetic stick figures may count 0 — empty `people` is fail-safe, not an occupant.

Suite A (S01–S20) is out of this table (no boxes; rules-only is RQ1).

| Scenario | Expected conflict | Expected action | proposed action | proposed people | B2 action | B2 conflict | B2 people | B2 boxes | B2 skip | occupancy mismatch |
|---|---|---|---|---|---|---|---|---|---|---|
| I01_image_after_hours_lab | C2_schedule_presence | alert | alert | 1 | no_alert | none | 0 | 0 | — | — |
| I02_image_residual_empty | C5_vision_residual_disagreement | needs_review | needs_review | 0 | needs_review | C5_vision_residual_disagreement | 0 | 0 | — | — |
| I03_image_authorized_lab | none | no_alert | no_alert | 1 | no_alert | none | 0 | 0 | — | yes |
| I04_image_visitor_office | C3_access_policy | alert | alert | 1 | no_alert | none | 0 | 0 | — | — |
| T01_clip_after_hours_lab | C2_schedule_presence | alert | alert | 1 | no_alert | none | 0 | 0 | — | — |
| T02_clip_empty_residual | C5_vision_residual_disagreement | needs_review | needs_review | 0 | needs_review | C5_vision_residual_disagreement | 0 | 0 | — | — |
| T03_clip_authorized_with_residual | none | no_alert | no_alert | 1 | needs_review | C5_vision_residual_disagreement | 0 | 0 | — | — |
| V01_sequence_after_hours_lab | C2_schedule_presence | alert | alert | 1 | no_alert | none | 0 | 0 | — | — |
| V02_sequence_empty_residual | C5_vision_residual_disagreement | needs_review | needs_review | 0 | needs_review | C5_vision_residual_disagreement | 0 | 0 | — | — |
| V03_sequence_corridor_to_lobby | none | no_alert | no_alert | 1 | no_alert | none | 0 | 0 | — | yes |

## Counts

- Scenarios: 10
- Exact **action** agreement with gold: proposed (fixtures) 10/10, Baseline 2 5/10
- Action agrees but occupancy differs (accidental agreement): 2

Do not report F1. Do not retune RQ1. Do not claim ≥80% person-count from stick figures.
