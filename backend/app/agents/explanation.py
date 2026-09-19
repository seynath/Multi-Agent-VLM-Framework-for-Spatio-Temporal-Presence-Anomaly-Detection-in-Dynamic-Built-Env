from __future__ import annotations

import os
from typing import Any

from app.config import settings
from app.logging import log


def configure_langsmith() -> None:
    if settings.langchain_tracing_v2.lower() == "true" and settings.langchain_api_key:
        os.environ["LANGCHAIN_TRACING_V2"] = "true"
        os.environ["LANGCHAIN_API_KEY"] = settings.langchain_api_key
        os.environ["LANGCHAIN_PROJECT"] = settings.langchain_project


def explain(decision: dict[str, Any], world: dict[str, Any]) -> str:
    configure_langsmith()
    zone = decision.get("zone")
    conflict = decision.get("conflict_type") or "none"
    action = decision.get("action")
    evidence = decision.get("evidence") or []
    ids = ", ".join(e.get("id", "") for e in evidence) or "none"
    stub = (
        f"Zone {zone}. Decision `{action}` for {conflict}. "
        f"Policy result is {decision.get('policy_result')}. Evidence: {ids}."
    )
    if not settings.openrouter_api_key:
        return stub

    try:
        from langchain_openai import ChatOpenAI

        llm = ChatOpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=settings.openrouter_api_key,
            model=settings.openrouter_model,
            temperature=0,
        )
        prompt = (
            "Write a short operator note (3 sentences max) for a building presence-conflict system. "
            "Cite only these facts. Do not invent a person's name or identity.\n"
            f"zone={zone}\naction={action}\nconflict={conflict}\n"
            f"policy={decision.get('policy_result')}\n"
            f"after_hours={world.get('after_hours')}\n"
            f"clearance={world.get('clearance_active')}\n"
            f"scene={world.get('scene_summary')}\n"
            f"evidence={evidence}\n"
            "If action is needs_review, say occupancy is unresolved and recommend verification. "
            "If C5, do not claim a hidden intruder."
        )
        msg = llm.invoke(prompt)
        text = msg.content if isinstance(msg.content, str) else stub
        log.info("llm_explanation", chars=len(text))
        return text.strip()
    except Exception as exc:  # noqa: BLE001
        log.warning("llm_explanation_failed", error=str(exc))
        return stub
