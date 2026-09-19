from app.agents.supervisor import run_tick
from app.scenarios import get_scenario, load_scenarios

HARD_HITS = {
    "S01_after_hours_lab",
    "S02_cleared_room_residual",
    "S03_temporary_event_boundary",
    "S05_negative_authorized",
    "S06_after_hours_lab_b",
    "S07_temporary_server_partition",
    "S08_contractor_server_room",
    "S09_access_denied_lab",
    "S10_negative_supervisor_after_hours",
}


def test_hard_hit_never_calls_jev(monkeypatch):
    def boom(_filtered):
        raise AssertionError("Jev adjudicate must not run on a hard policy hit")

    monkeypatch.setattr("app.agents.jev.adjudicate", boom)
    for sid in HARD_HITS:
        result = run_tick(get_scenario(sid), adjudicator="jev")
        jev_trace = next(t for t in result["traces"] if t["node"] == "jev")
        assert result["jev"]["called"] is False, sid
        assert jev_trace["jev_called"] is False, sid
        assert result["decision"]["hard_hit"] is True, sid


def test_c5_does_call_jev(monkeypatch):
    calls = []

    def fake(filtered):
        calls.append(filtered)
        return {
            "called": True,
            "next_action": "needs_review",
            "confidence": 0.72,
            "nouls": {},
            "severity": 0.4,
        }

    monkeypatch.setattr("app.agents.jev.adjudicate", fake)
    result = run_tick(get_scenario("S04_residual_only"), adjudicator="jev")
    assert calls, "C5 must invoke Jev"
    assert result["jev"]["called"] is True
    assert result["decision"]["conflict_type"] == "C5_vision_residual_disagreement"
    assert result["decision"]["action"] == "needs_review"
    assert result["decision"]["hard_hit"] is False


def test_rules_adjudicator_never_calls_jev(monkeypatch):
    def boom(_filtered):
        raise AssertionError("rules adjudicator must skip Jev")

    monkeypatch.setattr("app.agents.jev.adjudicate", boom)
    for scenario in load_scenarios():
        result = run_tick(scenario, adjudicator="rules")
        assert result["jev"]["called"] is False
        assert result["jev"]["skipped_reason"] == "adjudicator_rules"
