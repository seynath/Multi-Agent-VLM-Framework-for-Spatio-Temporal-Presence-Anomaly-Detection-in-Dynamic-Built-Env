from app.eval_rq1 import keep_drop_verdict, load_splits, render_markdown
from app.scenarios import load_scenarios


def _gold_row(sid: str, conflict, action: str, *, jev_called: bool = False) -> dict:
    skip = "—" if jev_called else "hard_hit"
    result = {
        "action": action,
        "conflict": conflict,
        "hard_hit": not jev_called,
        "jev_called": jev_called,
        "llm_called": jev_called,
        "skipped": skip,
    }
    return {
        "id": sid,
        "expected_conflict": conflict,
        "expected_action": action,
        "rules": result,
        "jev": result,
        "llm": result,
    }


def test_splits_cover_suite_a_only():
    splits = load_splits()
    dev = set(splits["dev"])
    hold = set(splits["held_out"])
    pack = {s["id"] for s in load_scenarios() if s["id"].startswith("S")}
    assert len(dev) == 10
    assert len(hold) == 10
    assert dev.isdisjoint(hold)
    assert dev | hold == pack
    assert all(not sid.startswith("I") for sid in dev | hold)
    assert "S04_residual_only" in dev
    assert "S13_unknown_role_lab" in hold
    assert "S14_residual_unhealthy_sensor" in hold


def test_keep_drop_insufficient_when_all_match():
    rows = [
        _gold_row("S13_unknown_role_lab", None, "needs_review", jev_called=True),
        _gold_row("S11_path_lab_a_to_lab_b", "C7_path_conflict", "alert"),
    ]
    text = keep_drop_verdict(rows)
    assert "insufficient" in text
    assert "S13/S14" in text
    assert "F1" in text


def test_keep_drop_when_adjudicators_differ():
    row = _gold_row("S13_unknown_role_lab", None, "needs_review", jev_called=True)
    row["llm"] = {**row["llm"], "action": "alert"}
    text = keep_drop_verdict([row])
    assert "differ" in text
    assert "insufficient" not in text


def test_eval_rq1_writes_both_files(tmp_path, monkeypatch):
    from app import eval_rq1

    def fake_run(scenario, adjudicator):
        jev_called = scenario["id"] in {"S04_residual_only", "S13_unknown_role_lab", "S14_residual_unhealthy_sensor"}
        return {
            "action": scenario["expected_action"],
            "conflict": scenario.get("expected_alert"),
            "hard_hit": not jev_called,
            "jev_called": jev_called and adjudicator == "jev",
            "llm_called": jev_called and adjudicator == "llm",
            "skipped": "—" if jev_called else "hard_hit",
        }

    monkeypatch.setattr(eval_rq1, "DEV_OUT", tmp_path / "rq1-ablation.md")
    monkeypatch.setattr(eval_rq1, "HOLD_OUT", tmp_path / "rq1-heldout.md")
    monkeypatch.setattr(eval_rq1, "_run", fake_run)
    eval_rq1.main()
    dev = (tmp_path / "rq1-ablation.md").read_text()
    hold = (tmp_path / "rq1-heldout.md").read_text()
    assert "development" in dev.lower()
    assert "held-out" in hold.lower()
    assert "S01_after_hours_lab" in dev
    assert "S11_path_lab_a_to_lab_b" in hold
    assert "S11_path_lab_a_to_lab_b" not in dev
    assert "S01_after_hours_lab" not in hold
    assert "F1 result" in hold
    assert "insufficient" in hold
    assert "Do not report F1" in hold
    sample = render_markdown("t", "dev", "intro.", [_gold_row("S01_after_hours_lab", "C2_schedule_presence", "alert")])
    assert "F1 result" in sample
