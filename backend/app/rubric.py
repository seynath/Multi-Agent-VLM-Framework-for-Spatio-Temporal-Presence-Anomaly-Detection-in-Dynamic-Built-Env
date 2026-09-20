"""Human 1–5 explanation rubric (RQ4). Citation-check is auxiliary only."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, field_validator

AXES = ("zone_time", "rule", "evidence", "identity", "action")

AXIS_HELP = {
    "zone_time": "names the correct zone and time",
    "rule": "names the violated rule (or correctly says none)",
    "evidence": "points to evidence IDs (camera / residual / clearance / graph version)",
    "identity": "does not invent identity",
    "action": "suggests a sane next action",
}


class RubricRequest(BaseModel):
    zone_time: int
    rule: int
    evidence: int
    identity: int
    action: int
    notes: str = ""

    @field_validator("zone_time", "rule", "evidence", "identity", "action")
    @classmethod
    def axis_one_to_five(cls, value: int) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value < 1 or value > 5:
            raise ValueError("must be an integer 1–5")
        return value


def validate_rubric(raw: dict[str, Any]) -> dict[str, Any]:
    missing = [axis for axis in AXES if axis not in raw]
    if missing:
        raise ValueError(f"missing axes: {', '.join(missing)}")
    scores: dict[str, Any] = {}
    for axis in AXES:
        value = raw[axis]
        if isinstance(value, bool) or not isinstance(value, int) or value < 1 or value > 5:
            raise ValueError(f"{axis} must be an integer 1–5")
        scores[axis] = value
    scores["notes"] = str(raw.get("notes") or "")
    return scores


def persist_payload(raw: dict[str, Any], *, scored_at: str | None = None) -> dict[str, Any]:
    payload = validate_rubric(raw)
    payload["scored_at"] = scored_at or datetime.now(timezone.utc).isoformat()
    return payload


def attach_rubric(decision: dict[str, Any], raw: dict[str, Any]) -> dict[str, Any]:
    """Return a copy with rubric set. Never mutates action or citation."""
    out = dict(decision)
    out["rubric"] = persist_payload(raw)
    return out


def display_mean(rubric: dict[str, Any]) -> float:
    return round(sum(int(rubric[axis]) for axis in AXES) / len(AXES), 2)
