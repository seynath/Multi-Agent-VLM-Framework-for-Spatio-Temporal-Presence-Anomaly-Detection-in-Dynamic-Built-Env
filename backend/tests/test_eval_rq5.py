from app.agents import vad_baseline
from app.eval_rq1 import load_splits
from app.eval_rq5 import render_markdown, suite_a_ids
from app.scenarios import load_scenarios


FORBIDDEN = ("policy", "graph", "role", "schedule")


def test_prompt_has_no_policy_or_graph():
    text = vad_baseline.INSTRUCTIONS.lower()
    for word in FORBIDDEN:
        assert word not in text, word
    prompt = vad_baseline.build_prompt("A person stands still in a room.")
    head = prompt.split("Scene:", 1)[0].lower()
    for word in FORBIDDEN:
        assert word not in head, word


def test_score_never_returns_conflict_type(monkeypatch):
    monkeypatch.setattr(vad_baseline.settings, "openrouter_api_key", "test-key")

    class _Msg:
        content = "alert"

    class _Llm:
        def invoke(self, prompt):
            assert "policy" not in prompt.split("Scene:", 1)[0].lower()
            return _Msg()

    monkeypatch.setattr(vad_baseline, "_chat", lambda: _Llm())
    out = vad_baseline.score("Someone walks through a corridor.")
    assert out["action"] == "alert"
    assert out["conflict_type"] is None
    assert "C1" not in str(out)
    assert out["called"] is True


def test_missing_key_is_needs_review(monkeypatch):
    monkeypatch.setattr(vad_baseline.settings, "openrouter_api_key", "")
    out = vad_baseline.score("A person in a lab coat stands at a bench.")
    assert out["action"] == "needs_review"
    assert out["conflict_type"] is None
    assert out["called"] is False
    assert out["skipped"] == "missing_openrouter_api_key"


def test_unparsed_token_is_needs_review(monkeypatch):
    monkeypatch.setattr(vad_baseline.settings, "openrouter_api_key", "test-key")

    class _Msg:
        content = "maybe unusual?"

    class _Llm:
        def invoke(self, prompt):
            return _Msg()

    monkeypatch.setattr(vad_baseline, "_chat", lambda: _Llm())
    out = vad_baseline.score("Quiet office.")
    assert out["action"] == "needs_review"
    assert out["conflict_type"] is None
    assert out["called"] is True


def test_suite_a_ids_are_frozen_splits():
    ids = suite_a_ids()
    splits = load_splits()
    assert ids == splits["dev"] + splits["held_out"]
    pack = {s["id"] for s in load_scenarios() if s["id"].startswith("S")}
    assert set(ids) == pack


def test_eval_markdown_omits_f1_and_conflict_types():
    rows = [
        {
            "id": "S01_after_hours_lab",
            "expected_conflict": "C2_schedule_presence",
            "expected_action": "alert",
            "stack_action": "alert",
            "vad_action": "no_alert",
            "vad_conflict": None,
            "vad_called": True,
            "vad_skipped": "",
        },
        {
            "id": "S05_negative_authorized",
            "expected_conflict": None,
            "expected_action": "no_alert",
            "stack_action": "no_alert",
            "vad_action": "no_alert",
            "vad_conflict": None,
            "vad_called": True,
            "vad_skipped": "",
        },
    ]
    md = render_markdown(rows)
    assert "**not** an F1" in md
    assert "Do not report F1" in md
    assert "ordinary-looking miss" in md
    assert "| S01_after_hours_lab |" in md
    assert "C2_schedule_presence" in md
    assert "| — |" in md
    assert "rules 2/2, VAD 1/2" in md
    assert "IEEE campus-scale RQ5" in md


def test_eval_rq5_does_not_write_rq1(tmp_path, monkeypatch):
    from app import eval_rq5

    monkeypatch.setattr(eval_rq5, "OUT", tmp_path / "rq5-vad-baseline.md")
    monkeypatch.setattr(
        eval_rq5,
        "build_rows",
        lambda scenarios: [
            {
                "id": s["id"],
                "expected_conflict": s.get("expected_alert"),
                "expected_action": s.get("expected_action"),
                "stack_action": s.get("expected_action"),
                "vad_action": "needs_review",
                "vad_conflict": None,
                "vad_called": False,
                "vad_skipped": "missing_openrouter_api_key",
            }
            for s in scenarios
        ],
    )
    dest = eval_rq5.write_markdown()
    text = dest.read_text()
    assert dest.name == "rq5-vad-baseline.md"
    assert "S01_after_hours_lab" in text
    assert "S20_contractor_server_after_hours" in text
    assert "needs_review" in text
    rq1_dev = eval_rq5.ROOT / "docs" / "eval" / "rq1-ablation.md"
    rq1_hold = eval_rq5.ROOT / "docs" / "eval" / "rq1-heldout.md"
    assert "Keep/drop Jev" in rq1_hold.read_text()
    assert "adjudicator ablation" in rq1_dev.read_text()
