SHELL := /bin/bash
.DEFAULT_GOAL := help

ROOT := $(abspath $(dir $(lastword $(MAKEFILE_LIST))))
VENV := $(ROOT)/backend/.venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
UVICORN := $(VENV)/bin/uvicorn
PYTEST := $(VENV)/bin/pytest
LOCAL_DATABASE_URL := postgresql+psycopg://presence:presence@127.0.0.1:55432/presence

.PHONY: help install install-backend install-frontend db migrate backend frontend start down down-v test eval-rq1 eval-stage2 eval-rubric eval-stage5 eval-rq5 eval-baseline2 eval-baseline3 eval-vad-stress eval-count50 clips sequences stills-count50

help:
	@echo "Presence operator (local API/UI, Docker Postgres)"
	@echo ""
	@echo "  make install    Create backend venv, pip install, npm install"
	@echo "  make start      Start Postgres, then API + UI (one terminal)"
	@echo "  make db         Start Postgres 18 in Docker and wait until healthy"
	@echo "  make migrate    Alembic upgrade + seed"
	@echo "  make backend    Migrate, then uvicorn on :8000 with reload"
	@echo "  make frontend   Vite operator UI on :5173"
	@echo "  make down       Stop Postgres (keep data)"
	@echo "  make down-v     Stop Postgres and delete the volume"
	@echo "  make test       Run backend pytest"
	@echo "  make eval-rq1   Write docs/eval/rq1-ablation.md (dev) and rq1-heldout.md (no F1)"
	@echo "  make eval-stage2 Write docs/eval/stage2-detector.md (person counts, no F1)"
	@echo "  make eval-rubric Write docs/eval/rq4-rubric.md (human n/20, no F1, no invented scores)"
	@echo "  make eval-stage5 Write docs/eval/stage5-sequences.md (multi-cam C2/C5/C7, no F1)"
	@echo "  make eval-rq5   Write docs/eval/rq5-vad-baseline.md (generic VAD vs rules, no F1)"
	@echo "  make eval-baseline2 Write docs/eval/baseline2-detector-rules.md (detector+rules, no VLM, no F1)"
	@echo "  make eval-baseline3 Write docs/eval/baseline3-single-agent.md (one LLM with tools, no F1)"
	@echo "  make eval-vad-stress Write docs/eval/vad-perception-stress.md (construct gap, no F1, no corpus download)"
	@echo "  make eval-count50 Write docs/eval/count50-detector.md (50-still counts, no F1; ≥80% only if earned)"
	@echo "  make clips      Write 4-frame synthetic clips under data/clips/"
	@echo "  make sequences  Write 8-frame multi-camera sequences under data/sequences/"
	@echo "  make stills-count50 Write 50 local occupancy stills under data/stills/count50/"
	@echo "  make sequences  Write 8-frame multi-camera sequences under data/sequences/"
	@echo ""
	@echo "UI  http://localhost:5173"
	@echo "API http://localhost:8000/health"
	@echo "DB  127.0.0.1:55432 (Docker Postgres; avoids a host Postgres on 5432/5433)"

install: install-backend install-frontend

install-backend: $(UVICORN)

install-frontend: $(ROOT)/frontend/node_modules

$(VENV)/bin/python:
	python3 -m venv $(VENV)

$(UVICORN): $(ROOT)/backend/requirements.txt | $(VENV)/bin/python
	$(PIP) install -r $(ROOT)/backend/requirements.txt

$(ROOT)/frontend/node_modules:
	cd $(ROOT)/frontend && npm install

db:
	docker compose -f $(ROOT)/docker-compose.yml up -d --wait --remove-orphans postgres

migrate: db install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(VENV)/bin/alembic upgrade head && \
	$(PY) -m app.seed

backend: migrate
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(UVICORN) app.main:app --reload --host 0.0.0.0 --port 8000

frontend: install-frontend
	cd $(ROOT)/frontend && npm run dev -- --host 0.0.0.0 --port 5173

start: db
	$(MAKE) -j2 backend frontend

down:
	docker compose -f $(ROOT)/docker-compose.yml down --remove-orphans

down-v:
	docker compose -f $(ROOT)/docker-compose.yml down --remove-orphans -v

test: install-backend
	cd $(ROOT)/backend && $(PYTEST) -q

eval-rq1: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_rq1

eval-stage2: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_stage2

eval-rubric: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_rubric

eval-stage5: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_stage5

eval-rq5: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_rq5

eval-baseline2: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_baseline2

eval-baseline3: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_baseline3

eval-vad-stress: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_vad_stress

eval-count50: install-backend
	cd $(ROOT)/backend && \
	set -a && [ -f $(ROOT)/.env ] && . $(ROOT)/.env; set +a && \
	export DATABASE_URL="$(LOCAL_DATABASE_URL)" CONFIG_DIR="$(ROOT)/configs" && \
	$(PY) -m app.eval_count50

clips: install-backend
	$(PY) $(ROOT)/backend/scripts/make_clips.py

sequences: install-backend
	$(PY) $(ROOT)/backend/scripts/make_sequences.py

stills-count50: install-backend
	$(PY) $(ROOT)/backend/scripts/make_count50.py
