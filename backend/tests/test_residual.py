from app.agents import residual as residual_agent
from app.agents.supervisor import _filtered_state, run_tick
from app.scenarios import get_scenario


def test_normalize_maps_vibration_and_strips_names():
    events = residual_agent.normalize(
        [{"type": "vibration", "zone": "LAB_A", "healthy": True, "name": "Ada"}]
    )
    assert len(events) == 1
    assert events[0]["type"] == "vibration_detected"
    assert events[0]["zone"] == "LAB_A"
    assert events[0]["healthy"] is True
    assert "name" not in events[0]


def test_occupancy_signal_ignores_zone_cleared():
    events = residual_agent.normalize([{"type": "zone_cleared", "zone": "LAB_A"}])
    assert residual_agent.occupancy_signal(events, "LAB_A") is False
    assert residual_agent.apply_clearance(events) == {"LAB_A": "cleared"}


def test_s04_and_t02_still_c5_via_bus():
    for sid in ("S04_residual_only", "T02_clip_empty_residual", "I02_image_residual_empty"):
        result = run_tick(get_scenario(sid), adjudicator="jev")
        assert result["decision"]["conflict_type"] == "C5_vision_residual_disagreement", sid
        assert result["decision"]["action"] == "needs_review", sid
        assert result["residual_events"][0]["type"] == "vibration_detected", sid
        evidence_ids = [e["id"] for e in result["decision"]["evidence"]]
        assert any(eid.startswith("vibration_detected:") for eid in evidence_ids), sid


def test_t03_occupied_plus_vibration_suppresses_c5():
    result = run_tick(get_scenario("T03_clip_authorized_with_residual"), adjudicator="rules")
    assert result["occupancy_supported"] is True
    assert residual_agent.occupancy_signal(result["residual_events"], "LAB_A") is True
    assert result["decision"]["conflict_type"] is None
    assert result["decision"]["action"] == "no_alert"


def test_r01_empty_door_opened_is_c5():
    result = run_tick(get_scenario("R01_door_opened_empty"), adjudicator="jev")
    assert result["occupancy_supported"] is False
    assert result["decision"]["conflict_type"] == "C5_vision_residual_disagreement"
    assert result["decision"]["action"] == "needs_review"
    assert result["residual_events"][0]["type"] == "door_opened"
    assert result["decision"]["hard_hit"] is False


def test_r02_badge_scan_agrees_with_vision():
    result = run_tick(get_scenario("R02_badge_scan_authorized"), adjudicator="rules")
    assert result["occupancy_supported"] is True
    assert result["decision"]["conflict_type"] is None
    assert result["decision"]["action"] == "no_alert"
    assert result["perception"]["people"][0]["attributes"]["role_hypothesis"] == "role_from_access_log"
    filtered = _filtered_state(result)
    assert filtered["role_hypothesis"] == "role_from_access_log"
    assert filtered["residual_event"] == "badge_scan"


def test_r03_zone_cleared_occupied_is_c4():
    result = run_tick(get_scenario("R03_zone_cleared_occupied"), adjudicator="rules")
    assert result["scenario"].get("graph_patch") in ({}, None)
    assert result["clearance_active"] is True
    assert result["occupancy_supported"] is True
    assert result["decision"]["conflict_type"] == "C4_residual_presence"
    assert result["decision"]["action"] == "alert"
    assert residual_agent.occupancy_signal(result["residual_events"], "LAB_A") is False


def test_filtered_state_uses_canonical_type_not_image():
    result = run_tick(get_scenario("R01_door_opened_empty"), adjudicator="llm")
    filtered = _filtered_state(result)
    assert filtered["residual_event"] == "door_opened"
    assert "image" not in filtered
    assert "pixels" not in filtered
