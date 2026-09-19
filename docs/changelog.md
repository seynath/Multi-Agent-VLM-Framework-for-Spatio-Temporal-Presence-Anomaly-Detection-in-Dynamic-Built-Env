# Changelog

All notable delivery for this repository. Format follows [Keep a Changelog](https://keepachangelog.com/). Dates are completion dates, not paper results.

The research claims and staged design stay in the [implementation plan](presence-anomaly-implementation-plan.md). This file only records **what landed in the repo**.

## [Unreleased]

### Planned next (see [status](status.md))

- Run S01 / S04 with live OpenRouter and TypeSafe keys; confirm Jev is called only on C5
- Expand Suite A toward 20 labelled scenarios; add an explicit C7 path-conflict case
- RQ1 ablation on the same scenarios: `rules` vs `jev` vs `llm` (API already exists)
- Stage 2: VLM perception on stills, injected into the existing supervisor

## [0.1.0] — 2026-09-20

Stage 0 foundations + Stage 1 text-only operator stack.

### Added

- Docker Postgres 18 only; local FastAPI and Vite via `make start` / `make backend` / `make frontend`
- Eight-zone NetworkX graph from `configs/zones.yaml`, versioned snapshots in Postgres
- Deterministic policy engine (`after_hours` in code) from `configs/policies.yaml`
- LangGraph tick: `ingest_mock → spatial → policy → anomaly_rules → optional Jev → explanation → citation check`
- Jev gating: hard `prohibited` / `permitted` occupancy never calls TypeSafe; C5 and `unknown` may
- OpenRouter explanations (stub note if the key is missing)
- Ten scripted scenarios (S01–S10): residual, after-hours, temporary edge, access-denied, negatives
- Operator UI: scenarios, live graph, alert accept/dismiss, node timeline
- Unit tests for policy hard-hits, graph patches, “hard hit never calls Jev”, expected labels
- IEEE first-sections draft and Jev placement notes in `docs/`

### Known gaps vs the Stage 1 plan

- Scenario pack is 10 cases, not 20–40
- Held-out Suite A accuracy/cost for Jev vs rules is **not** measured yet
- Live graph *patches* exist as an API; the UI does not yet add/remove zones during a run (Stage 4)
- No image/VLM ingest
