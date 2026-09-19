from app.agents import perception as perception_agent
from app.agents.supervisor import run_tick
from app.scenarios import get_scenario


def test_detector_boxes_drive_occupancy_and_zone(monkeypatch):
    monkeypatch.setattr(
        perception_agent.settings,
        "openrouter_api_key",
        "",
    )
    monkeypatch.setattr(
        "app.agents.detector.detect_people",
        lambda *args, **kwargs: {
            "boxes": [
                {"xyxy": [10.0, 10.0, 80.0, 200.0], "conf": 0.9},
                {"xyxy": [200.0, 20.0, 280.0, 210.0], "conf": 0.8},
            ],
            "skipped_reason": "",
        },
    )
    out = perception_agent.perceive_image(
        "data/stills/lab_a_two.png",
        camera_id="cam_lab_a",
        timestamp="10:00",
        mode="detector",
    )
    assert out["perception_mode"] == "detector"
    assert out["box_count"] == 2
    assert len(out["people"]) == 2
    assert out["people"][0]["zone_guess"] == "LAB_A"
    assert out["people"][0]["attributes"]["clothing"] == "unspecified"


def test_detector_fail_safe_missing_backend(monkeypatch):
    monkeypatch.setattr(
        "app.agents.detector.detect_people",
        lambda *args, **kwargs: {"boxes": [], "skipped_reason": "missing_ultralytics"},
    )
    out = perception_agent.perceive_image(
        "data/stills/lab_a_occupied.png",
        camera_id="cam_lab_a",
        timestamp="21:20",
        mode="detector",
    )
    assert out["people"] == []
    assert "missing_ultralytics" in out["limitations"]


def test_detector_vlm_keeps_box_count_without_key(monkeypatch):
    monkeypatch.setattr(perception_agent.settings, "openrouter_api_key", "")
    monkeypatch.setattr(
        "app.agents.detector.detect_people",
        lambda *args, **kwargs: {
            "boxes": [{"xyxy": [10.0, 10.0, 80.0, 200.0], "conf": 0.91}],
            "skipped_reason": "",
        },
    )
    out = perception_agent.perceive_image(
        "data/stills/lab_a_occupied.png",
        camera_id="cam_lab_a",
        timestamp="21:20",
        mode="detector_vlm",
    )
    assert out["perception_mode"] == "detector_vlm"
    assert len(out["people"]) == 1
    assert out["box_count"] == 1
    assert "missing_openrouter_api_key" in out["limitations"]
    assert out["people"][0]["zone_guess"] == "LAB_A"


def test_detector_vlm_describes_crop(monkeypatch):
    monkeypatch.setattr(perception_agent.settings, "openrouter_api_key", "test-key")
    monkeypatch.setattr(
        "app.agents.detector.detect_people",
        lambda *args, **kwargs: {
            "boxes": [{"xyxy": [240.0, 100.0, 400.0, 330.0], "conf": 0.88}],
            "skipped_reason": "",
        },
    )
    monkeypatch.setattr(
        perception_agent,
        "_call_vlm",
        lambda *args, **kwargs: '{"clothing":"lab coat","activity":"standing"}',
    )
    out = perception_agent.perceive_image(
        "data/stills/lab_a_occupied.png",
        camera_id="cam_lab_a",
        timestamp="10:15",
        mode="detector_vlm",
    )
    assert out["people"][0]["attributes"]["clothing"] == "lab coat"
    assert out["people"][0]["activity"] == "standing"
    assert out["people"][0]["zone_guess"] == "LAB_A"


def test_image_fixtures_ignore_detector_mode(monkeypatch):
    monkeypatch.setattr(perception_agent.settings, "perception_mode", "detector")
    result = run_tick(get_scenario("I01_image_after_hours_lab"), adjudicator="rules")
    ingest = next(t for t in result["traces"] if t["node"] == "ingest")
    assert ingest["output"]["source"] == "fixture"
    assert result["decision"]["conflict_type"] == "C2_schedule_presence"
    assert result["perception"]["perception_mode"] == "fixture"
