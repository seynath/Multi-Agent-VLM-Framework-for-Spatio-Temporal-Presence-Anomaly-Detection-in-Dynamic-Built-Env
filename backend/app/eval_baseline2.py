"""IEEE Baseline 2: detector/tracks occupancy + rules. No VLM. Not F1.

Default I/T/V fixtures stay on the operator path. This eval clones scenarios
and drops fixtures so boxes/tracks drive occupancy.
"""
from __future__ import annotations

import copy
from datetime import datetime, timezone
from pathlib import Path

from app.agents.supervisor import run_tick
from app.config import ROOT
from app.scenarios import load_scenarios

OUT = ROOT / "docs" / "eval" / "baseline2-detector-rules.md"

PACK_IDS = (
    "I01_image_after_hours_lab",
    "I02_image_residual_empty",
    "I03_image_authorized_lab",
    "I04_image_visitor_office",
    "T01_clip_after_hours_lab",
    "T02_clip_empty_residual",
    "T03_clip_authorized_with_residual",
    "V01_sequence_after_hours_lab",
    "V02_sequence_empty_residual",
    "V03_sequence_corridor_to_lobby",
)

SKIP_TOKENS = (
    "missing_ultralytics",
    "missing_still",
    "missing_clip",
    "missing_openrouter_api_key",
)


def pack_ids() -> tuple[str, ...]:
    return PACK_IDS


def _scenarios_by_ids(ids: tuple[str, ...] | list[str]) -> list[dict]:
    by_id = {s["id"]: s for s in load_scenarios()}
    missing = [sid for sid in ids if sid not in by_id]
    if missing:
        raise KeyError(f"pack ids not in scenario pack: {missing}")
    return [by_id[sid] for sid in ids]


def strip_fixtures(scenario: dict) -> dict:
    clone = copy.deepcopy(scenario)
    clone.pop("perception_fixture", None)
    clone.pop("tracks_fixture", None)
    clone["perception_mode"] = "detector"
    cameras = clone.get("cameras")
    if cameras:
        cleaned = []
        for cam in cameras:
            row = dict(cam)
            row.pop("tracks_fixture", None)
            cleaned.append(row)
        clone["cameras"] = cleaned
    return clone


def _people_count(result: dict) -> int:
    people = (result.get("perception") or {}).get("people") or []
    return len(people) if isinstance(people, list) else 0


def _box_count(result: dict) -> int | None:
    value = (result.get("perception") or {}).get("box_count")
    return value if isinstance(value, int) else None


def _ingest_source(result: dict) -> str:
    ingest = next(t for t in result["traces"] if t["node"] == "ingest")
    return str((ingest.get("output") or {}).get("source") or "")


def _skip(result: dict) -> str:
    limitations = (result.get("perception") or {}).get("limitations") or []
    text = " ".join(str(item) for item in limitations)
    for token in SKIP_TOKENS:
        if token in text:
            return token
    return ""


def _run(scenario: dict) -> dict:
    return run_tick(scenario, adjudicator="rules")


def build_rows(scenarios: list[dict] | None = None) -> list[dict]:
    rows = []
    for scenario in scenarios or _scenarios_by_ids(PACK_IDS):
        proposed = _run(scenario)
        baseline = _run(strip_fixtures(scenario))
        expected_action = scenario.get("expected_action")
        proposed_people = _people_count(proposed)
        b2_people = _people_count(baseline)
        b2_action = str((baseline.get("decision") or {}).get("action") or "")
        occupancy_mismatch = expected_action == b2_action and proposed_people != b2_people
        rows.append(
            {
                "id": scenario["id"],
                "expected_conflict": scenario.get("expected_alert"),
                "expected_action": expected_action,
                "proposed_action": str((proposed.get("decision") or {}).get("action") or ""),
                "proposed_conflict": (proposed.get("decision") or {}).get("conflict_type"),
                "proposed_people": proposed_people,
                "proposed_source": _ingest_source(proposed),
                "b2_action": b2_action,
                "b2_conflict": (baseline.get("decision") or {}).get("conflict_type"),
                "b2_people": b2_people,
                "b2_boxes": _box_count(baseline),
                "b2_source": _ingest_source(baseline),
                "b2_skip": _skip(baseline),
                "occupancy_mismatch": occupancy_mismatch,
            }
        )
    return rows


def render_markdown(rows: list[dict]) -> str:
    n = len(rows)
    proposed_agree = sum(1 for row in rows if row["proposed_action"] == row["expected_action"])
    b2_agree = sum(1 for row in rows if row["b2_action"] == row["expected_action"])
    mismatches = sum(1 for row in rows if row["occupancy_mismatch"])
    lines = [
        "# Baseline 2: detector + rules (no VLM)",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}",
        "",
        "I01–I04, T01–T03, V01–V03. Occupancy from detector boxes or last-frame tracks; "
        "same deterministic policy as the proposed stack. No VLM. `adjudicator=rules` (no Jev). "
        "This table is **not** an F1 result. This is **not** the 50-image ≥80% count gate.",
        "",
        "Default operator runs keep fixtures so Suite B/C/D gold cannot drift. "
        "This eval clones each scenario and drops `perception_fixture` / `tracks_fixture`. "
        "YOLO on synthetic stick figures may count 0 — empty `people` is fail-safe, not an occupant.",
        "",
        "Suite A (S01–S20) is out of this table (no boxes; rules-only is RQ1).",
        "",
        "| Scenario | Expected conflict | Expected action | proposed action | proposed people | B2 action | B2 conflict | B2 people | B2 boxes | B2 skip | occupancy mismatch |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {id} | {ec} | {ea} | {pa} | {pp} | {ba} | {bc} | {bp} | {bx} | {sk} | {mm} |".format(
                id=row["id"],
                ec=row["expected_conflict"] or "none",
                ea=row["expected_action"],
                pa=row["proposed_action"],
                pp=row["proposed_people"],
                ba=row["b2_action"],
                bc=row["b2_conflict"] or "none",
                bp=row["b2_people"],
                bx="—" if row["b2_boxes"] is None else row["b2_boxes"],
                sk=row["b2_skip"] or "—",
                mm="yes" if row["occupancy_mismatch"] else "—",
            )
        )
    lines += [
        "",
        "## Counts",
        "",
        f"- Scenarios: {n}",
        f"- Exact **action** agreement with gold: proposed (fixtures) {proposed_agree}/{n}, Baseline 2 {b2_agree}/{n}",
        f"- Action agrees but occupancy differs (accidental agreement): {mismatches}",
        "",
        "Do not report F1. Do not retune RQ1. Do not claim ≥80% person-count from stick figures.",
        "",
    ]
    return "\n".join(lines)


def write_markdown(path: Path | None = None) -> Path:
    from app.agents import explanation as explanation_agent
    from app.agents import jev as jev_agent

    explanation_agent.explain = lambda decision, world: (
        f"Zone {decision.get('zone')}. Decision `{decision.get('action')}` "
        f"for {decision.get('conflict_type') or 'none'}."
    )
    jev_agent.citation_check = lambda *args, **kwargs: {
        "called": False,
        "label": "review",
        "invents_identity": None,
    }
    out = path or OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(build_rows()))
    return out


if __name__ == "__main__":
    dest = write_markdown()
    print(f"wrote {dest}")
