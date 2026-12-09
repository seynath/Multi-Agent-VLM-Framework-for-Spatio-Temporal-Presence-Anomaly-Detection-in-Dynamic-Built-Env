"""Jev: next_action on filtered flags only. Not a C1–C7 caption classifier. Never sees images."""
from __future__ import annotations

import time
from typing import Any

from app.config import settings
from app.logging import log


HIGH_STAKES = {"C1_role_zone", "C3_access_policy"}

# Jev must not receive pixels or free-text scene captions.
FORBIDDEN_JEV_KEYS = (
    "scene_text",
    "scene_summary",
    "caption",
    "image",
    "image_path",
    "pixels",
    "people",
)


def sanitize_filtered(filtered: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in filtered.items() if k not in FORBIDDEN_JEV_KEYS}


def _client():
    if not settings.typesafe_api_key:
        return None
    from typesafe_sdk import TypeSafeClient

    return TypeSafeClient(api_key=settings.typesafe_api_key, model="jev-latest")


def should_call_jev(policy_result: str, exceptions: list, residual: list, occupancy_supported: bool) -> bool:
    if policy_result in ("prohibited", "permitted") and not residual:
        return False
    if policy_result == "unknown":
        return True
    if exceptions and policy_result != "prohibited":
        return True
    if residual and not occupancy_supported:
        return True
    return False


def adjudicate(filtered: dict[str, Any]) -> dict[str, Any]:
    started = time.perf_counter()
    filtered = sanitize_filtered(filtered)
    client = _client()
    if client is None:
        action = "needs_review"
        if filtered.get("policy_result") == "unknown" or (
            filtered.get("residual_event") != "none" and filtered.get("occupancy_belief") != "supported"
        ):
            action = "needs_review"
        return {
            "called": False,
            "skipped_reason": "missing_typesafe_api_key",
            "next_action": action,
            "confidence": None,
            "nouls": {},
            "severity": None,
            "latency_ms": (time.perf_counter() - started) * 1000,
        }

    from typesafe_sdk import Choice, Noul, Score

    questions = {
        "next_action": Choice(
            instructions="Given this filtered presence case, what should the supervisor do next?",
            criteria={
                "alert": "Supported policy conflict; notify the operator.",
                "no_alert": "Presence is permitted or not supported; do not alert.",
                "needs_review": "Evidence or permission is too uncertain to act.",
                "request_adjacent_camera": "Another camera could resolve occupancy.",
                "request_clip": "A short clip could resolve occupancy.",
            },
        ),
        "exception_plausible": Noul(
            instructions="Do `exception_notes` plausibly authorize this occupancy?",
        ),
        "evidence_sufficient": Noul(
            instructions="Is the listed evidence enough to support a conflict without more sensors?",
        ),
        "residual_likely_noise": Noul(
            instructions="If a residual event is present, is it more likely noise than occupancy?",
        ),
        "unknown_role_should_not_deny": Noul(
            instructions="If `role_hypothesis` is unknown, should authorization stay unknown rather than denied?",
        ),
        "should_request_verification": Noul(
            instructions=(
                "If vision is empty and residual fired with a healthy sensor, "
                "should the system request verification of possible occupancy "
                "(not declare a hidden person)?"
            ),
        ),
        "severity": Score(
            instructions="How urgently should an operator look at this case?",
            criteria=[
                "Can wait; log only.",
                "Review this shift.",
                "Look now; possible restricted-zone occupancy.",
            ],
        ),
    }

    try:
        with client:
            response = client.system_one(state=filtered, questions=questions)
        choice = response.choices["next_action"]
        action = choice.choice
        confidence = float(choice.confidence)
        floor = settings.jev_confidence_floor
        if filtered.get("candidate_conflict") in HIGH_STAKES:
            floor = max(floor, settings.jev_alert_confidence_high_stakes)
        if confidence < floor and action == "alert":
            action = "needs_review"
        nouls = {k: float(v.noul) for k, v in response.nouls.items()}
        severity = float(response.scores["severity"].score) if "severity" in response.scores else None
        log.info("jev_adjudicate", action=action, confidence=confidence)
        return {
            "called": True,
            "next_action": action,
            "confidence": confidence,
            "nouls": nouls,
            "severity": severity,
            "latency_ms": (time.perf_counter() - started) * 1000,
        }
    except Exception as exc:  # noqa: BLE001
        log.warning("jev_failed", error=str(exc))
        return {
            "called": True,
            "failed": True,
            "next_action": "needs_review",
            "confidence": None,
            "nouls": {},
            "severity": None,
            "error": str(exc),
            "latency_ms": (time.perf_counter() - started) * 1000,
        }


def citation_check(explanation: str, evidence: list[dict], zone: str | None) -> dict[str, Any]:
    client = _client()
    state = {
        "explanation": explanation,
        "evidence": evidence,
        "zone": zone,
    }
    if client is None:
        return {"called": False, "label": "review", "invents_identity": None}
    from typesafe_sdk import Choice, Noul

    try:
        with client:
            response = client.system_one(
                state=state,
                questions={
                    "citation": Choice(
                        instructions="Does `explanation` only use facts in `evidence` and `zone`?",
                        criteria={
                            "supported": "Claims are backed by the listed evidence.",
                            "unsupported": "The note adds facts not in evidence.",
                            "review": "Unclear whether the note is faithful.",
                        },
                    ),
                    "invents_identity": Noul(
                        instructions="Does `explanation` invent a person's real name or legal identity?",
                    ),
                },
            )
        return {
            "called": True,
            "label": response.choices["citation"].choice,
            "confidence": float(response.choices["citation"].confidence),
            "invents_identity": float(response.nouls["invents_identity"].noul),
        }
    except Exception as exc:  # noqa: BLE001
        log.warning("jev_citation_failed", error=str(exc))
        return {"called": True, "failed": True, "label": "review", "error": str(exc)}
