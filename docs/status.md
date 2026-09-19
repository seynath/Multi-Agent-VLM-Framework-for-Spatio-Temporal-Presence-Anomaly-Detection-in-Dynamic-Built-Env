# Status

Living snapshot. Update the date whenever the “Now” column changes.

**As of:** 2026-09-20  
**Current stage:** Stage 1 complete enough to demo; Stage 2 not started  
**How to run:** `make start` → UI http://localhost:5173 · API http://localhost:8000/health

| Lane | Meaning |
|---|---|
| **Shipped** | In the repo and exercisable |
| **Now** | Next work if you sit down today |
| **Next** | Immediately after Now; still Stage 1 close-out or Stage 2 start |
| **Later** | Stage 3+; do not start until earlier exit criteria pass |
| **Blocked** | Waiting on a key, eval, or a prior stage |

## Shipped

- Stage 0 skeleton: schemas, graph, Postgres world/decision/trace tables, structlog
- Stage 1 mock supervisor + operator console
- S01–S05 gold labels on the authored pack (C2, C4, C6, C5 verification, negative)
- Local-dev Makefile; Compose is Postgres-only (host port `55432`)

## Now

1. With keys in `.env`, recreate nothing extra (Makefile loads root `.env`). Run **S04** and confirm Trace → `jev` is **called**. Run **S01** and confirm Jev is **skipped** and the note is from OpenRouter, not the stub.
2. If S04 still shows `skipped_reason: missing_typesafe_api_key`, the process was started before the keys were saved — stop `make start` and start it again.

## Next

1. Author ~10 more Suite A scenarios (target 20), including a **C7** illegal path if not already covered.
2. Run the RQ1 ablation (`POST /runs/{id}/adjudicator` with `rules` | `jev` | `llm`) and record call count / action agreement in a table — no invented F1.
3. Only then start Stage 2: folder of stills → Perception JSON → existing policy/Jev path.

## Later

Stages 3–6: tracking, live layout demo polish, optional Isaac Sim, ethics-gated pilot. See [roadmap](roadmap.md).

## Blocked / watch

- Jev and OpenRouter do nothing useful until `TYPESAFE_API_KEY` and `OPENROUTER_API_KEY` are in `.env` **and** the local API was started after those values were set.
- Do not treat C5 as a hidden-intruder detector.
- Do not start Isaac Sim until Stage 1–2 exit criteria in the implementation plan Appendix B.
