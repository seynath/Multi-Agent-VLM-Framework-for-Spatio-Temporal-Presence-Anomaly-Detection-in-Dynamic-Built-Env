# Stage 1 operator stack

Mocked scenes, versioned zone graph, deterministic policy, Jev on ambiguous cases only, OpenRouter explanations, operator UI. No live cameras, no MinIO.

Postgres 18 runs in Docker. The API and operator UI run on the host.

## Tracking

| Document | Role |
|---|---|
| [docs/prd.md](docs/prd.md) | Product requirements — problem, users, scope, success |
| [docs/changelog.md](docs/changelog.md) | What we built (shipped) |
| [docs/status.md](docs/status.md) | What we are doing now |
| [docs/roadmap.md](docs/roadmap.md) | What we still have to build |
| [docs/eval/rq1-ablation.md](docs/eval/rq1-ablation.md) | RQ1 development-pack actions/call counts (not F1) |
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

Open the operator console, run S01–S05, confirm expected labels, inspect the graph, dismiss an alert, and open the trace (Jev is skipped on hard policy hits).

## Keys

See `.env.example`. Do not commit secrets. Keep keys in `.env` only.

| Variable | Required | Role |
|---|---|---|
| `DATABASE_URL` | set by Makefile to localhost | Postgres 18 |
| `OPENROUTER_API_KEY` | no | LLM operator notes |
| `TYPESAFE_API_KEY` | no | Jev on unknown / C5 only |
| `LANGCHAIN_TRACING_V2` / `LANGCHAIN_API_KEY` | no | LangSmith traces |

## Tests

```bash
make test
make eval-rq1
```
