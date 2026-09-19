# Roadmap

Staged delivery copied from the [implementation plan](presence-anomaly-implementation-plan.md) §7, with **repo status** attached. This is the backlog of *what we still have to build*. It is not a results table.

| Stage | Intent | Status |
|---|---|---|
| 0 Foundations | Repo, schemas, graph, stub supervisor | **Shipped** (2026-09-20) |
| 1 Text-only reasoning | Mock scenes, rules first, Jev on ambiguous cases, operator UI | **Shipped** (2026-09-20) — 20 Suite A cases; RQ1 **dev-pack** table only |
| 2 VLM perception | Images → structured JSON into the Stage 1 graph | **Not started** |
| 3 Tracking + residual fusion | Tracks over time, C5 fusion with real residual events | **Not started** |
| 4 Dynamic layout demo | Live graph edits, playback, operator loop polish | **Partial** — console + patch API exist; live edit/playback not done |
| 5 Higher-fidelity sim | Public video / cheap 3D first; Isaac Sim only if gated | **Not started** (optional) |
| 6 Real-world pilot | Ethics-gated | **Not started** |

## Stage 1 close-out (before Stage 2)

- [x] 20 labelled Suite A scenarios
- [x] Explicit C7 path-conflict scenario
- [x] RQ1 ablation recorded on the **development** pack (rules vs Jev vs LLM); see [eval/rq1-ablation.md](eval/rq1-ablation.md)
- [x] Human spot-check of OpenRouter notes on S01 and S04 (zone, rule, evidence; C5 not a hidden person)
- [ ] Keep or drop Jev using accuracy–cost on a **held-out** split — do not claim this until measured

## Stage 2 — next major build

- Image ingest (folder of frames; webcam optional)
- Perception agent: forced JSON, no real names
- Camera-to-zone table (manual)
- Residual sensors still mocked
- Exit: policy conflicts still fire when VLM JSON replaces `scene_text`

## Stage 3

- Tracker (ByteTrack / BoT-SORT)
- Role as hypothesis, not biometrics
- Residual event bus + C5 fusion
- Short clips, not full days

## Stage 4

- Operator adds/removes a temporary zone during a session
- Graph version playback at a given tick
- Explanation rubric scores (human, not only Jev citation)

## Stage 5–6

Only after 1–4. Isaac Sim requires the Appendix B gate (stable Stage 1–2, GPU time, someone to own the USD scene).

## Research questions (from the proposal)

Track these on the roadmap; they are not all Stage 1 work.

| ID | Question | Earliest stage |
|---|---|---|
| RQ1 | Does Jev beat rules-only / LLM on ambiguous cases at lower cost? | 1 close-out |
| RQ2 | Do dynamic graph updates change decisions on the same visuals? | 4 |
| RQ3 | Residual + vision vs vision-only for missed occupancy | 3 |
| RQ4 | Are explanations faithful and actionable? | 1 (notes) + 4 (rubric) |
| RQ5 | Multi-agent + policy vs generic VAD prompt | 2–4 |
