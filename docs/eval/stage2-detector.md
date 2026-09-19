# Stage 2 detector vs VLM person counts

Generated: 2026-09-19T19:20Z

Synthetic stills with gold **person counts** only. This table is **not** an F1 result.
YOLO on stick figures may count 0 — record that honestly. Missing keys show as skipped.

| Still | Gold | detector | detector skip | vlm_full | vlm skip | detector_vlm | d+vlm skip |
|---|---|---|---|---|---|---|---|
| lab_a_empty.png | 0 | — | missing_ultralytics | 0 | — | — | missing_ultralytics |
| lab_a_occupied.png | 1 | — | missing_ultralytics | 0 | — | — | missing_ultralytics |
| office_occupied.png | 1 | — | missing_ultralytics | 0 | — | — | missing_ultralytics |
| lab_a_two.png | 2 | — | missing_ultralytics | 0 | — | — | missing_ultralytics |
| lab_a_three.png | 3 | — | missing_ultralytics | 0 | — | — | missing_ultralytics |

## Counts

- Stills: 5
- Exact count agreement with gold (detector): 0/0 comparable
- Exact count agreement with gold (vlm_full): 1/5 comparable
- Exact count agreement with gold (detector_vlm): 0/0 comparable

Comparable rows exclude skipped modes (missing ultralytics / OpenRouter / parse failure).
Do not report F1 from this table.
