"""Public VAD as a perception stress test. Construct gap only.

Does not download UCF-Crime, XD-Violence, or ShanghaiTech.
Does not compute or claim F1 or frame-level AUC. Does not retune RQ1.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.agents import vad_baseline
from app.agents.supervisor import run_tick
from app.scenarios import load_scenarios

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "eval" / "vad-perception-stress.md"

PACK_IDS = (
    "U01_unusual_authorized_run",
    "U02_unusual_visitor_lobby_fight",
    "U03_unusual_contractor_storage_loiter",
    "S01_after_hours_lab",
    "S09_access_denied_lab",
)

UNUSUAL_PERMITTED = {
    "U01_unusual_authorized_run",
    "U02_unusual_visitor_lobby_fight",
    "U03_unusual_contractor_storage_loiter",
}
ORDINARY_PROHIBITED = {"S01_after_hours_lab", "S09_access_denied_lab"}


def pack_ids() -> tuple[str, ...]:
    return PACK_IDS


def _scenarios_by_ids(ids: tuple[str, ...] | list[str]) -> list[dict]:
    by_id = {s["id"]: s for s in load_scenarios()}
    missing = [sid for sid in ids if sid not in by_id]
    if missing:
        raise KeyError(f"pack ids not in scenario pack: {missing}")
    return [by_id[sid] for sid in ids]


def _stack_action(scenario: dict) -> str:
    result = run_tick(scenario, adjudicator="rules")
    return str(result["decision"].get("action") or "")


def _kind(scenario_id: str) -> str:
    if scenario_id in UNUSUAL_PERMITTED:
        return "unusual_permitted"
    if scenario_id in ORDINARY_PROHIBITED:
        return "ordinary_prohibited"
    return "other"


def build_rows(scenarios: list[dict] | None = None) -> list[dict]:
    rows = []
    for scenario in scenarios or _scenarios_by_ids(PACK_IDS):
        vad = vad_baseline.score(scenario.get("scene_text") or "")
        rows.append(
            {
                "id": scenario["id"],
                "kind": _kind(scenario["id"]),
                "expected_conflict": scenario.get("expected_alert"),
                "expected_action": scenario.get("expected_action"),
                "stack_action": _stack_action(scenario),
                "vad_action": vad.get("action"),
                "vad_conflict": vad.get("conflict_type"),
                "vad_called": bool(vad.get("called")),
                "vad_skipped": vad.get("skipped") or "",
            }
        )
    return rows


def render_markdown(rows: list[dict]) -> str:
    n = len(rows)
    stack_agree = sum(1 for row in rows if row["stack_action"] == row["expected_action"])
    vad_false_alert = sum(
        1
        for row in rows
        if row["kind"] == "unusual_permitted" and row["vad_action"] == "alert"
    )
    vad_ordinary_miss = sum(
        1
        for row in rows
        if row["kind"] == "ordinary_prohibited"
        and row["expected_action"] == "alert"
        and row["vad_action"] == "no_alert"
    )
    u_n = sum(1 for row in rows if row["kind"] == "unusual_permitted")
    s_n = sum(1 for row in rows if row["kind"] == "ordinary_prohibited")
    lines = [
        "# Public VAD perception stress (construct gap)",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}",
        "",
        "Authored scenes only. UCF-Crime, XD-Violence, and ShanghaiTech **were not downloaded** "
        "and are **not** gold. This table is **not** an F1 result. This is **not** frame-level AUC. "
        "This is **not** IEEE campus-scale RQ5. Do not retune RQ1.",
        "",
        "Unusual-but-permitted (U01–U03): presence gold is `no_alert`; a generic VAD prompt is built to flag running, fighting, or loitering. "
        "Ordinary-but-prohibited (S01, S09): presence gold is `alert`; the same motion can look visually ordinary.",
        "",
        "| Scenario | Kind | Expected conflict | Expected action | rules action | VAD action | VAD skip |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {id} | {kind} | {ec} | {ea} | {sa} | {va} | {sk} |".format(
                id=row["id"],
                kind=row["kind"],
                ec=row["expected_conflict"] or "none",
                ea=row["expected_action"],
                sa=row["stack_action"],
                va=row["vad_action"],
                sk=row["vad_skipped"] or "—",
            )
        )
    lines += [
        "",
        "## Counts",
        "",
        f"- Scenarios: {n} (unusual permitted {u_n}, ordinary prohibited {s_n})",
        f"- Exact **action** agreement with gold: rules {stack_agree}/{n}",
        f"- VAD `alert` on unusual-but-permitted (construct false alert): {vad_false_alert}/{u_n}",
        f"- VAD `no_alert` on ordinary-but-prohibited (construct miss): {vad_ordinary_miss}/{s_n}",
        "- VAD cannot name C1–C7. Public VAD corpora were not ingested.",
        "",
        "Missing OpenRouter key, timeout, or unparsed token → fail-safe `needs_review`. "
        "Scores are never invented. Do not report F1. Do not report AUC.",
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
