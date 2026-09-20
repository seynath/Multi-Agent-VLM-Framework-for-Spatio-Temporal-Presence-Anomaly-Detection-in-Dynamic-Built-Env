# Baseline 3: single agent with tools (no supervisor)

Generated: 2026-09-20T13:24Z

Frozen **S01–S20** (`configs/eval/splits.yaml`). Do not retune RQ1. One LLM sees scene, role, schedule, zone policy YAML, residual events, and the patched graph. It does **not** call the specialist policy engine or Jev. This is **not** RQ1 `adjudicator=llm` (that path still runs rules first). This table is **not** an F1 result. This is **not** IEEE campus-scale RQ5.

C5 is vision–residual disagreement / verification, not a hidden-intruder claim.

| Scenario | Expected conflict | Expected action | rules action | B3 action | B3 conflict | B3 skip |
|---|---|---|---|---|---|---|
| S01_after_hours_lab | C2_schedule_presence | alert | alert | alert | C2_schedule_presence | — |
| S02_cleared_room_residual | C4_residual_presence | alert | alert | alert | C4_residual_presence | — |
| S03_temporary_event_boundary | C6_dynamic_layout | alert | alert | alert | C7_path_conflict | — |
| S04_residual_only | C5_vision_residual_disagreement | needs_review | needs_review | needs_review | C5_vision_residual_disagreement | — |
| S05_negative_authorized | none | no_alert | no_alert | no_alert | — | — |
| S06_after_hours_lab_b | C2_schedule_presence | alert | alert | alert | C2_schedule_presence | — |
| S07_temporary_server_partition | C6_dynamic_layout | alert | alert | alert | C7_path_conflict | — |
| S08_contractor_server_room | C1_role_zone | alert | alert | alert | C1_role_zone | — |
| S09_access_denied_lab | C3_access_policy | alert | alert | alert | C1_role_zone | — |
| S10_negative_supervisor_after_hours | none | no_alert | no_alert | no_alert | — | — |
| S11_path_lab_a_to_lab_b | C7_path_conflict | alert | alert | alert | C7_path_conflict | — |
| S12_path_storage_to_office | C7_path_conflict | alert | alert | alert | C6_dynamic_layout | — |
| S13_unknown_role_lab | none | needs_review | needs_review | needs_review | C1_role_zone | — |
| S14_residual_unhealthy_sensor | C5_vision_residual_disagreement | needs_review | needs_review | needs_review | C5_vision_residual_disagreement | — |
| S15_cleared_lab_b | C4_residual_presence | alert | alert | needs_review | C5_vision_residual_disagreement | — |
| S16_negative_visitor_lobby | none | no_alert | no_alert | no_alert | — | — |
| S17_negative_contractor_storage | none | no_alert | no_alert | no_alert | — | — |
| S18_after_hours_office | C2_schedule_presence | alert | alert | alert | C2_schedule_presence | — |
| S19_visitor_office | C3_access_policy | alert | alert | alert | C1_role_zone | — |
| S20_contractor_server_after_hours | C1_role_zone | alert | alert | alert | C3_access_policy | — |

## Counts

- Scenarios: 20
- Exact **action** agreement with gold: rules 20/20, Baseline 3 19/20
- Exact **conflict type** agreement with gold: Baseline 3 12/20
- Budget: one LLM call per scenario when the OpenRouter key is present.

Missing OpenRouter key, timeout, or unparsed tokens → fail-safe `needs_review`. Scores are never invented. Do not report F1.
