from app.agents.supervisor import run_tick
from app.eval_baseline2 import pack_ids, render_markdown, strip_fixtures
from app.scenarios import get_scenario, load_scenarios


def test_pack_ids_are_i_t_v_not_suite_a():
    ids = pack_ids()
    assert ids[0].startswith("I")
    assert any(i.startswith("T") for i in ids)
    assert any(i.startswith("V") for i in ids)
    assert not any(i.startswith("S") for i in ids)
    pack = {s["id"] for s in load_scenarios()}
    assert set(ids) <= pack


def test_clone_strips_fixtures_ingest_not_fixture(monkeypatch):
    monkeypatch.setattr(
        "app.agents.detector.detect_people",
        lambda *args, **kwargs: {
            "boxes": [{"xyxy": [10.0, 10.0, 80.0, 200.0], "conf": 0.9}],
            "skipped_reason": "",
        },
    )
    original = get_scenario("I01_image_after_hours_lab")
    assert original.get("perception_fixture")
    clone = strip_fixtures(original)
    assert "perception_fixture" not in clone
    assert original.get("perception_fixture")
    result = run_tick(clone, adjudicator="rules")
    ingest = next(t for t in result["traces"] if t["node"] == "ingest")
    assert ingest["output"]["source"] not in ("fixture", "tracks_fixture")
    assert ingest["output"]["source"] == "detector"
    assert len(result["perception"]["people"]) == 1


def test_clone_strips_clip_and_nested_sequence_tracks():
    clip = strip_fixtures(get_scenario("T01_clip_after_hours_lab"))
    assert "tracks_fixture" not in clip
    assert clip.get("clip_dir")
    seq = strip_fixtures(get_scenario("V01_sequence_after_hours_lab"))
    assert "tracks_fixture" not in seq
    for cam in seq["cameras"]:
        assert "tracks_fixture" not in cam
        assert cam.get("clip_dir")


def test_missing_ultralytics_empty_people(monkeypatch):
    monkeypatch.setattr(
        "app.agents.detector.detect_people",
        lambda *args, **kwargs: {"boxes": [], "skipped_reason": "missing_ultralytics"},
    )
    result = run_tick(strip_fixtures(get_scenario("I01_image_after_hours_lab")), adjudicator="rules")
    assert result["perception"]["people"] == []
    assert "missing_ultralytics" in result["perception"]["limitations"]


def test_default_i01_still_uses_fixture():
    result = run_tick(get_scenario("I01_image_after_hours_lab"), adjudicator="rules")
    ingest = next(t for t in result["traces"] if t["node"] == "ingest")
    assert ingest["output"]["source"] == "fixture"
    assert result["decision"]["conflict_type"] == "C2_schedule_presence"
    assert result["decision"]["action"] == "alert"


def test_eval_markdown_omits_f1_and_notes_occupancy_mismatch():
    rows = [
        {
            "id": "I01_image_after_hours_lab",
            "expected_conflict": "C2_schedule_presence",
            "expected_action": "alert",
            "proposed_action": "alert",
            "proposed_conflict": "C2_schedule_presence",
            "proposed_people": 1,
            "proposed_source": "fixture",
            "b2_action": "no_alert",
            "b2_conflict": None,
            "b2_people": 0,
            "b2_boxes": 0,
            "b2_source": "detector",
            "b2_skip": "",
            "occupancy_mismatch": False,
        },
        {
            "id": "I03_image_authorized_lab",
            "expected_conflict": None,
            "expected_action": "no_alert",
            "proposed_action": "no_alert",
            "proposed_conflict": None,
            "proposed_people": 1,
            "proposed_source": "fixture",
            "b2_action": "no_alert",
            "b2_conflict": None,
            "b2_people": 0,
            "b2_boxes": 0,
            "b2_source": "detector",
            "b2_skip": "",
            "occupancy_mismatch": True,
        },
    ]
    md = render_markdown(rows)
    assert "**not** an F1" in md
    assert "Do not report F1" in md
    assert "50-image" in md
    assert "| I01_image_after_hours_lab |" in md
    assert "proposed (fixtures) 2/2, Baseline 2 1/2" in md
    assert "Action agrees but occupancy differs (accidental agreement): 1" in md
