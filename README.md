# Presence-conflict operator

Mocked scenes, stills, 4-frame clips, and 8-frame multi-camera sequences into a versioned zone graph. Deterministic policy first; Jev kept on ambiguous cases (gating/cost, not held-out accuracy). OpenRouter explanations. Operator UI. Local webcam still preview only (no public stream, no MinIO, no face recognition).

Postgres 18 runs in Docker. The API and operator UI run on the host.

## Tracking

| Document | Role |
|---|---|
| [docs/prd.md](docs/prd.md) | Product requirements — problem, users, scope, success |
| [docs/changelog.md](docs/changelog.md) | What we built (shipped) |
| [docs/status.md](docs/status.md) | What we are doing now |
| [docs/roadmap.md](docs/roadmap.md) | What we still have to build |
| [docs/eval/rq1-ablation.md](docs/eval/rq1-ablation.md) | RQ1 **development** (S01–S10) actions/call counts (not F1) |
| [docs/eval/rq1-heldout.md](docs/eval/rq1-heldout.md) | RQ1 **held-out** (S11–S20) actions/call counts (not F1) |
| [docs/eval/stage2-inject.md](docs/eval/stage2-inject.md) | How stills/fixtures inject into the Stage 1 graph |
| [docs/eval/stage2-detector.md](docs/eval/stage2-detector.md) | YOLO vs VLM person counts on synthetic stills (not F1) |
| [docs/eval/stage4-layout.md](docs/eval/stage4-layout.md) | RQ2 same occupancy, different graph version (not F1) |
| [docs/eval/rq4-rubric.md](docs/eval/rq4-rubric.md) | RQ4 human 1–5 scores n/20 (citation auxiliary, not F1) |
| [docs/eval/stage5-sequences.md](docs/eval/stage5-sequences.md) | Stage 5A multi-cam sequences C2/C5/C7 (not F1, not public VAD) |
| [docs/eval/rq5-vad-baseline.md](docs/eval/rq5-vad-baseline.md) | Baseline 1 generic VAD prompt vs rules on S01–S20 (not F1) |
| [docs/eval/baseline2-detector-rules.md](docs/eval/baseline2-detector-rules.md) | Baseline 2 detector/tracks + rules on I/T/V (not F1, not 50-image) |
| [docs/eval/baseline3-single-agent.md](docs/eval/baseline3-single-agent.md) | Baseline 3 one LLM with graph/residual/policy (not F1) |
| [docs/eval/vad-perception-stress.md](docs/eval/vad-perception-stress.md) | Public VAD construct gap on U01–U03 + S01/S09 (not F1, corpora not downloaded) |
| [docs/ethics.md](docs/ethics.md) | Stage 6 ethics pack: consent, deletion, dual-use (no capture, not IRB approval) |
| [docs/path.md](docs/path.md) | Correct stack: YOLO → VLM JSON → policy C1–C7; Jev leftovers only; V01–V03 sim now; Isaac later |
| [docs/eval/count50-detector.md](docs/eval/count50-detector.md) | 50-still person counts vs YOLO/VLM (not F1; ≥80% only if earned) |
| [docs/presence-anomaly-implementation-plan.md](docs/presence-anomaly-implementation-plan.md) | Technical design and stage exit criteria |

## Run

```bash
cp .env.example .env
# Optional: set OPENROUTER_API_KEY and TYPESAFE_API_KEY. The stack runs without them (rules + needs_review stubs).
make install
make start
```

- UI: http://localhost:5173
- API: http://localhost:8000/health
- Postgres 18: `127.0.0.1:55432` (Docker). Host Postgres on 5432/5433 is left alone.

`make start` brings up Postgres, migrates, then runs uvicorn and Vite in one terminal. For two terminals:

```bash
make db
make backend    # terminal 1
make frontend   # terminal 2
```

`make help` lists all targets. `make down` stops Postgres and keeps data.

Open the operator console, run S01–S05 (mock), I01–I04 (stills), T01–T03 (clips), R01–R03 (residual), L01–L02 (layout), and V01–V03 (multi-camera sim). See [docs/path.md](docs/path.md). On Live graph, close CORRIDOR_1→LOBBY then re-run L01 or V03 (C7) or clear LAB_A then re-run L02 (C4). Gold labels assume the seed layout. Inspect version playback, score the last-run note on the five 1–5 rubric axes (citation-check is auxiliary), dismiss an alert, and open the trace.

## Keys

See `.env.example`. Do not commit secrets. Keep keys in `.env` only.

| Variable | Required | Role |
|---|---|---|
| `DATABASE_URL` | set by Makefile to localhost | Postgres 18 |
| `OPENROUTER_API_KEY` | no | LLM operator notes and optional live still perception |
| `OPENROUTER_VISION_MODEL` | no | Vision model for stills |
| `PERCEPTION_MODE` | no | Live stills without a fixture: `detector_vlm` (default; YOLO then VLM crops), `detector`, `vlm_full` |
| `YOLO_WEIGHTS` | no | Ultralytics weights (default `yolov8n.pt`) |
| `TYPESAFE_API_KEY` | no | Jev on unknown / C5 only |
| `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | no | LangSmith traces |

## Tests

```bash
make test
make eval-rq1
make eval-stage2
make eval-rubric
make eval-stage5
make eval-rq5
make eval-baseline2
make eval-baseline3
make eval-vad-stress
make eval-count50
```
