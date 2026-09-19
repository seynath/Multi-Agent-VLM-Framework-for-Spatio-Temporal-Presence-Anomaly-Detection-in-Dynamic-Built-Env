from pathlib import Path

from app.agents.supervisor import _filtered_state, run_tick
from app.agents.tracking import associate
from app.scenarios import get_scenario


FRAMES_OCCUPIED = [
    [{"xyxy": [208, 118, 352, 318], "conf": 0.9}],
    [{"xyxy": [228, 118, 372, 318], "conf": 0.9}],
    [{"xyxy": [248, 118, 392, 318], "conf": 0.9}],
    [{"xyxy": [268, 118, 412, 318], "conf": 0.9}],
]


def test_associate_persists_one_track_across_four_frames():
    out = associate(FRAMES_OCCUPIED, scenario_role="staff_lab")
    assert out["frame_count"] == 4
    assert out["unique_track_count"] == 1
    assert out["track_ids"] == ["track_1"]
    assert out["tracks"][0]["frames_present"] == [0, 1, 2, 3]
    assert out["people"][0]["local_id"] == "track_1"
    assert out["people"][0]["attributes"]["role_hypothesis"] == "same_track_as_before"


def test_last_frame_empty_means_no_occupancy():
    frames = FRAMES_OCCUPIED[:3] + [[]]
    out = associate(frames, scenario_role="staff_lab")
    assert out["people"] == []
    assert out["track_ids"] == []
    assert out["unique_track_count"] == 1
    assert out["tracks"][0]["frames_present"] == [0, 1, 2]


def test_single_frame_role_from_access_log():
    out = associate([FRAMES_OCCUPIED[0]], scenario_role="staff_lab")
    assert out["people"][0]["attributes"]["role_hypothesis"] == "role_from_access_log"


def test_unknown_role_when_no_access_log():
    out = associate([FRAMES_OCCUPIED[0]], scenario_role="unknown")
    assert out["people"][0]["attributes"]["role_hypothesis"] == "unknown"


def test_low_iou_starts_new_track():
    frames = [
        [{"xyxy": [0, 0, 50, 50]}],
        [{"xyxy": [400, 300, 450, 350]}],
    ]
    out = associate(frames, scenario_role="unknown")
    assert out["unique_track_count"] == 2
    assert out["track_ids"] == ["track_2"]
    assert out["people"][0]["attributes"]["role_hypothesis"] == "unknown"


def test_clip_scenarios_match_gold():
    expected = {
        "T01_clip_after_hours_lab": ("C2_schedule_presence", "alert", False),
        "T02_clip_empty_residual": ("C5_vision_residual_disagreement", "needs_review", True),
        "T03_clip_authorized_with_residual": (None, "no_alert", False),
    }
    for sid, (conflict, action, jev) in expected.items():
        result = run_tick(get_scenario(sid), adjudicator="jev")
        assert result["decision"]["conflict_type"] == conflict, sid
        assert result["decision"]["action"] == action, sid
        assert result["decision"]["hard_hit"] is (not jev), sid
        assert bool(result["jev"]["called"]) is jev, sid
        ingest = next(t for t in result["traces"] if t["node"] == "ingest")
        assert ingest["output"]["source"] == "tracks_fixture", sid
        assert ingest["output"]["frame_count"] == 4, sid


def test_t01_track_id_persists_and_last_frame_occupancy():
    result = run_tick(get_scenario("T01_clip_after_hours_lab"), adjudicator="rules")
    perception = result["perception"]
    assert perception["track_ids"] == ["track_1"]
    assert perception["frame_count"] == 4
    assert perception["people"][0]["local_id"] == "track_1"
    assert perception["people"][0]["zone_guess"] == "LAB_A"
    assert result["occupancy_supported"] is True


def test_t03_vision_occupancy_suppresses_c5():
    result = run_tick(get_scenario("T03_clip_authorized_with_residual"), adjudicator="rules")
    assert result["scenario"]["residual"]
    assert result["occupancy_supported"] is True
    assert result["decision"]["conflict_type"] is None
    assert result["decision"]["action"] == "no_alert"


def test_jev_filtered_state_has_track_count_not_pixels():
    result = run_tick(get_scenario("T02_clip_empty_residual"), adjudicator="llm")
    filtered = _filtered_state(result)
    assert "track_count" in filtered
    assert filtered["track_count"] == 0
    assert "image" not in filtered
    assert "pixels" not in filtered


def test_clip_pngs_exist():
    root = Path(__file__).resolve().parents[2]
    for clip_id in ("T01_after_hours_lab", "T02_empty_residual", "T03_authorized_lab"):
        folder = root / "data" / "clips" / clip_id
        for i in range(4):
            assert (folder / f"f{i:03d}.png").is_file(), f"{clip_id}/f{i:03d}.png"
