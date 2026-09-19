# RQ1 adjudicator ablation (development)

Generated: 2026-09-19T19:28Z

Split: **dev S01–S10** (frozen in `configs/eval/splits.yaml`). Used while designing Suite A. Same filtered state for Jev and LLM. Hard policy hits skip both models. This table is **not** an F1 result.

| Scenario | Expected conflict | Expected action | rules action | jev action | jev called | llm action | llm called | jev skip |
|---|---|---|---|---|---|---|---|---|
| S01_after_hours_lab | C2_schedule_presence | alert | alert | alert | no | alert | no | hard_hit |
| S02_cleared_room_residual | C4_residual_presence | alert | alert | alert | no | alert | no | hard_hit |
| S03_temporary_event_boundary | C6_dynamic_layout | alert | alert | alert | no | alert | no | hard_hit |
| S04_residual_only | C5_vision_residual_disagreement | needs_review | needs_review | needs_review | yes | needs_review | yes | — |
| S05_negative_authorized | none | no_alert | no_alert | no_alert | no | no_alert | no | hard_hit |
| S06_after_hours_lab_b | C2_schedule_presence | alert | alert | alert | no | alert | no | hard_hit |
| S07_temporary_server_partition | C6_dynamic_layout | alert | alert | alert | no | alert | no | hard_hit |
| S08_contractor_server_room | C1_role_zone | alert | alert | alert | no | alert | no | hard_hit |
| S09_access_denied_lab | C3_access_policy | alert | alert | alert | no | alert | no | hard_hit |
| S10_negative_supervisor_after_hours | none | no_alert | no_alert | no_alert | no | no_alert | no | hard_hit |

## Counts

- Scenarios: 10
- Exact **action** agreement with gold: rules 10/10, jev 10/10, llm 10/10
- Exact **conflict type** agreement with gold: rules 10/10, jev 10/10, llm 10/10
- Jev calls (adjudicator=jev): 1 (S04_residual_only)
- LLM calls (adjudicator=llm): 1
- Jev calls on hard hits: 0 (must be 0)

Missing API keys show as skipped (`missing_typesafe_api_key` / `missing_openrouter_api_key`) with fail-safe `needs_review` on ambiguous cases.
