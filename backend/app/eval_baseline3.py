"""IEEE Baseline 3: single LLM with tools vs rules on frozen Suite A.

Records actions and conflict labels. Does not compute or claim F1. Does not retune RQ1.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.agents import single_agent
from app.agents.supervisor import run_tick
from app.eval_rq1 import load_splits
from app.scenarios import load_scenarios

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "eval" / "baseline3-single-agent.md"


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
        b3 = single_agent.score(scenario)
        rows.append(
            {
                "id": scenario["id"],
                "expected_conflict": scenario.get("expected_alert"),
                "expected_action": scenario.get("expected_action"),
                "stack_action": _stack_action(scenario),
                "b3_action": b3.get("action"),
                "b3_conflict": b3.get("conflict_type"),
                "b3_called": bool(b3.get("called")),
                "b3_skipped": b3.get("skipped") or "",
            }
        )
    return rows


def render_markdown(rows: list[dict]) -> str:
    n = len(rows)
    stack_agree = sum(1 for row in rows if row["stack_action"] == row["expected_action"])
    b3_agree = sum(1 for row in rows if row["b3_action"] == row["expected_action"])
    conflict_agree = sum(
        1
        for row in rows
        if (row["b3_conflict"] or None) == (row["expected_conflict"] or None)
    )
    lines = [
        "# Baseline 3: single agent with tools (no supervisor)",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}",
        "",
        "Frozen **S01–S20** (`configs/eval/splits.yaml`). Do not retune RQ1. "
        "One LLM sees scene, role, schedule, zone policy YAML, residual events, and the patched graph. "
        "It does **not** call the specialist policy engine or Jev. "
        "This is **not** RQ1 `adjudicator=llm` (that path still runs rules first). "
        "This table is **not** an F1 result. This is **not** IEEE campus-scale RQ5.",
        "",
        "C5 is vision–residual disagreement / verification, not a hidden-intruder claim.",
        "",
        "| Scenario | Expected conflict | Expected action | rules action | B3 action | B3 conflict | B3 skip |",
        "|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {id} | {ec} | {ea} | {sa} | {ba} | {bc} | {sk} |".format(
                id=row["id"],
                ec=row["expected_conflict"] or "none",
                ea=row["expected_action"],
                sa=row["stack_action"],
                ba=row["b3_action"],
                bc="—" if not row["b3_conflict"] else row["b3_conflict"],
                sk=row["b3_skipped"] or "—",
            )
        )
    lines += [
        "",
        "## Counts",
        "",
        f"- Scenarios: {n}",
        f"- Exact **action** agreement with gold: rules {stack_agree}/{n}, Baseline 3 {b3_agree}/{n}",
        f"- Exact **conflict type** agreement with gold: Baseline 3 {conflict_agree}/{n}",
        "- Budget: one LLM call per scenario when the OpenRouter key is present.",
        "",
        "Missing OpenRouter key, timeout, or unparsed tokens → fail-safe `needs_review`. "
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
