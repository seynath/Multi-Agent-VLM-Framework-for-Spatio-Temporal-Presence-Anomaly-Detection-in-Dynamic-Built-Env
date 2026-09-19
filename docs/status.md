# Status

Living snapshot. Update the date whenever the “Now” column changes.

**As of:** 2026-09-20  
**Current stage:** Stage 3 v1 (clips + tracks); residual event bus not started  
**How to run:** `make start` → UI http://localhost:5173 · API http://localhost:8000/health

| Lane | Meaning |
|---|---|
| **Shipped** | In the repo and exercisable |
| **Now** | Next work if you sit down today |
| **Next** | Immediately after Now |
| **Later** | Stage 4+; do not start until earlier exit criteria pass |
| **Blocked** | Waiting on a key, eval, or a prior stage |

## Shipped

- Stage 0–2 operator stack (rules first, Jev on ambiguous cases, stills + YOLO boxes)
- **Jev kept** as an operator decision (gating + fail-safe on S04/S13/S14), not because held-out accuracy beat rules. No F1.
- Suite A frozen **dev S01–S10** / **held-out S11–S20**
- Stage 3 v1: 4-frame clips T01–T03; track IDs persist across frames; last-frame occupancy

## Now

Residual event bus + C5 fusion on clips (`vibration_detected`, `door_opened`, `badge_scan`, `zone_cleared`). Residual JSON on scenarios stays until that bus exists.

## Next

- Webcam / 50-image count eval (optional Stage 2 leftovers)
- Stage 4 live graph edit + playback

## Later

Stages 4–6: layout demo polish, optional Isaac Sim, ethics-gated pilot. See [roadmap](roadmap.md).

## Blocked / watch

- Do not treat C5 as a hidden-intruder detector.
- Do not report F1. Do not retune on held-out IDs.
- Do not start Isaac Sim until Appendix B in the implementation plan.
- Role is a hypothesis, not a biometric / legal identity.
