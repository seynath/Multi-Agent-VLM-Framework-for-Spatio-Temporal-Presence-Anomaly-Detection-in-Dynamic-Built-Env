# Status

Living snapshot. Update the date whenever the “Now” column changes.

**As of:** 2026-09-20  
**Current stage:** Stage 4 v2 (human explanation rubric)  
**How to run:** `make start` → UI http://localhost:5173 · API http://localhost:8000/health

| Lane | Meaning |
|---|---|
| **Shipped** | In the repo and exercisable |
| **Now** | Next work if you sit down today |
| **Next** | Immediately after Now |
| **Later** | Stage 5+; do not start until earlier exit criteria pass |
| **Blocked** | Waiting on a key, eval, or a prior stage |

## Shipped

- Stage 0–3 operator stack (rules first, Jev on ambiguous cases, stills, clips, residual bus)
- **Jev kept** as an operator decision (gating + fail-safe), not because held-out accuracy beat rules. No F1.
- Suite A frozen **dev S01–S10** / **held-out S11–S20**
- Stage 4 v1: live graph patches, version playback, L01/L02 RQ2 before/after — [eval/stage4-layout.md](eval/stage4-layout.md)
- Stage 4 v2: human 1–5 explanation rubric (RQ4); Jev citation-check is auxiliary — [eval/rq4-rubric.md](eval/rq4-rubric.md)

## Now

- Webcam / 50-image count eval (optional Stage 2 leftovers)
- Stage 5A cheap high-fidelity sim (Isaac only if Appendix B)

## Next

Ethics-gated Stage 6 pilot. Do not start Isaac Sim until Appendix B.

## Later

Stages 5–6: optional Isaac Sim, ethics-gated pilot. See [roadmap](roadmap.md).

## Blocked / watch

- Do not treat C5 as a hidden-intruder detector.
- Do not report F1. Do not retune on held-out IDs.
- Do not start Isaac Sim until Appendix B in the implementation plan.
- Role is a hypothesis, not a biometric / legal identity.
