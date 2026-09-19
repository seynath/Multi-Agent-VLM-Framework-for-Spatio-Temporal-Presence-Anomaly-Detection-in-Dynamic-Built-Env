# RQ1 adjudicator ablation

Generated: 2026-09-19T19:01Z

Suite A scripted scenarios. Same filtered state for Jev and LLM. Hard policy hits skip both models. This table is **not** an F1 result.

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
| S11_path_lab_a_to_lab_b | C7_path_conflict | alert | alert | alert | no | alert | no | hard_hit |
| S12_path_storage_to_office | C7_path_conflict | alert | alert | alert | no | alert | no | hard_hit |
| S13_unknown_role_lab | none | needs_review | needs_review | needs_review | yes | needs_review | yes | — |
| S14_residual_unhealthy_sensor | C5_vision_residual_disagreement | needs_review | needs_review | needs_review | yes | needs_review | yes | — |
| S15_cleared_lab_b | C4_residual_presence | alert | alert | alert | no | alert | no | hard_hit |
| S16_negative_visitor_lobby | none | no_alert | no_alert | no_alert | no | no_alert | no | hard_hit |
| S17_negative_contractor_storage | none | no_alert | no_alert | no_alert | no | no_alert | no | hard_hit |
| S18_after_hours_office | C2_schedule_presence | alert | alert | alert | no | alert | no | hard_hit |
| S19_visitor_office | C3_access_policy | alert | alert | alert | no | alert | no | hard_hit |
| S20_contractor_server_after_hours | C1_role_zone | alert | alert | alert | no | alert | no | hard_hit |

## Counts

- Scenarios: 20
- Exact **action** agreement with gold: rules 20/20, jev 20/20, llm 20/20
- Exact **conflict type** agreement with gold: rules 20/20, jev 20/20, llm 20/20
- Jev calls (adjudicator=jev): 3
- LLM calls (adjudicator=llm): 3
- Jev calls on hard hits: 0 (must be 0)

Missing API keys show as skipped (`missing_typesafe_api_key` / `missing_openrouter_api_key`) with fail-safe `needs_review` on ambiguous cases.
