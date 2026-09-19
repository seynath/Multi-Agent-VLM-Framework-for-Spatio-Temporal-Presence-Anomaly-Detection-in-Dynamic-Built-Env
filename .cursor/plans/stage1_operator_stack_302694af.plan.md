---
name: Stage1 Operator Stack
overview: "Build a Dockerized Stage 0+1 research prototype: FastAPI + Postgres 18 + LangGraph supervisor (rules first, Jev on ambiguous cases, OpenRouter explanations), and a React/Vite/shadcn operator UI to run mocked scenarios, inspect the spatial graph, and review alerts. Skip MinIO and live cameras until Stage 2."
todos:
  - id: backend-foundation
    content: Scaffold Docker Compose, FastAPI+Alembic+Postgres 18, Pydantic schemas, seed zones/policies, structlog
    status: completed
  - id: langgraph-stage1
    content: "Implement LangGraph tick: mock ingest, spatial graph, deterministic policy, conditional Jev, OpenRouter explanation, citation check"
    status: completed
  - id: scenarios-api-tests
    content: Add scenario pack, run/alert/graph APIs, unit tests for hard-hit gating
    status: completed
  - id: frontend-console
    content: "Build Vite React shadcn operator UI: scenarios, graph, alerts, traces"
    status: completed
  - id: browser-verify
    content: Verify docker compose up and the S01–S05 operator flow in the browser
    status: completed
isProject: false
---

# Stage 1 operator stack

Greenfield repo (docs only today). First slice is **Stage 0 + Stage 1**: mocked scenes, versioned zone graph, deterministic policy, Jev only on ambiguous cases, OpenRouter LLM explanations, operator UI. No webcam, no VLM perception, no MinIO (no evidence frames yet).

Architecture:

```mermaid
flowchart LR
  ui[React_Vite_shadcn] --> api[FastAPI]
  api --> pg[Postgres_18]
  api --> graph[LangGraph_Supervisor]
  graph --> policy[Policy_Rules]
  policy -->|hard_hit| explain[OpenRouter_LLM]
  policy -->|ambiguous| jev[Jev_SystemOne]
  jev --> explain
  explain --> cite[Jev_Citation_Check]
  graph -.-> langsmith[LangSmith_optional]
```

## Repo layout

Root of [Research2](/Users/seynaththenura/Downloads/Projects/Research2):

- `docker-compose.yml` — `postgres:18`, `backend`, `frontend`
- `backend/` — FastAPI, SQLAlchemy 2, Alembic, LangGraph, structlog
- `frontend/` — Vite + React + TypeScript + Tailwind + shadcn/ui
- `configs/` — `zones.yaml`, `policies.yaml`, `scenarios/*.json`
- `.env.example` — `DATABASE_URL`, `OPENROUTER_API_KEY`, `TYPESAFE_API_KEY`, optional `LANGSMITH_API_KEY` / `LANGCHAIN_TRACING_V2`
- Keep existing [`docs/`](docs/) unchanged except no extra markdown unless a short `README.md` is required to run the stack

**Not in this slice:** MinIO, Redis, Isaac Sim, live cameras, auth/SSO, production access-control.

## Backend

**Data (Postgres 18 + SQLAlchemy 2 + Alembic)**

- `episodes` — scenario runs
- `graph_versions` — versioned zone graph snapshots + changelog
- `world_states` — JSONB tick state
- `decisions` / `alerts` — structured C1–C7 output, evidence IDs, accept/dismiss
- `traces` — per-node logs (agent, inputs/outputs, latency, whether Jev was called)

**Domain (from the implementation plan)**

- Pydantic schemas matching perception/anomaly contracts in [`docs/presence-anomaly-implementation-plan.md`](docs/presence-anomaly-implementation-plan.md)
- NetworkX spatial graph: 8 zones seeded from `configs/zones.yaml`
- Deterministic policy service: hours, roles, clearance, temporary edges from `configs/policies.yaml` — compute `after_hours` in **code**
- Hard hit (`supported` occupancy + `prohibited`/`permitted`) **never** calls Jev
- Jev (`typesafe-sdk`, `jev-latest`) only on `unknown` / exception notes / C5 disagreement, using the filtered state already specified in plan §3.5
- Fail-safe: missing key, timeout, or low confidence → `needs_review`
- Explanation via LangChain ChatOpenAI-compatible client pointed at OpenRouter; then Jev citation check
- LangGraph supervisor: `ingest_mock → spatial → policy → anomaly_rules → (optional jev) → explanation → citation_check`
- structlog JSON logs with `episode_id` / `tick_id`; LangSmith tracing enabled only if env vars are set

**API (minimal)**

- `GET /health`
- `GET /graph` current versioned graph
- `POST /graph/patches` clearance / temporary zone / close edge (announced edits)
- `GET /scenarios` and `POST /runs` start a scripted episode
- `GET /runs/{id}` state, decision, explanation, trace
- `POST /alerts/{id}/review` accept | dismiss
- `POST /runs/{id}/adjudicator` `{rules, jev, llm}` for the RQ1 ablation later

Seed **10 scenarios** covering Appendix A plus extras: 2 residual, 2 after-hours, 2 temporary-zone, 2 access-denied, 2 negatives.

**Tests:** policy hard-hits, graph versioning, “hard hit never calls Jev” (mock TypeSafe), scenario expected labels.

## Frontend

Vite + latest stable React + TS + shadcn (Sidebar, Table, Badge, Card, Dialog, Tabs). Operator console, not a marketing landing page:

1. **Scenarios** — list + Run; show expected vs actual decision
2. **Live graph** — zones, occupancy, clearance, temporary edges
3. **Alert console** — type, zone, evidence IDs, explanation, citation-check, accept/dismiss
4. **Trace** — node timeline (which agents ran; Jev skipped vs called)

If OpenRouter/Jev keys are absent, UI still runs rules-only and shows `needs_review` / stub explanation rather than crashing.

## Docker + run

- `docker compose up --build` starts Postgres 18, Alembic migrate, seed, API, Vite UI
- Backend healthcheck waits on Postgres
- Document required keys in `.env.example` only; never commit secrets

## Done when

- One command brings the stack up
- Running S01–S05 in the UI produces the Appendix A expected labels for hard rules (C2, C4, C6, C5-as-verification, negative)
- Trace shows Jev skipped on hard hits
- Browser pass: run a scenario, see graph + alert + dismiss, inspect trace
