from __future__ import annotations

from typing import Any

CANONICAL_TYPES = {
    "vibration_detected",
    "door_opened",
    "badge_scan",
    "zone_cleared",
}
OCCUPANCY_TYPES = {"vibration_detected", "door_opened", "badge_scan"}
TYPE_ALIASES = {
    "vibration": "vibration_detected",
    "door": "door_opened",
    "badge": "badge_scan",
    "cleared": "zone_cleared",
    "zone_clear": "zone_cleared",
}
IDENTITY_KEYS = {"name", "full_name", "identity", "person_name", "legal_name", "real_name"}


def _strip_identity(payload: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in payload.items() if k.lower() not in IDENTITY_KEYS}


def _canonical_type(raw: str | None) -> str | None:
    if not raw:
        return None
    key = str(raw).strip()
    mapped = TYPE_ALIASES.get(key, key)
    return mapped if mapped in CANONICAL_TYPES else None


def normalize(raw: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    """Scenario residual JSON → canonical events. Never a person name."""
    events: list[dict[str, Any]] = []
    for item in raw or []:
        if not isinstance(item, dict):
            continue
        cleaned = _strip_identity(item)
        event_type = _canonical_type(cleaned.get("type"))
        if not event_type:
            continue
        event: dict[str, Any] = {
            "type": event_type,
            "zone": cleaned.get("zone") or None,
            "healthy": bool(cleaned["healthy"]) if "healthy" in cleaned else True,
        }
        if cleaned.get("ts"):
            event["ts"] = cleaned["ts"]
        role = cleaned.get("role")
        if event_type == "badge_scan" and role and role != "unknown":
            event["role"] = str(role)
        events.append(event)
    return events


def occupancy_signal(events: list[dict[str, Any]], zone: str | None) -> bool:
    """True if an occupancy-like residual fired in this zone."""
    for event in events:
        if event.get("type") not in OCCUPANCY_TYPES:
            continue
        event_zone = event.get("zone")
        if zone and event_zone and event_zone != zone:
            continue
        return True
    return False


def occupancy_events(events: list[dict[str, Any]], zone: str | None) -> list[dict[str, Any]]:
    return [
        event
        for event in events
        if event.get("type") in OCCUPANCY_TYPES
        and (not zone or not event.get("zone") or event.get("zone") == zone)
    ]


def apply_clearance(events: list[dict[str, Any]]) -> dict[str, str]:
    """zone_cleared → clearance patch values (not occupancy evidence)."""
    clearance: dict[str, str] = {}
    for event in events:
        if event.get("type") != "zone_cleared":
            continue
        zone = event.get("zone")
        if zone:
            clearance[zone] = "cleared"
    return clearance


def badge_role_hypothesis(events: list[dict[str, Any]]) -> str | None:
    for event in events:
        if event.get("type") == "badge_scan" and event.get("role"):
            return "role_from_access_log"
    return None


def primary_event(events: list[dict[str, Any]], zone: str | None) -> dict[str, Any] | None:
    occ = occupancy_events(events, zone)
    if occ:
        return occ[0]
    for event in events:
        if event.get("type") == "zone_cleared" and (not zone or event.get("zone") == zone):
            return event
    return events[0] if events else None
