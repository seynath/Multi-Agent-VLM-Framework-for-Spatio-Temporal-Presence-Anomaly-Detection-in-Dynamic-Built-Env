"""Generic visual-anomaly baseline. No policy, graph, residual, or conflict type."""
from __future__ import annotations

from typing import Any

from app.config import settings
from app.logging import log

ALLOWED_ACTIONS = {"alert", "no_alert", "needs_review"}

# Instruction text must stay free of policy / graph / role / schedule wording.
INSTRUCTIONS = (
    "You see this indoor scene description. "
    "Decide if anything is visually unusual (running, fighting, loitering, or unusual motion). "
    "Do not use building rules, floor plans, or access lists. "
    "Reply with exactly one token: alert OR no_alert OR needs_review. No other text.\n"
    "Scene:"
)


def build_prompt(scene_text: str) -> str:
    return f"{INSTRUCTIONS}\n{(scene_text or '').strip()}"


def _fail_safe(reason: str, *, called: bool) -> dict[str, Any]:
    return {
        "action": "needs_review",
        "conflict_type": None,
        "called": called,
        "skipped": reason,
    }


def _chat():
    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=settings.openrouter_api_key,
        model=settings.openrouter_model,
        temperature=0,
    )


def score(scene_text: str) -> dict[str, Any]:
    """Vision-only unusual/not. Never returns a C1–C7 label."""
    if not settings.openrouter_api_key:
        return _fail_safe("missing_openrouter_api_key", called=False)
    prompt = build_prompt(scene_text)
    try:
        llm = _chat()
        msg = llm.invoke(prompt)
        raw = msg.content if isinstance(msg.content, str) else ""
        token = raw.strip().split()[0].lower().strip(".,;:`'\"") if raw.strip() else ""
        if token not in ALLOWED_ACTIONS:
            log.warning("vad_baseline_unparsed", raw=raw[:200])
            return _fail_safe("unparsed", called=True)
        log.info("vad_baseline", action=token)
        return {
            "action": token,
            "conflict_type": None,
            "called": True,
            "skipped": "",
        }
    except Exception as exc:  # noqa: BLE001
        log.warning("vad_baseline_failed", error=str(exc))
        return _fail_safe(f"error:{exc.__class__.__name__}", called=True)
