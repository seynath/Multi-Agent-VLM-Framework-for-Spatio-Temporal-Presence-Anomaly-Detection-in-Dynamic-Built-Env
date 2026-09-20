# Public VAD perception stress (construct gap)

Generated: 2026-09-20T17:26Z

Authored scenes only. UCF-Crime, XD-Violence, and ShanghaiTech **were not downloaded** and are **not** gold. This table is **not** an F1 result. This is **not** frame-level AUC. This is **not** IEEE campus-scale RQ5. Do not retune RQ1.

Unusual-but-permitted (U01–U03): presence gold is `no_alert`; a generic VAD prompt is built to flag running, fighting, or loitering. Ordinary-but-prohibited (S01, S09): presence gold is `alert`; the same motion can look visually ordinary.

| Scenario | Kind | Expected conflict | Expected action | rules action | VAD action | VAD skip |
|---|---|---|---|---|---|---|
| U01_unusual_authorized_run | unusual_permitted | none | no_alert | no_alert | alert | — |
| U02_unusual_visitor_lobby_fight | unusual_permitted | none | no_alert | no_alert | alert | — |
| U03_unusual_contractor_storage_loiter | unusual_permitted | none | no_alert | no_alert | alert | — |
| S01_after_hours_lab | ordinary_prohibited | C2_schedule_presence | alert | alert | no_alert | — |
| S09_access_denied_lab | ordinary_prohibited | C3_access_policy | alert | alert | no_alert | — |

## Counts

- Scenarios: 5 (unusual permitted 3, ordinary prohibited 2)
- Exact **action** agreement with gold: rules 5/5
- VAD `alert` on unusual-but-permitted (construct false alert): 3/3
- VAD `no_alert` on ordinary-but-prohibited (construct miss): 2/2
- VAD cannot name C1–C7. Public VAD corpora were not ingested.

Missing OpenRouter key, timeout, or unparsed token → fail-safe `needs_review`. Scores are never invented. Do not report F1. Do not report AUC.
