# RQ1 adjudicator ablation (held-out)

Generated: 2026-09-19T19:28Z

Split: **held_out S11–S20** (frozen in `configs/eval/splits.yaml`). Frozen after Suite A design. Do not retune on these IDs. Hard policy hits skip both models. This table is **not** an F1 result.

| Scenario | Expected conflict | Expected action | rules action | jev action | jev called | llm action | llm called | jev skip |
|---|---|---|---|---|---|---|---|---|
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

- Scenarios: 10
- Exact **action** agreement with gold: rules 10/10, jev 10/10, llm 10/10
- Exact **conflict type** agreement with gold: rules 10/10, jev 10/10, llm 10/10
- Jev calls (adjudicator=jev): 2 (S13_unknown_role_lab, S14_residual_unhealthy_sensor)
- LLM calls (adjudicator=llm): 2
- Jev calls on hard hits: 0 (must be 0)

**Keep/drop Jev:** insufficient to drop or keep Jev on accuracy—all three adjudicators match gold. Cost is call counts on S13/S14 only. Do not report F1.

Missing API keys show as skipped (`missing_typesafe_api_key` / `missing_openrouter_api_key`) with fail-safe `needs_review` on ambiguous cases.
