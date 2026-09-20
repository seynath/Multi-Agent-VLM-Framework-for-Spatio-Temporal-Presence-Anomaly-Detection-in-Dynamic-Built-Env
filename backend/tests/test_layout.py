from pathlib import Path

from app.agents.supervisor import run_tick
from app.scenarios import get_scenario
from app.spatial.graph import apply_patch, graph_from_config, load_yaml, snapshot

ZONES = load_yaml(Path(__file__).resolve().parents[2] / "configs" / "zones.yaml")


def test_l01_l02_gold_on_seed_graph():
    for sid, conflict, action in (
        ("L01_legal_corridor_to_lobby", None, "no_alert"),
        ("L02_authorized_lab_open_layout", None, "no_alert"),
    ):
        result = run_tick(get_scenario(sid), adjudicator="rules")
        assert result["decision"]["conflict_type"] == conflict, sid
        assert result["decision"]["action"] == action, sid
        ingest = next(t for t in result["traces"] if t["node"] == "spatial")
        assert ingest["output"].get("from_live_graph") is False, sid


def test_l01_closed_edge_without_announcement_is_c7():
    g = graph_from_config(ZONES)
    g, _ = apply_patch(g, {"close_edge": {"from": "CORRIDOR_1", "to": "LOBBY"}})
    result = run_tick(get_scenario("L01_legal_corridor_to_lobby"), adjudicator="rules", graph_snapshot=snapshot(g))
    assert result["decision"]["conflict_type"] == "C7_path_conflict"
    assert result["decision"]["action"] == "alert"
    spatial = next(t for t in result["traces"] if t["node"] == "spatial")
    assert spatial["output"]["from_live_graph"] is True
    assert result["layout_change"] is False


def test_s03_announced_close_is_still_c6():
    result = run_tick(get_scenario("S03_temporary_event_boundary"), adjudicator="rules")
    assert result["decision"]["conflict_type"] == "C6_dynamic_layout"
    assert result["layout_change"] is True


def test_l02_cleared_snapshot_is_c4():
    g = graph_from_config(ZONES)
    g, _ = apply_patch(g, {"clearance": {"LAB_A": "cleared"}})
    result = run_tick(get_scenario("L02_authorized_lab_open_layout"), adjudicator="rules", graph_snapshot=snapshot(g))
    assert result["clearance_active"] is True
    assert result["occupancy_supported"] is True
    assert result["decision"]["conflict_type"] == "C4_residual_presence"
    assert result["decision"]["action"] == "alert"
