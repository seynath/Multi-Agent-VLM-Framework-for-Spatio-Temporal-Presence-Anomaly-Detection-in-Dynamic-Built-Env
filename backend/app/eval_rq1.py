"""RQ1 ablation: rules vs Jev vs LLM on the same Suite A pack.

Records actions and call counts. Does not compute or claim F1.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.agents.supervisor import run_tick
from app.scenarios import load_scenarios

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "eval" / "rq1-ablation.md"
ADJUDICATORS = ("rules", "jev", "llm")


def _run(scenario: dict, adjudicator: str) -> dict:
    result = run_tick(scenario, adjudicator=adjudicator)
    decision = result["decision"]
    jev = result.get("jev") or {}
    return {
        "action": decision.get("action"),
        "conflict": decision.get("conflict_type"),
        "hard_hit": bool(decision.get("hard_hit")),
        "jev_called": bool(jev.get("called")),
        "llm_called": bool(jev.get("llm_called")),
        "skipped": jev.get("skipped_reason") or "",
    }


def main() -> None:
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

    rows = []
    for scenario in load_scenarios():
        expected_conflict = scenario.get("expected_alert")
        expected_action = scenario.get("expected_action")
        by_adj = {name: _run(scenario, name) for name in ADJUDICATORS}
        rows.append(
            {
                "id": scenario["id"],
                "expected_conflict": expected_conflict,
                "expected_action": expected_action,
                **by_adj,
            }
        )

    n = len(rows)
    agree = {name: 0 for name in ADJUDICATORS}
    conflict_agree = {name: 0 for name in ADJUDICATORS}
    jev_calls = 0
    llm_calls = 0
    hard_hit_jev_calls = 0
    for row in rows:
        for name in ADJUDICATORS:
            got = row[name]
            if got["action"] == row["expected_action"]:
                agree[name] += 1
            if got["conflict"] == row["expected_conflict"]:
                conflict_agree[name] += 1
        if row["jev"]["jev_called"]:
            jev_calls += 1
            if row["jev"]["hard_hit"]:
                hard_hit_jev_calls += 1
        if row["llm"]["llm_called"]:
            llm_calls += 1

    lines = [
        "# RQ1 adjudicator ablation",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}",
        "",
        "Suite A scripted scenarios. Same filtered state for Jev and LLM. "
        "Hard policy hits skip both models. This table is **not** an F1 result.",
        "",
        "| Scenario | Expected conflict | Expected action | rules action | jev action | jev called | llm action | llm called | jev skip |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            "| {id} | {ec} | {ea} | {ra} | {ja} | {jc} | {la} | {lc} | {sk} |".format(
                id=row["id"],
                ec=row["expected_conflict"] or "none",
                ea=row["expected_action"],
                ra=row["rules"]["action"],
                ja=row["jev"]["action"],
                jc="yes" if row["jev"]["jev_called"] else "no",
                la=row["llm"]["action"],
                lc="yes" if row["llm"]["llm_called"] else "no",
                sk=row["jev"]["skipped"] or "—",
            )
        )
    lines.extend(
        [
            "",
            "## Counts",
            "",
            f"- Scenarios: {n}",
            f"- Exact **action** agreement with gold: rules {agree['rules']}/{n}, "
            f"jev {agree['jev']}/{n}, llm {agree['llm']}/{n}",
            f"- Exact **conflict type** agreement with gold: rules {conflict_agree['rules']}/{n}, "
            f"jev {conflict_agree['jev']}/{n}, llm {conflict_agree['llm']}/{n}",
            f"- Jev calls (adjudicator=jev): {jev_calls}",
            f"- LLM calls (adjudicator=llm): {llm_calls}",
            f"- Jev calls on hard hits: {hard_hit_jev_calls} (must be 0)",
            "",
            "Missing API keys show as skipped (`missing_typesafe_api_key` / "
            "`missing_openrouter_api_key`) with fail-safe `needs_review` on ambiguous cases.",
            "",
        ]
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(lines))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
