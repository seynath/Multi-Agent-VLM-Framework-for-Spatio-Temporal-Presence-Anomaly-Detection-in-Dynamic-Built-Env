"""RQ5 / Baseline 1: generic VAD prompt vs rules stack on frozen Suite A.

Records actions only. Does not compute or claim F1. Does not retune RQ1.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.agents import vad_baseline
from app.agents.supervisor import run_tick
from app.eval_rq1 import load_splits
from app.scenarios import load_scenarios

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "eval" / "rq5-vad-baseline.md"


def suite_a_ids() -> list[str]:
    splits = load_splits()
    return list(splits["dev"]) + list(splits["held_out"])


def _scenarios_by_ids(ids: list[str]) -> list[dict]:
    by_id = {s["id"]: s for s in load_scenarios()}
    missing = [sid for sid in ids if sid not in by_id]
    if missing:
        raise KeyError(f"split ids not in scenario pack: {missing}")
    return [by_id[sid] for sid in ids]


def _stack_action(scenario: dict) -> str:
    result = run_tick(scenario, adjudicator="rules")
    return str(result["decision"].get("action") or "")


def build_rows(scenarios: list[dict]) -> list[dict]:
    rows = []
    for scenario in scenarios:
        vad = vad_baseline.score(scenario.get("scene_text") or "")
        rows.append(
            {
                "id": scenario["id"],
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
    vad_agree = sum(1 for row in rows if row["vad_action"] == row["expected_action"])
    ordinary_miss = sum(
        1
        for row in rows
        if row["expected_action"] == "alert" and row["vad_action"] == "no_alert"
    )
    lines = [
        "# Baseline 1: generic VAD prompt (repo RQ5)",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}",
        "",
        "Frozen **S01–S20** (`configs/eval/splits.yaml`). Do not retune RQ1. "
        "The VAD arm sees `scene_text` only — no policy, graph, residual, or Jev. "
        "This table is **not** an F1 result. This is **not** IEEE campus-scale RQ5.",
        "",
        "After-hours, access, and path conflicts can look visually ordinary. "
        "A VAD `no_alert` on gold `alert` is the expected miss, not a scoring bug.",
        "",
        "| Scenario | Expected conflict | Expected action | rules action | VAD action | VAD conflict | VAD skip |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {id} | {ec} | {ea} | {sa} | {va} | {vc} | {sk} |".format(
                id=row["id"],
                ec=row["expected_conflict"] or "none",
                ea=row["expected_action"],
                sa=row["stack_action"],
                va=row["vad_action"],
                vc="—" if not row["vad_conflict"] else row["vad_conflict"],
                sk=row["vad_skipped"] or "—",
            )
        )
    lines += [
        "",
        "## Counts",
        "",
        f"- Scenarios: {n}",
        f"- Exact **action** agreement with gold: rules {stack_agree}/{n}, VAD {vad_agree}/{n}",
        f"- Gold `alert` / VAD `no_alert` (ordinary-looking miss): {ordinary_miss}",
        "- VAD conflict type is always empty (`—`); it cannot name C1–C7.",
        "",
        "Missing OpenRouter key, timeout, or unparsed token → fail-safe `needs_review`. "
        "Scores are never invented. Do not report F1.",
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
    rows = build_rows(_scenarios_by_ids(suite_a_ids()))
    out.write_text(render_markdown(rows))
    return out


if __name__ == "__main__":
    dest = write_markdown()
    print(f"wrote {dest}")
