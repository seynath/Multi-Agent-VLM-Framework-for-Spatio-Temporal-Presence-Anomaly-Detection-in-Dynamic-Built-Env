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
    "S11_path_lab_a_to_lab_b",
    "S12_path_storage_to_office",
    "S15_cleared_lab_b",
    "S16_negative_visitor_lobby",
    "S17_negative_contractor_storage",
    "S18_after_hours_office",
    "S19_visitor_office",
    "S20_contractor_server_after_hours",
    "I01_image_after_hours_lab",
    "I03_image_authorized_lab",
    "I04_image_visitor_office",
    "T01_clip_after_hours_lab",
    "T03_clip_authorized_with_residual",
    "R02_badge_scan_authorized",
    "R03_zone_cleared_occupied",
    "L01_legal_corridor_to_lobby",
    "L02_authorized_lab_open_layout",
    "V01_sequence_after_hours_lab",
    "V03_sequence_corridor_to_lobby",
    "U01_unusual_authorized_run",
    "U02_unusual_visitor_lobby_fight",
    "U03_unusual_contractor_storage_loiter",
}

JEV_ELIGIBLE = {
    "S04_residual_only",
    "S13_unknown_role_lab",
    "S14_residual_unhealthy_sensor",
    "I02_image_residual_empty",
    "T02_clip_empty_residual",
    "R01_door_opened_empty",
    "V02_sequence_empty_residual",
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


def test_unknown_role_calls_jev(monkeypatch):
    calls = []

    def fake(filtered):
        calls.append(filtered)
        return {"called": True, "next_action": "needs_review", "confidence": 0.5, "nouls": {}}

    monkeypatch.setattr("app.agents.jev.adjudicate", fake)
    result = run_tick(get_scenario("S13_unknown_role_lab"), adjudicator="jev")
    assert calls
    assert result["jev"]["called"] is True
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


def test_llm_adjudicator_skips_hard_hit(monkeypatch):
    def boom(_filtered):
        raise AssertionError("LLM must not adjudicate a hard policy hit")

    monkeypatch.setattr("app.agents.explanation.adjudicate_llm", boom)
    monkeypatch.setattr("app.agents.jev.adjudicate", boom)
    result = run_tick(get_scenario("S01_after_hours_lab"), adjudicator="llm")
    assert result["jev"]["called"] is False
    assert result["jev"].get("llm_called") is False
    assert result["decision"]["action"] == "alert"


def test_llm_adjudicator_on_c5_does_not_call_jev(monkeypatch):
    llm_calls = []

    def fake_llm(filtered):
        llm_calls.append(filtered)
        return {"called": True, "next_action": "needs_review"}

    def boom(_filtered):
        raise AssertionError("llm adjudicator must not call Jev")

    monkeypatch.setattr("app.agents.explanation.adjudicate_llm", fake_llm)
    monkeypatch.setattr("app.agents.jev.adjudicate", boom)
    result = run_tick(get_scenario("S04_residual_only"), adjudicator="llm")
    assert llm_calls
    assert result["jev"]["called"] is False
    assert result["jev"]["llm_called"] is True
    assert result["jev"]["skipped_reason"] == "adjudicator_llm"
    assert result["decision"]["action"] == "needs_review"


def test_jev_eligible_set_is_complete():
    ids = {s["id"] for s in load_scenarios()}
    assert HARD_HITS.isdisjoint(JEV_ELIGIBLE)
    assert HARD_HITS | JEV_ELIGIBLE == ids
