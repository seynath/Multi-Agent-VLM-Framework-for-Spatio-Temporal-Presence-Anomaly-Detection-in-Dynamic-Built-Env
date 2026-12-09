from pathlib import Path

from app.agents import perception as perception_agent
from app.agents.supervisor import run_tick
from app.scenarios import get_scenario, load_scenarios


def test_camera_table_overrides_zone_guess():
    out = perception_agent.perceive_from_fixture(
        {
            "camera_id": "cam_lab_a",
            "timestamp": "10:00",
            "people": [{"local_id": "p1", "attributes": {"name": "Ada", "clothing": "coat"}, "activity": "standing", "zone_guess": "LOBBY"}],
            "scene_summary": "A person named Ada is standing.",
            "confidence": 0.7,
            "limitations": [],
        },
        camera_id="cam_lab_a",
        timestamp="10:00",
    )
    assert out["people"][0]["zone_guess"] == "LAB_A"
    assert "name" not in out["people"][0]["attributes"]
    assert "Ada" not in out["scene_summary"]


def test_fail_safe_empty_people_missing_key(monkeypatch):
    monkeypatch.setattr(perception_agent.settings, "openrouter_api_key", "")
    out = perception_agent.perceive_image(
        "data/stills/lab_a_occupied.png",
        camera_id="cam_lab_a",
        timestamp="21:20",
        mode="vlm_full",
    )
    assert out["people"] == []
    assert "missing_openrouter_api_key" in out["limitations"]


def test_fail_safe_missing_still():
    out = perception_agent.perceive_image("data/stills/does_not_exist.png", camera_id="cam_office", timestamp="11:00")
    assert out["people"] == []
    assert "missing_still" in out["limitations"]


def test_invalid_json_repairs_then_fails(monkeypatch):
    monkeypatch.setattr(perception_agent.settings, "openrouter_api_key", "test-key")
    monkeypatch.setattr(perception_agent, "_call_vlm", lambda *args, **kwargs: "not json")
    out = perception_agent.perceive_image(
        "data/stills/lab_a_empty.png",
        camera_id="cam_lab_a",
        timestamp="21:10",
        mode="vlm_full",
    )
    assert out["people"] == []
    assert any("unparsed" in item for item in out["limitations"])


def test_valid_vlm_json(monkeypatch):
    monkeypatch.setattr(perception_agent.settings, "openrouter_api_key", "test-key")

    def fake(_path, camera_id, timestamp, repair=None):
        return '{"camera_id":"cam_office","timestamp":"11:00","people":[{"local_id":"p1","attributes":{"clothing":"jacket"},"activity":"standing","zone_guess":"LAB_A"}],"scene_summary":"One adult.","confidence":0.9,"limitations":[]}'

    monkeypatch.setattr(perception_agent, "_call_vlm", fake)
    out = perception_agent.perceive_image(
        "data/stills/office_occupied.png",
        camera_id="cam_office",
        timestamp="11:00",
        mode="vlm_full",
    )
    assert len(out["people"]) == 1
    assert out["people"][0]["zone_guess"] == "OFFICE"


def test_image_scenarios_match_gold():
    expected = {
        "I01_image_after_hours_lab": ("C2_schedule_presence", "alert", False),
        "I02_image_residual_empty": ("C5_vision_residual_disagreement", "needs_review", True),
        "I03_image_authorized_lab": (None, "no_alert", False),
        "I04_image_visitor_office": ("C3_access_policy", "alert", False),
    }
    for sid, (conflict, action, jev) in expected.items():
        result = run_tick(get_scenario(sid), adjudicator="jev")
        assert result["decision"]["conflict_type"] == conflict, sid
        assert result["decision"]["action"] == action, sid
        assert result["decision"]["hard_hit"] is (not jev), sid
        assert bool(result["jev"]["called"]) is jev, sid
        ingest = next(t for t in result["traces"] if t["node"] == "ingest")
        assert ingest["output"]["source"] == "fixture", sid


def test_image_zone_comes_from_camera_not_caption():
    result = run_tick(get_scenario("I01_image_after_hours_lab"), adjudicator="rules")
    assert result["zone"] == "LAB_A"
    assert result["perception"]["people"][0]["zone_guess"] == "LAB_A"


def test_suite_a_mock_path_unchanged():
    mocks = [s for s in load_scenarios() if s["id"].startswith("S")]
    assert len(mocks) == 20
    for scenario in mocks:
        result = run_tick(scenario, adjudicator="rules")
        ingest = next(t for t in result["traces"] if t["node"] == "ingest")
        assert ingest["output"]["source"] == "mock", scenario["id"]
        assert result["decision"]["conflict_type"] == scenario["expected_alert"], scenario["id"]
        assert result["decision"]["action"] == scenario["expected_action"], scenario["id"]


def test_stills_exist():
    root = Path(__file__).resolve().parents[2]
    for name in (
        "lab_a_occupied.png",
        "lab_a_empty.png",
        "office_occupied.png",
        "lab_a_two.png",
        "lab_a_three.png",
        "manifest.json",
    ):
        assert (root / "data" / "stills" / name).is_file(), name
