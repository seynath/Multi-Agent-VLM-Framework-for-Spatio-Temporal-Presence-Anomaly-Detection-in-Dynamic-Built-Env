# Changelog

All notable delivery for this repository. Format follows [Keep a Changelog](https://keepachangelog.com/). Dates are completion dates, not paper results.

The research claims and staged design stay in the [implementation plan](presence-anomaly-implementation-plan.md). This file only records **what landed in the repo**.

## [Unreleased]

### Planned next (see [status](status.md))

- Stage 2: VLM perception on stills, injected into the existing supervisor
- Held-out Suite A split before any accuracy–cost claim for Jev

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
