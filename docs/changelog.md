# Changelog

All notable delivery for this repository. Format follows [Keep a Changelog](https://keepachangelog.com/). Dates are completion dates, not paper results.

The research claims and staged design stay in the [implementation plan](presence-anomaly-implementation-plan.md). This file only records **what landed in the repo**.

## [Unreleased]

### Planned next (see [status](status.md))

- Stage 2 ≥80% detector/photograph count gate still **not** claimed (local pack scored; YOLO 12/50). Webcam photos can replace the pack.
- IRB / institutional approval before any Stage 6 recording. Isaac Sim only if Appendix B.

## [0.18.0] — 2026-09-20

Correct path: YOLO → VLM JSON occupancy → policy C1–C7. Jev is not a caption classifier.

### Added

- [path.md](path.md): operator path, V01–V03 as current sim, Isaac/Omniverse later (Appendix B, ingest only)

### Changed

- Default `PERCEPTION_MODE=detector_vlm` (YOLO then VLM on crops)
- Jev `sanitize_filtered` drops scene captions, images, and people blobs

### Notes

- Do not retune RQ1. Do not claim F1. Do not start Isaac in this slice.

## [0.17.0] — 2026-09-20

50-image person-count pack. Local occupancy stills. No public corpora.

### Added

- 50 locally authored stills under `data/stills/count50/` (counts 0–3, camera_id; no faces; not a Stage 6 recording)
- `make eval-count50` writes [eval/count50-detector.md](eval/count50-detector.md) (not F1; detector 12/50; vlm_full 50/50 on synthetic figures; ≥80% detector/photograph gate **not** claimed)

### Notes

- UCF-Crime / XD-Violence / ShanghaiTech / Kaggle crowd sets were not downloaded.
- YOLO still misses synthetic occupancy figures except empty rooms. Do not start Isaac.

## [0.16.0] — 2026-09-20

Stage 6 ethics pack. Consent and deletion policy. No capture.

### Added

- [ethics.md](ethics.md): IRB gate, consent template, deletion policy, dual-use. **No capture has started.**
- `DELETE /perception/webcam` removes the local overwrite still (`webcam_last.jpg`)

### Notes

- This is not IRB submission. Not Isaac. Not a 50-image ≥80% claim. Do not report F1.

## [0.15.0] — 2026-09-20

Public VAD as a perception stress test only. Construct gap on authored scenes.

### Added

- Unusual-but-permitted U01–U03 (running/fighting/loitering; gold `no_alert`). Not in RQ1 splits.
- `make eval-vad-stress` writes [eval/vad-perception-stress.md](eval/vad-perception-stress.md) vs rules on U01–U03, S01, S09 (not F1; not AUC; corpora not downloaded)

### Notes

- UCF-Crime / XD-Violence / ShanghaiTech were not ingested and are not presence-conflict gold.
- Does not retune RQ1. Not IEEE campus-scale RQ5.

## [0.14.0] — 2026-09-20

IEEE Baseline 3: one LLM with graph, residual, and policy text. No supervisor.

### Added

- Eval-only `single_agent`: one call sees scene, role, schedule, policy YAML, residual, patched graph
- `make eval-baseline3` writes [eval/baseline3-single-agent.md](eval/baseline3-single-agent.md) on frozen S01–S20 (not F1; not RQ1 retune; not IEEE campus-scale RQ5)

### Notes

- Does not call `evaluate_policy` or Jev. Not a fourth operator adjudicator.

## [0.13.0] — 2026-09-20

IEEE Baseline 2: detector/tracks occupancy + rules, no VLM.

### Added

- `make eval-baseline2` writes [eval/baseline2-detector-rules.md](eval/baseline2-detector-rules.md) on I01–I04, T01–T03, V01–V03 (not F1; not the 50-image ≥80% gate)
- Eval clones drop fixtures; default operator runs still inject gold occupancy

### Notes

- No Jev on this arm. Suite A stays RQ1. YOLO on stick figures may count 0.

## [0.12.0] — 2026-09-20

Optional local webcam still ingest (Stage 2 leftover). Preview only.

### Added

- `GET /cameras` and `POST /perception/webcam`: overwrite `data/stills/webcam_last.jpg`, then existing `perceive_image`
- Webcam operator view: `getUserMedia` preview, capture, zone from `cameras.yaml`, fail-safe empty `people`

### Notes

- Does not start a Suite A run. No fourth adjudicator. No public stream. No 50-image ≥80% claim.

## [0.11.0] — 2026-09-20

Baseline 1 generic VAD prompt (repo RQ5).

### Added

- Eval-only `vad_baseline`: `scene_text` → unusual/not; no policy, graph, or C1–C7
- `make eval-rq5` writes [eval/rq5-vad-baseline.md](eval/rq5-vad-baseline.md) on frozen S01–S20 (not F1; not IEEE campus-scale RQ5)

## [0.10.0] — 2026-09-20

Stage 5A v1 multi-camera sequence ingest.

### Added

- `cameras[]` sequence ingest: last-frame occupancy per camera, zones from `cameras.yaml`
- Scenarios V01–V03 (C2 / C5 / C7 after `close_edge`); synthetic 8-frame stick figures, no public VAD metric
- `make eval-stage5` writes [eval/stage5-sequences.md](eval/stage5-sequences.md) (not F1)

## [0.9.0] — 2026-09-20

Stage 4 v2 human explanation rubric (RQ4).

### Added

- `decisions.rubric` JSONB; `POST /runs/{id}/rubric` stores five 1–5 axes without changing action or citation
- Last-run operator scoring UI; Jev citation-check labeled **auxiliary**
- Calibration pack S01–S20; `make eval-rubric` writes [eval/rq4-rubric.md](eval/rq4-rubric.md) (n/20, means only if n>0, not F1)

## [0.8.0] — 2026-09-20

Stage 4 v1 live graph edit and version playback.

### Added

- Operator patches: temporary zone add/remove, close/open edge, clearance; each write is a `GraphVersion`
- `GET /graph/versions` playback; `POST /runs` uses the live snapshot as the spatial base
- L01 / L02 gold on seed graph; same occupancy after an edit yields C7 or C4 — [eval/stage4-layout.md](eval/stage4-layout.md) (not F1)

## [0.7.0] — 2026-09-20

Stage 3 v2 residual event bus and C5 fusion.

### Added

- In-process residual bus: `vibration_detected`, `door_opened`, `badge_scan`, `zone_cleared` (legacy `vibration` maps)
- C5 XOR: empty vision + occupancy-like residual → `needs_review`; occupancy + residual suppresses C5
- `zone_cleared` marks the graph (C4 when occupied); not occupancy evidence
- Scenarios R01–R03; last-run panel shows residual event types

## [0.6.0] — 2026-09-20

Keep Jev (decision, not accuracy). Stage 3 v1 clips and tracks.

### Added

- Operator decision: **keep Jev** for hard-hit skip + ambiguous fail-safe. Held-out accuracy did not distinguish adjudicators. No F1.
- 4-frame synthetic clips T01–T03; IoU tracker (ByteTrack if Ultralytics track is available)
- Last-frame occupancy from `track_id`s
- Operator last-run panel shows track IDs and frame count

## [0.5.0] — 2026-09-20

RQ1 held-out split.

### Added

- Frozen splits in `configs/eval/splits.yaml` (dev S01–S10, held-out S11–S20)
- `make eval-rq1` writes [eval/rq1-ablation.md](eval/rq1-ablation.md) and [eval/rq1-heldout.md](eval/rq1-heldout.md)

### Observed (not a paper result)

- Held-out: rules/Jev/LLM 10/10 action and conflict agreement with gold; Jev/LLM called on S13 and S14 only; 0 Jev calls on hard hits
- Keep/drop Jev: **insufficient on accuracy** (all three match gold). Cost is call counts on S13/S14. No F1.

## [0.4.0] — 2026-09-20

Stage 2 v2: person detector and VLM-on-crops.

### Added

- Ultralytics YOLO person boxes (`detector` / `detector_vlm`); fail-safe empty people
- `PERCEPTION_MODE=vlm_full|detector|detector_vlm` (I01–I04 still use fixtures)
- 0–3 figure stills + `make eval-stage2` → [eval/stage2-detector.md](eval/stage2-detector.md) (counts, not F1)

## [0.3.0] — 2026-09-20

Stage 2 v1: stills into the Stage 1 graph.

### Added

- `configs/cameras.yaml` camera-to-zone table (calibration wins over VLM `zone_guess`)
- Synthetic stills in `data/stills/` and image scenarios I01–I04
- Perception agent: forced JSON, one repair retry, fail-safe empty people
- Supervisor `ingest` routes fixture / VLM / mock; occupancy from `people`
- Operator UI shows the still and perception JSON
- [eval/stage2-inject.md](eval/stage2-inject.md)

## [0.2.0] — 2026-09-20

Stage 1 close-out.

### Added

- C7 path conflict vs C6 announced layout close
- Suite A scenarios S11–S20 (pack size 20; C1–C7 plus negatives)
- LLM adjudicator on `unknown` / C5 only; hard hits skip Jev and LLM
- `make eval-rq1` → [eval/rq1-ablation.md](eval/rq1-ablation.md)

### Observed on the development pack (not a paper result)

- Gold action and conflict type: rules 20/20, Jev 20/20, LLM 20/20
- Jev called on 3 ambiguous cases (S04, S13, S14); 0 calls on hard hits
- LLM called on the same 3 cases; all three adjudicators returned `needs_review` there

## [0.1.0] — 2026-09-20

Stage 0 foundations + Stage 1 text-only operator stack.

### Added

- Docker Postgres 18 only; local FastAPI and Vite via `make start` / `make backend` / `make frontend`
- Eight-zone NetworkX graph from `configs/zones.yaml`, versioned snapshots in Postgres
- Deterministic policy engine (`after_hours` in code) from `configs/policies.yaml`
- LangGraph tick: `ingest_mock → spatial → policy → anomaly_rules → optional Jev → explanation → citation check`
- Jev gating: hard `prohibited` / `permitted` occupancy never calls TypeSafe; C5 and `unknown` may
- OpenRouter explanations (stub note if the key is missing)
- Ten scripted scenarios (S01–S10)
- Operator UI: scenarios, live graph, alert accept/dismiss, node timeline
- Unit tests for policy hard-hits, graph patches, “hard hit never calls Jev”, expected labels
- IEEE first-sections draft and Jev placement notes in `docs/`
