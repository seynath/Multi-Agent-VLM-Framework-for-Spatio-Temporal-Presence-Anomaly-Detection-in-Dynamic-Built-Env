# Status

Living snapshot. Update the date whenever the “Now” column changes.

**As of:** 2026-09-20  
**Current stage:** Stage 5A v1 + correct path (YOLO → VLM JSON → policy; Jev leftovers only) + Baselines 1–3 + VAD perception stress + ethics pack + 50-still count pack  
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
- Stage 5A v1: multi-camera sequences V01–V03 (C2 / C5 / C7) — [eval/stage5-sequences.md](eval/stage5-sequences.md)
- Baseline 1: generic VAD prompt vs rules on frozen S01–S20 — [eval/rq5-vad-baseline.md](eval/rq5-vad-baseline.md) (not F1; not IEEE campus RQ5)
- Local webcam still preview (`GET /cameras`, `POST /perception/webcam`, operator Webcam view). Preview only; no Suite A gold drift.
- Baseline 2: detector/tracks occupancy + rules, no VLM — [eval/baseline2-detector-rules.md](eval/baseline2-detector-rules.md) (not F1; not 50-image ≥80%)
- Baseline 3: single LLM with graph/residual/policy YAML — [eval/baseline3-single-agent.md](eval/baseline3-single-agent.md) (not F1; not RQ1 retune)
- Public VAD perception stress: unusual-but-permitted U01–U03 vs ordinary-but-prohibited S01/S09 — [eval/vad-perception-stress.md](eval/vad-perception-stress.md) (not F1; not AUC; corpora not downloaded)
- Stage 6 ethics pack — [ethics.md](ethics.md) (consent + deletion; no capture; not IRB approval)
- 50-still person-count pack — [eval/count50-detector.md](eval/count50-detector.md) (not F1; vlm_full 50/50 synthetic; detector 12/50; ≥80% photograph gate not claimed)
- Correct path — [path.md](path.md) (YOLO → VLM JSON → policy C1–C7; Jev leftovers only; V01–V03 is the current sim)

## Now

- Stage 2 ≥80% detector/photograph count gate is **not** claimed. Consented webcam stills can replace `data/stills/count50/`. IRB / institutional approval before any Stage 6 recording. Do not start Isaac.

## Later

Stages 5–6: optional Isaac Sim, ethics-gated pilot. See [roadmap](roadmap.md).

## Blocked / watch

- Do not treat C5 as a hidden-intruder detector.
- Do not report F1. Do not retune on held-out IDs.
- Do not start Isaac Sim until Appendix B in the implementation plan.
- Role is a hypothesis, not a biometric / legal identity.
