from app.agents.supervisor import run_tick
from app.scenarios import load_scenarios


def test_scenario_expected_labels():
    for scenario in load_scenarios():
        result = run_tick(scenario, adjudicator="rules")
        decision = result["decision"]
        assert decision["conflict_type"] == scenario["expected_alert"], scenario["id"]
        assert decision["action"] == scenario["expected_action"], scenario["id"]


def test_appendix_a_s01_s05():
    expected = {
        "S01_after_hours_lab": ("C2_schedule_presence", "alert", False),
        "S02_cleared_room_residual": ("C4_residual_presence", "alert", False),
        "S03_temporary_event_boundary": ("C6_dynamic_layout", "alert", False),
        "S04_residual_only": ("C5_vision_residual_disagreement", "needs_review", True),
        "S05_negative_authorized": (None, "no_alert", False),
    }
    by_id = {s["id"]: s for s in load_scenarios()}
    for sid, (conflict, action, jev) in expected.items():
        result = run_tick(by_id[sid], adjudicator="jev")
        assert result["decision"]["conflict_type"] == conflict
        assert result["decision"]["action"] == action
        assert bool(result["jev"]["called"]) is False or jev
        if not jev:
            assert result["jev"]["called"] is False
