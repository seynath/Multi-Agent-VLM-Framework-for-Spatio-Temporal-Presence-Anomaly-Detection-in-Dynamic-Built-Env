# Product requirements

**Product:** Presence-conflict operator  
**Type:** Research prototype (not a production access-control product)  
**Status:** Stage 0–5A v1 (Jev kept; live graph; human rubric; multi-camera sequences; Baselines 1–3; VAD perception stress; ethics pack; 50-still count pack; local webcam still preview)  
**Owner:** research implementation  
**Related:** [implementation plan](presence-anomaly-implementation-plan.md), [IEEE draft](ieee-paper-first-sections.md), [ethics pack](ethics.md), [correct path](path.md)

This document states *what the system is for* and *what “done” means*. Delivery tracking lives in [changelog](changelog.md), [status](status.md), and [roadmap](roadmap.md).

---

## Problem

Generic video anomaly detection looks for unusual motion (running, fighting, loitering). This project detects **contextual presence conflicts**: a person is where policy, schedule, clearance, or the current layout says they should not be.

Operators need a typed conflict (C1–C7), evidence IDs, and a short note. They must not get an invented identity or a “hidden intruder” claim from a residual sensor alone.

## Users

| Role | Need |
|---|---|
| Facility / security operator | Run a scenario, see the zone graph, accept or dismiss an alert, inspect which agents ran |
| Researcher | Reproduce labels, ablate rules vs Jev vs LLM, collect traces for the paper |

There is no SSO, no production badge system, and no live camera requirement in Stage 1.

## In scope

- Versioned spatial graph (zones, clearance, temporary edges)
- Deterministic policy in code (`after_hours`, roles, blocked transitions)
- Hard policy hits never call Jev
- Occupancy is structured JSON (YOLO then VLM on crops by default); policy names C1–C7; Jev is not a caption classifier
- Jev (`jev-latest`) only on `unknown`, exception notes, or C5 vision–residual disagreement
- OpenRouter LLM operator notes; Jev citation check after the note
- Fail-safe: missing key, timeout, or low confidence → `needs_review`
- Scripted scenario pack with gold labels
- Operator console: scenarios, graph, alerts, traces, local webcam still preview

## Out of scope (until later stages)

- Public webcam streaming (local capture stills only)
- Isaac Sim / real-world pilot (Stages 5–6)
- MinIO evidence frames, Redis, auth/SSO

## Success criteria (Stage 1)

- One command starts Postgres (Docker) plus local API and UI (`make start`)
- Suite A S01–S20 match gold labels (C1–C7 plus negatives); C5 is verification, not a hidden person
- C6 is announced layout (`close_edge`); C7 is a missing / illegal hop on the current graph
- Trace shows Jev skipped on hard hits; Jev and LLM run only on `unknown` / C5
- RQ1 development-pack table records actions and call counts, not F1
- Operator can dismiss an alert
- Stack still runs if OpenRouter / TypeSafe keys are absent

## Non-goals

- Face recognition or legal identity
- Claiming calibrated Jev thresholds without a held-out eval
- Treating C5 as a hidden-person detection
- Stage 6 recordings before IRB / institutional approval
