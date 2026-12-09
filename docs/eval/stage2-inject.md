# Stage 2 v1 — inject perception JSON

Not an accuracy table. Records how occupancy reaches the Stage 1 graph.

| Path | When | Occupancy source |
|---|---|---|
| Mock | Suite A `S01–S20` | `scene_text` people heuristic |
| Fixture | `I01–I04` in tests and default runs | `perception_fixture` in the scenario JSON |
| Live VLM | scenario has `image_path` and **no** fixture; OpenRouter key present | Perception agent JSON (`PERCEPTION_MODE=detector_vlm` default, or `detector` / `vlm_full`) |

Camera-to-zone is [`configs/cameras.yaml`](../../configs/cameras.yaml). VLM `zone_guess` is overwritten from that table.

Gold labels for I01–I04 (fixture injection):

| ID | Expected conflict | Expected action | Jev |
|---|---|---|---|
| I01 | C2_schedule_presence | alert | skipped |
| I02 | C5_vision_residual_disagreement | needs_review | called |
| I03 | none | no_alert | skipped |
| I04 | C3_access_policy | alert | skipped |

Fail-safe: missing key, missing still, or unparsed JSON → `people=[]` (never invent a person). Residual-only then stays C5 `needs_review`.

Do not report F1 from this pack.
