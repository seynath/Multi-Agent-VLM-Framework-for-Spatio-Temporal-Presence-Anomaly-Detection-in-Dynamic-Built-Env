from datetime import datetime, time
from pathlib import Path
from typing import Any

import yaml


def load_policies(path: Path) -> dict[str, Any]:
    return yaml.safe_load(path.read_text()) or {}


def parse_hhmm(value: str) -> time:
    h, m = value.split(":")
    return time(int(h), int(m))


def after_hours(clock: str, window: dict[str, str] | None, role: str, exempt: list[str]) -> bool:
    if role in exempt:
        return False
    if not window:
        return False
    current = parse_hhmm(clock)
    start = parse_hhmm(window["start"])
    end = parse_hhmm(window["end"])
    if start <= end:
        return not (start <= current <= end)
    return end < current < start


def evaluate_policy(
    policies: dict[str, Any],
    zone: str,
    role: str,
    clock: str,
    occupancy_supported: bool,
    clearance_active: bool,
    graph_nodes: dict,
    from_zone: str | None = None,
    to_zone: str | None = None,
    blocked_transition: bool = False,
    layout_change: bool = False,
) -> dict[str, Any]:
    """Return policy_result in {permitted, prohibited, unknown} plus conflict type."""
    zone_pol = policies.get("zone_policies", {}).get(zone, {})
    windows = policies.get("windows", {})
    exempt = policies.get("window_exempt_roles", [])
    window_name = zone_pol.get("window")
    window = windows.get(window_name) if window_name else None
    allowed = list(zone_pol.get("allowed_roles", graph_nodes.get(zone, {}).get("access_roles", [])))
    off_hours = after_hours(clock, window, role, exempt) if window else False
    exceptions = list(zone_pol.get("exceptions", []))

    if not occupancy_supported and not clearance_active:
        return {
            "policy_result": "permitted",
            "conflict_type": None,
            "after_hours": off_hours,
            "exceptions": exceptions,
            "reason": "no_supported_occupancy",
        }

    if blocked_transition and from_zone and to_zone:
        conflict = "C6_dynamic_layout" if layout_change else "C7_path_conflict"
        return {
            "policy_result": "prohibited",
            "conflict_type": conflict,
            "after_hours": off_hours,
            "exceptions": exceptions,
            "reason": "blocked_edge_announced" if layout_change else "illegal_path",
        }

    if occupancy_supported and clearance_active:
        return {
            "policy_result": "prohibited",
            "conflict_type": "C4_residual_presence",
            "after_hours": off_hours,
            "exceptions": exceptions,
            "reason": "cleared_but_occupied",
        }

    if occupancy_supported and role == "unknown":
        if zone_pol and allowed:
            return {
                "policy_result": "unknown",
                "conflict_type": None,
                "after_hours": off_hours,
                "exceptions": exceptions,
                "reason": "unknown_role",
            }

    if occupancy_supported and allowed and role not in allowed:
        conflict = "C1_role_zone" if role in ("contractor", "visitor") and zone in ("SERVER_ROOM",) else "C3_access_policy"
        if role == "contractor" and zone == "SERVER_ROOM":
            conflict = "C1_role_zone"
        elif role == "visitor":
            conflict = "C3_access_policy"
        return {
            "policy_result": "prohibited",
            "conflict_type": conflict,
            "after_hours": off_hours,
            "exceptions": exceptions,
            "reason": "role_not_allowed",
        }

    if occupancy_supported and off_hours and role in allowed:
        return {
            "policy_result": "prohibited",
            "conflict_type": "C2_schedule_presence",
            "after_hours": True,
            "exceptions": exceptions,
            "reason": "outside_window",
        }

    if occupancy_supported and role in allowed:
        return {
            "policy_result": "permitted",
            "conflict_type": None,
            "after_hours": off_hours,
            "exceptions": exceptions,
            "reason": "authorized",
        }

    return {
        "policy_result": "unknown",
        "conflict_type": None,
        "after_hours": off_hours,
        "exceptions": exceptions,
        "reason": "insufficient_rule",
    }
