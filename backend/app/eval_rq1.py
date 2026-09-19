"""RQ1 ablation: rules vs Jev vs LLM on frozen Suite A splits.

Records actions and call counts. Does not compute or claim F1.
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

from app.agents.supervisor import run_tick
from app.config import settings
from app.scenarios import load_scenarios
from app.spatial.graph import load_yaml

ROOT = Path(__file__).resolve().parents[2]
DEV_OUT = ROOT / "docs" / "eval" / "rq1-ablation.md"
HOLD_OUT = ROOT / "docs" / "eval" / "rq1-heldout.md"
ADJUDICATORS = ("rules", "jev", "llm")


def load_splits() -> dict[str, list[str]]:
    path = settings.config_dir / "eval" / "splits.yaml"
    cfg = load_yaml(path)
    return {
        "dev": list(cfg.get("dev") or []),
        "held_out": list(cfg.get("held_out") or []),
    }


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


def build_rows(scenarios: list[dict]) -> list[dict]:
    rows = []
    for scenario in scenarios:
        rows.append(
            {
                "id": scenario["id"],
                "expected_conflict": scenario.get("expected_alert"),
                "expected_action": scenario.get("expected_action"),
                **{name: _run(scenario, name) for name in ADJUDICATORS},
            }
        )
    return rows


def keep_drop_verdict(rows: list[dict]) -> str:
    """Honest keep/drop. Never compute F1. Match-all is not a winner."""
    for row in rows:
        actions = {row["rules"]["action"], row["jev"]["action"], row["llm"]["action"]}
        if len(actions) > 1 or row["rules"]["action"] != row["expected_action"]:
            return (
                "**Keep/drop Jev:** held-out actions differ across adjudicators or gold. "
                "Compare call counts on ambiguous cases before claiming a winner. "
                "Do not report F1."
            )
    return (
        "**Keep/drop Jev:** insufficient to drop or keep Jev on accuracy—"
        "all three adjudicators match gold. Cost is call counts on S13/S14 only. "
        "Do not report F1."
    )


def render_markdown(
    title: str,
    split_name: str,
    intro: str,
    rows: list[dict],
    *,
    keep_drop: bool = False,
) -> str:
    n = len(rows)
    agree = {name: 0 for name in ADJUDICATORS}
    conflict_agree = {name: 0 for name in ADJUDICATORS}
    jev_calls = 0
    llm_calls = 0
    hard_hit_jev_calls = 0
    called_ids = []
    for row in rows:
        for name in ADJUDICATORS:
            got = row[name]
            if got["action"] == row["expected_action"]:
                agree[name] += 1
            if got["conflict"] == row["expected_conflict"]:
                conflict_agree[name] += 1
        if row["jev"]["jev_called"]:
            jev_calls += 1
            called_ids.append(row["id"])
            if row["jev"]["hard_hit"]:
                hard_hit_jev_calls += 1
        if row["llm"]["llm_called"]:
            llm_calls += 1

    lines = [
        f"# {title}",
        "",
        f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%MZ')}",
        "",
        f"Split: **{split_name}** (frozen in `configs/eval/splits.yaml`). {intro} "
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
            f"- Jev calls (adjudicator=jev): {jev_calls}"
            + (f" ({', '.join(called_ids)})" if called_ids else ""),
            f"- LLM calls (adjudicator=llm): {llm_calls}",
            f"- Jev calls on hard hits: {hard_hit_jev_calls} (must be 0)",
            "",
        ]
    )
    if keep_drop:
        lines.extend([keep_drop_verdict(rows), ""])
    lines.extend(
        [
            "Missing API keys show as skipped (`missing_typesafe_api_key` / "
            "`missing_openrouter_api_key`) with fail-safe `needs_review` on ambiguous cases.",
            "",
        ]
    )
    return "\n".join(lines)


def _scenarios_by_ids(ids: list[str]) -> list[dict]:
    by_id = {s["id"]: s for s in load_scenarios()}
    missing = [sid for sid in ids if sid not in by_id]
    if missing:
        raise KeyError(f"split ids not in scenario pack: {missing}")
    return [by_id[sid] for sid in ids]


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

    splits = load_splits()
    DEV_OUT.parent.mkdir(parents=True, exist_ok=True)
    dev_rows = build_rows(_scenarios_by_ids(splits["dev"]))
    hold_rows = build_rows(_scenarios_by_ids(splits["held_out"]))
    DEV_OUT.write_text(
        render_markdown(
            "RQ1 adjudicator ablation (development)",
            "dev S01–S10",
            "Used while designing Suite A. Same filtered state for Jev and LLM.",
            dev_rows,
        )
    )
    HOLD_OUT.write_text(
        render_markdown(
            "RQ1 adjudicator ablation (held-out)",
            "held_out S11–S20",
            "Frozen after Suite A design. Do not retune on these IDs.",
            hold_rows,
            keep_drop=True,
        )
    )
    print(f"wrote {DEV_OUT}")
    print(f"wrote {HOLD_OUT}")


if __name__ == "__main__":
    main()
