"""IEEE Baseline 3: one LLM with graph, residual, and policy text. No supervisor.

Eval-only. Does not call the specialist policy engine. Does not call Jev.
"""
from __future__ import annotations

import json
from typing import Any

from app.config import settings
from app.logging import log
from app.spatial.graph import apply_patch, graph_from_config, load_yaml, snapshot

ALLOWED_ACTIONS = {"alert", "no_alert", "needs_review"}
ALLOWED_CONFLICTS = {
    "none",
    "C1_role_zone",
    "C2_schedule_presence",
    "C3_access_policy",
    "C4_residual_presence",
    "C5_vision_residual_disagreement",
    "C6_dynamic_layout",
    "C7_path_conflict",
}

INSTRUCTIONS = (
    "You are a single-agent presence-conflict monitor. "
    "You have the same tools as the proposed system: the scene, the occupant's role, "
    "the schedule windows, the zone policy YAML, residual events, and the current graph. "
    "There is no specialist policy engine and no supervisor. Apply the building policy yourself. "
    "C5_vision_residual_disagreement is verification of vision–residual disagreement, "
    "not a hidden-intruder claim. Do not invent a person's name or identity. "
    "Reply with exactly two tokens: action conflict_type. "
    "action is alert OR no_alert OR needs_review. "
    "conflict_type is none OR C1_role_zone OR C2_schedule_presence OR C3_access_policy "
    "OR C4_residual_presence OR C5_vision_residual_disagreement OR C6_dynamic_layout "
    "OR C7_path_conflict. No other text."
)


def _fail_safe(reason: str, *, called: bool) -> dict[str, Any]:
    return {
        "action": "needs_review",
        "conflict_type": None,
        "called": called,
        "skipped": reason,
    }


def compact_graph(scenario: dict[str, Any]) -> dict[str, Any]:
    cfg = load_yaml(settings.config_dir / "zones.yaml")
    g, _ = apply_patch(graph_from_config(cfg), scenario.get("graph_patch") or {})
    snap = snapshot(g)
    nodes = {
        zone: {
            "access_roles": attrs.get("access_roles"),
            "status": attrs.get("status"),
            "temporary": attrs.get("temporary"),
        }
        for zone, attrs in (snap.get("nodes") or {}).items()
    }
    edges = [
        {"from": e.get("from"), "to": e.get("to"), "blocked": bool(e.get("blocked"))}
        for e in (snap.get("edges") or [])
    ]
    return {"nodes": nodes, "edges": edges}


def policy_yaml_text() -> str:
    path = settings.config_dir / "policies.yaml"
    return path.read_text() if path.is_file() else ""


def build_prompt(scenario: dict[str, Any]) -> str:
    residual = scenario.get("residual") or []
    body = {
        "scene_text": scenario.get("scene_text") or "",
        "time": scenario.get("time"),
        "role": scenario.get("role"),
        "from_zone": scenario.get("from_zone"),
        "to_zone": scenario.get("to_zone"),
        "residual_events": residual,
        "graph": compact_graph(scenario),
        "schedule_and_zone_policy_yaml": policy_yaml_text(),
    }
    return f"{INSTRUCTIONS}\nContext:\n{json.dumps(body, indent=2, default=str)}"


def _chat():
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.openrouter_api_key,
        model=settings.openrouter_model,
        temperature=0,
    )


def _parse_reply(raw: str) -> tuple[str, str] | None:
    tokens = [t.strip(".,;:`'\"") for t in (raw or "").split() if t.strip(".,;:`'\"")]
    if len(tokens) < 2:
        return None
    action = tokens[0].lower()
    conflict = tokens[1]
    if action not in ALLOWED_ACTIONS:
        return None
    if conflict not in ALLOWED_CONFLICTS:
        return None
    return action, conflict


def score(scenario: dict[str, Any]) -> dict[str, Any]:
    """One LLM call. Never runs the specialist policy engine."""
    if not settings.openrouter_api_key:
        return _fail_safe("missing_openrouter_api_key", called=False)
    prompt = build_prompt(scenario)
    try:
        llm = _chat()
        msg = llm.invoke(prompt)
        raw = msg.content if isinstance(msg.content, str) else ""
        parsed = _parse_reply(raw)
        if parsed is None:
            log.warning("single_agent_unparsed", raw=raw[:200])
            return _fail_safe("unparsed", called=True)
        action, conflict = parsed
        log.info("single_agent", action=action, conflict=conflict)
        return {
            "action": action,
            "conflict_type": None if conflict == "none" else conflict,
            "called": True,
            "skipped": "",
        }
    except Exception as exc:  # noqa: BLE001
        log.warning("single_agent_failed", error=str(exc))
        return _fail_safe(f"error:{exc.__class__.__name__}", called=True)
