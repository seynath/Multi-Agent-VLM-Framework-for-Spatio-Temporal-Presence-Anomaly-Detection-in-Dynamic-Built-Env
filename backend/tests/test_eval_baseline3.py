import inspect

from app.agents import single_agent
from app.eval_rq1 import load_splits
from app.eval_baseline3 import render_markdown, suite_a_ids
from app.scenarios import get_scenario, load_scenarios

REQUIRED = ("policy", "graph", "role", "schedule")


def _scenario() -> dict:
    return get_scenario("S01_after_hours_lab")


def test_prompt_includes_policy_graph_role_schedule():
    text = single_agent.INSTRUCTIONS.lower()
    for word in REQUIRED:
        assert word in text, word
    prompt = single_agent.build_prompt(_scenario()).lower()
    for word in REQUIRED:
        assert word in prompt, word
    assert "not a hidden-intruder claim" in text
    assert "hidden-intruder detector" not in text


def test_score_does_not_call_evaluate_policy():
    src = inspect.getsource(single_agent)
    assert "evaluate_policy" not in src
    assert "from app.policy" not in src
    assert "import app.policy" not in src


def test_missing_key_is_needs_review(monkeypatch):
    monkeypatch.setattr(single_agent.settings, "openrouter_api_key", "")
    out = single_agent.score(_scenario())
    assert out["action"] == "needs_review"
    assert out["conflict_type"] is None
    assert out["called"] is False
    assert out["skipped"] == "missing_openrouter_api_key"


def test_unparsed_token_is_needs_review(monkeypatch):
    monkeypatch.setattr(single_agent.settings, "openrouter_api_key", "test-key")

    class _Msg:
        content = "maybe unusual?"

    class _Llm:
        def invoke(self, prompt):
            assert "policy" in prompt.lower()
            assert "graph" in prompt.lower()
            return _Msg()

    monkeypatch.setattr(single_agent, "_chat", lambda: _Llm())
    out = single_agent.score(_scenario())
    assert out["action"] == "needs_review"
    assert out["conflict_type"] is None
    assert out["called"] is True


def test_parsed_reply_can_return_conflict_type(monkeypatch):
    monkeypatch.setattr(single_agent.settings, "openrouter_api_key", "test-key")

    class _Msg:
        content = "alert C2_schedule_presence"

    class _Llm:
        def invoke(self, prompt):
            return _Msg()

    monkeypatch.setattr(single_agent, "_chat", lambda: _Llm())
    out = single_agent.score(_scenario())
    assert out["action"] == "alert"
    assert out["conflict_type"] == "C2_schedule_presence"
    assert out["called"] is True


def test_suite_a_ids_are_frozen_splits():
    ids = suite_a_ids()
    splits = load_splits()
    assert ids == splits["dev"] + splits["held_out"]
    pack = {s["id"] for s in load_scenarios() if s["id"].startswith("S")}
    assert set(ids) == pack


def test_eval_markdown_omits_f1():
    rows = [
        {
            "id": "S01_after_hours_lab",
            "expected_conflict": "C2_schedule_presence",
            "expected_action": "alert",
            "stack_action": "alert",
            "b3_action": "alert",
            "b3_conflict": "C2_schedule_presence",
            "b3_called": True,
            "b3_skipped": "",
        },
        {
            "id": "S05_negative_authorized",
            "expected_conflict": None,
            "expected_action": "no_alert",
            "stack_action": "no_alert",
            "b3_action": "needs_review",
            "b3_conflict": "C1_role_zone",
            "b3_called": True,
            "b3_skipped": "",
        },
    ]
    md = render_markdown(rows)
    assert "**not** an F1" in md
    assert "Do not report F1" in md
    assert "IEEE campus-scale RQ5" in md
    assert "adjudicator=llm" in md
    assert "| S01_after_hours_lab |" in md
    assert "rules 2/2, Baseline 3 1/2" in md
    assert "Baseline 3 1/2" in md.split("conflict type")[1]


def test_eval_baseline3_does_not_write_rq1(tmp_path, monkeypatch):
    from app import eval_baseline3

    monkeypatch.setattr(eval_baseline3, "OUT", tmp_path / "baseline3-single-agent.md")
    monkeypatch.setattr(
        eval_baseline3,
        "build_rows",
        lambda scenarios: [
            {
                "id": s["id"],
                "expected_conflict": s.get("expected_alert"),
                "expected_action": s.get("expected_action"),
                "stack_action": s.get("expected_action"),
                "b3_action": "needs_review",
                "b3_conflict": None,
                "b3_called": False,
                "b3_skipped": "missing_openrouter_api_key",
            }
            for s in scenarios
        ],
    )
    dest = eval_baseline3.write_markdown()
    text = dest.read_text()
    assert dest.name == "baseline3-single-agent.md"
    assert "S01_after_hours_lab" in text
    assert "S20_contractor_server_after_hours" in text
    rq1_dev = eval_baseline3.ROOT / "docs" / "eval" / "rq1-ablation.md"
    rq1_hold = eval_baseline3.ROOT / "docs" / "eval" / "rq1-heldout.md"
    assert "Keep/drop Jev" in rq1_hold.read_text()
    assert "adjudicator ablation" in rq1_dev.read_text()
