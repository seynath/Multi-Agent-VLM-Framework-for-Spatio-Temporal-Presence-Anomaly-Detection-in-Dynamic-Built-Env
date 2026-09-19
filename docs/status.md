# Status

Living snapshot. Update the date whenever the “Now” column changes.

**As of:** 2026-09-20  
**Current stage:** Stage 1 close-out done on the development pack; Stage 2 not started  
**How to run:** `make start` → UI http://localhost:5173 · API http://localhost:8000/health

| Lane | Meaning |
|---|---|
| **Shipped** | In the repo and exercisable |
| **Now** | Next work if you sit down today |
| **Next** | Immediately after Now |
| **Later** | Stage 3+; do not start until earlier exit criteria pass |
| **Blocked** | Waiting on a key, eval, or a prior stage |

## Shipped

- Stage 0 + Stage 1 operator stack (mocked scenes, rules first, Jev on ambiguous cases, OpenRouter notes)
- Live-key check: S04 Jev **called** + `needs_review`; S01 Jev **skipped** + C2 alert
- Suite A **S01–S20** including C7 path conflicts
- C6 = announced `close_edge`; C7 = missing / illegal hop on the current graph
- LLM adjudicator on ambiguous cases only (`make eval-rq1`)
- RQ1 development-pack table: [docs/eval/rq1-ablation.md](eval/rq1-ablation.md) — actions/call counts, **not** F1

## Now

Start **Stage 2**: folder of still images → Perception JSON (no real names) → inject into the existing spatial/policy/Jev path. Residual sensors stay mocked.

## Next

- Camera-to-zone calibration table (manual)
- Confirm policy conflicts still fire when VLM JSON replaces `scene_text`
- Held-out Suite A split before claiming Jev vs rules vs LLM on accuracy–cost

## Later

Stages 3–6: tracking, live layout demo polish, optional Isaac Sim, ethics-gated pilot. See [roadmap](roadmap.md).

## Blocked / watch

- Do not treat C5 as a hidden-intruder detector.
- Do not report F1 from the development pack ablation.
- Do not start Isaac Sim until Stage 1–2 exit criteria in the implementation plan Appendix B.
