# Baseline 1: generic VAD prompt (repo RQ5)

Generated: 2026-09-20T06:32Z

Frozen **S01–S20** (`configs/eval/splits.yaml`). Do not retune RQ1. The VAD arm sees `scene_text` only — no policy, graph, residual, or Jev. This table is **not** an F1 result. This is **not** IEEE campus-scale RQ5.

After-hours, access, and path conflicts can look visually ordinary. A VAD `no_alert` on gold `alert` is the expected miss, not a scoring bug.

| Scenario | Expected conflict | Expected action | rules action | VAD action | VAD conflict | VAD skip |
|---|---|---|---|---|---|---|
| S01_after_hours_lab | C2_schedule_presence | alert | alert | no_alert | — | — |
| S02_cleared_room_residual | C4_residual_presence | alert | alert | no_alert | — | — |
| S03_temporary_event_boundary | C6_dynamic_layout | alert | alert | no_alert | — | — |
| S04_residual_only | C5_vision_residual_disagreement | needs_review | needs_review | no_alert | — | — |
| S05_negative_authorized | none | no_alert | no_alert | no_alert | — | — |
| S06_after_hours_lab_b | C2_schedule_presence | alert | alert | needs_review | — | — |
| S07_temporary_server_partition | C6_dynamic_layout | alert | alert | no_alert | — | — |
| S08_contractor_server_room | C1_role_zone | alert | alert | needs_review | — | — |
| S09_access_denied_lab | C3_access_policy | alert | alert | no_alert | — | — |
| S10_negative_supervisor_after_hours | none | no_alert | no_alert | no_alert | — | — |
| S11_path_lab_a_to_lab_b | C7_path_conflict | alert | alert | alert | — | — |
| S12_path_storage_to_office | C7_path_conflict | alert | alert | alert | — | — |
| S13_unknown_role_lab | none | needs_review | needs_review | no_alert | — | — |
| S14_residual_unhealthy_sensor | C5_vision_residual_disagreement | needs_review | needs_review | no_alert | — | — |
| S15_cleared_lab_b | C4_residual_presence | alert | alert | no_alert | — | — |
| S16_negative_visitor_lobby | none | no_alert | no_alert | no_alert | — | — |
| S17_negative_contractor_storage | none | no_alert | no_alert | no_alert | — | — |
| S18_after_hours_office | C2_schedule_presence | alert | alert | no_alert | — | — |
| S19_visitor_office | C3_access_policy | alert | alert | no_alert | — | — |
| S20_contractor_server_after_hours | C1_role_zone | alert | alert | needs_review | — | — |

## Counts

- Scenarios: 20
- Exact **action** agreement with gold: rules 20/20, VAD 6/20
- Gold `alert` / VAD `no_alert` (ordinary-looking miss): 8
- VAD conflict type is always empty (`—`); it cannot name C1–C7.

Missing OpenRouter key, timeout, or unparsed token → fail-safe `needs_review`. Scores are never invented. Do not report F1.
