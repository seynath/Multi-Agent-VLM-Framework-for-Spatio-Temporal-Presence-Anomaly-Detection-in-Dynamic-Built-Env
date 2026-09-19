from pathlib import Path

from app.spatial.graph import apply_patch, from_snapshot, graph_from_config, legal_transition, load_yaml, snapshot

ZONES = load_yaml(Path(__file__).resolve().parents[2] / "configs" / "zones.yaml")


def test_seed_has_eight_zones():
    g = graph_from_config(ZONES)
    assert len(g.nodes) == 8
    assert legal_transition(g, "CORRIDOR_1", "LOBBY") is True


def test_snapshot_roundtrip():
    g = graph_from_config(ZONES)
    restored = from_snapshot(snapshot(g))
    assert set(restored.nodes) == set(g.nodes)
    assert set(restored.edges) == set(g.edges)


def test_clearance_and_close_edge_versioning():
    g = graph_from_config(ZONES)
    g1, log1 = apply_patch(g, {"LAB_A.status": "cleared"})
    assert g1.nodes["LAB_A"]["status"] == "cleared"
    assert any(item["op"] == "clearance" for item in log1["applied"])
    assert g.nodes["LAB_A"]["status"] == "occupied"

    g2, log2 = apply_patch(g1, {"close_edge": {"from": "CORRIDOR_1", "to": "LOBBY"}})
    assert legal_transition(g2, "CORRIDOR_1", "LOBBY") is False
    assert legal_transition(g1, "CORRIDOR_1", "LOBBY") is True
    assert any(item["op"] == "close_edge" for item in log2["applied"])


def test_temporary_zone_patch():
    g = graph_from_config(ZONES)
    g2, log = apply_patch(
        g,
        {
            "add_zone": {
                "id": "EVENT_HOLD",
                "type": "temporary",
                "access_roles": ["supervisor"],
                "temporary": True,
            }
        },
    )
    assert "EVENT_HOLD" in g2.nodes
    assert g2.nodes["EVENT_HOLD"]["temporary"] is True
    assert any(item["op"] == "add_zone" for item in log["applied"])
