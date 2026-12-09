# Roadmap

Staged delivery copied from the [implementation plan](presence-anomaly-implementation-plan.md) §7, with **repo status** attached. This is the backlog of *what we still have to build*. It is not a results table.


| Stage                        | Intent                                                        | Status                                                                       |
| ---------------------------- | ------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| 0 Foundations                | Repo, schemas, graph, stub supervisor                         | **Shipped** (2026-09-20)                                                     |
| 1 Text-only reasoning        | Mock scenes, rules first, Jev on ambiguous cases, operator UI | **Shipped** (2026-09-20) — Jev **kept** (gating/cost, not held-out accuracy) |
| 2 VLM perception             | Images → structured JSON into the Stage 1 graph               | **v2 shipped** (2026-09-20) — inject + YOLO boxes + crop VLM; no 50-image F1 |
| 3 Tracking + residual fusion | Tracks over time, C5 fusion with real residual events         | **v2 shipped** (2026-09-20) — clips + residual bus; no live PIR              |
| 4 Dynamic layout demo        | Live graph edits, playback, operator loop polish              | **v2 shipped** (2026-09-20) — edit + playback + human rubric                 |
| 5 Higher-fidelity sim        | Public video / cheap 3D first; Isaac Sim only if gated        | **v1 shipped** (2026-09-20) — multi-cam sequences; no Isaac                  |
| 6 Real-world pilot           | Ethics-gated                                                  | **Not started**                                                              |




## Stage 1 close-out (before Stage 2)

- [x] 20 labelled Suite A scenarios
- [x] Explicit C7 path-conflict scenario
- [x] RQ1 ablation recorded on the **development** pack (S01–S10); see [eval/rq1-ablation.md](eval/rq1-ablation.md)
- [x] Human spot-check of OpenRouter notes on S01 and S04 (zone, rule, evidence; C5 not a hidden person)
- [x] Held-out split recorded (S11–S20); see [eval/rq1-heldout.md](eval/rq1-heldout.md)
- [x] Keep Jev — **decision** (hard-hit skip + fail-safe on ambiguous cases). Held-out accuracy did not distinguish rules/Jev/LLM. Not an F1 claim.



## Stage 2 — next major build

- [x] Image ingest (folder of frames; webcam optional — webcam not in v1)
- [x] Perception agent: forced JSON, no real names
- [x] Camera-to-zone table (manual)
- [x] Residual sensors still mocked
- [x] Exit: policy conflicts still fire when perception JSON replaces `scene_text` (I01–I04 fixtures)
- [x] Optional person detector, then VLM on crops
- [x] Larger still pack / person-count check (not F1) — [eval/stage2-detector.md](eval/stage2-detector.md)
- [x] Webcam (optional; local still preview only)
- [ ] 50-image count eval at ≥80% — pack scored ([eval/count50-detector.md](eval/count50-detector.md)); vlm_full 50/50 on synthetic figures; detector 12/50; **not** claimed for photographs

See [eval/stage2-inject.md](eval/stage2-inject.md) and [eval/stage2-detector.md](eval/stage2-detector.md).

## Stage 3

- [x] Tracker (IoU; ByteTrack when Ultralytics `track` is available)
- [x] Role as hypothesis, not biometrics (`unknown` / `role_from_access_log` / `same_track_as_before`)
- [x] Short clips, not full days (T01–T03, 4 frames; last-frame occupancy)
- [x] Residual event bus + C5 fusion



## Stage 4

- [x] Operator adds/removes a temporary zone during a session
- [x] Graph version playback at a given tick
- [x] Explanation rubric scores (human, not only Jev citation)



## Stage 5–6

- [x] Cheap multi-camera sequences with known zone map (V01–V03) — [eval/stage5-sequences.md](eval/stage5-sequences.md) — **current sim**; see [path.md](path.md)
- [x] Public VAD as perception stress test only (not a primary metric) — [eval/vad-perception-stress.md](eval/vad-perception-stress.md)
- [x] Stage 6 ethics pack (consent + deletion; no capture) — [ethics.md](ethics.md)
- [ ] Isaac Sim / Omniverse — Appendix B gate only (ingest adapter; same policy+Jev split; not a caption classifier)
- [ ] Stage 6 recordings (IRB-gated)

Only after 1–4. Isaac Sim requires the Appendix B gate (stable Stage 1–2, GPU time, someone to own the USD scene).

## Research questions (from the proposal)

Track these on the roadmap; they are not all Stage 1 work.


| ID  | Question                                                         | Earliest stage         |
| --- | ---------------------------------------------------------------- | ---------------------- |
| RQ1 | Does Jev beat rules-only / LLM on ambiguous cases at lower cost? | 1 close-out            |
| RQ2 | Do dynamic graph updates change decisions on the same visuals?   | 4                      |
| RQ3 | Residual + vision vs vision-only for missed occupancy            | 3                      |
| RQ4 | Are explanations faithful and actionable?                        | 1 (notes) + 4 (rubric) |
| RQ5 | Multi-agent + policy vs generic VAD prompt | 2–4 — Baseline 1 [eval/rq5-vad-baseline.md](eval/rq5-vad-baseline.md); Baseline 2 [eval/baseline2-detector-rules.md](eval/baseline2-detector-rules.md); Baseline 3 [eval/baseline3-single-agent.md](eval/baseline3-single-agent.md); perception stress [eval/vad-perception-stress.md](eval/vad-perception-stress.md); IEEE campus-scale RQ5 is not these tables |


