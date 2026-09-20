from pathlib import Path

from app.agents.supervisor import run_tick
from app.scenarios import get_scenario
from app.spatial.graph import apply_patch, graph_from_config, load_yaml, snapshot

ZONES = load_yaml(Path(__file__).resolve().parents[2] / "configs" / "zones.yaml")
ROOT = Path(__file__).resolve().parents[2]


def test_sequence_ingest_source_and_last_frame_occupancy():
    result = run_tick(get_scenario("V01_sequence_after_hours_lab"), adjudicator="rules")
    ingest = next(t for t in result["traces"] if t["node"] == "ingest")
    assert ingest["output"]["source"] == "sequence"
    assert ingest["output"]["frame_count"] == 8
    assert ingest["output"]["camera_ids"] == ["cam_lab_a", "cam_cor_1"]
    perception = result["perception"]
    assert perception["perception_mode"] == "sequence"
    assert perception["frame_count"] == 8
    assert perception["camera_id"] == "cam_lab_a"
    assert perception["people"][0]["zone_guess"] == "LAB_A"
    assert perception["people"][0]["local_id"].startswith("cam_lab_a:")
    assert result["occupancy_supported"] is True
    evidence_ids = {item["id"] for item in result["decision"]["evidence"]}
    assert "sequence:V01_sequence_after_hours_lab" in evidence_ids
    assert "camera:cam_lab_a" in evidence_ids
    assert "camera:cam_cor_1" in evidence_ids


def test_v01_v02_v03_gold_on_seed_graph():
    expected = {
        "V01_sequence_after_hours_lab": ("C2_schedule_presence", "alert", False),
        "V02_sequence_empty_residual": ("C5_vision_residual_disagreement", "needs_review", True),
        "V03_sequence_corridor_to_lobby": (None, "no_alert", False),
    }
    for sid, (conflict, action, jev) in expected.items():
        result = run_tick(get_scenario(sid), adjudicator="jev")
        assert result["decision"]["conflict_type"] == conflict, sid
        assert result["decision"]["action"] == action, sid
        assert result["decision"]["hard_hit"] is (not jev), sid
        assert bool(result["jev"]["called"]) is jev, sid
        ingest = next(t for t in result["traces"] if t["node"] == "ingest")
        assert ingest["output"]["source"] == "sequence", sid
        spatial = next(t for t in result["traces"] if t["node"] == "spatial")
        assert spatial["output"].get("from_live_graph") is False, sid


def test_v03_closed_edge_without_announcement_is_c7():
    g = graph_from_config(ZONES)
    g, _ = apply_patch(g, {"close_edge": {"from": "CORRIDOR_1", "to": "LOBBY"}})
    result = run_tick(
        get_scenario("V03_sequence_corridor_to_lobby"),
        adjudicator="rules",
        graph_snapshot=snapshot(g),
    )
    assert result["decision"]["conflict_type"] == "C7_path_conflict"
    assert result["decision"]["action"] == "alert"
    spatial = next(t for t in result["traces"] if t["node"] == "spatial")
    assert spatial["output"]["from_live_graph"] is True
    assert result["layout_change"] is False


def test_v02_c5_is_verification_not_hidden_person():
    result = run_tick(get_scenario("V02_sequence_empty_residual"), adjudicator="jev")
    assert result["decision"]["conflict_type"] == "C5_vision_residual_disagreement"
    assert result["occupancy_supported"] is False
    text = (result["decision"].get("explanation") or "").lower()
    assert "hidden" not in text
    assert "intruder" not in text


def test_empty_corridor_does_not_move_v01_zone():
    result = run_tick(get_scenario("V01_sequence_after_hours_lab"), adjudicator="rules")
    zones = {p["zone_guess"] for p in result["perception"]["people"]}
    assert zones == {"LAB_A"}
    assert result["zone"] == "LAB_A"


def test_sequence_pngs_exist():
    for seq, cams in (
        ("V01", ("cam_lab_a", "cam_cor_1")),
        ("V02", ("cam_lab_a", "cam_cor_1")),
        ("V03", ("cam_lab_a", "cam_cor_1")),
    ):
        for cam in cams:
            folder = ROOT / "data" / "sequences" / seq / cam
            for i in range(8):
                assert (folder / f"f{i:03d}.png").is_file(), f"{seq}/{cam}/f{i:03d}.png"
