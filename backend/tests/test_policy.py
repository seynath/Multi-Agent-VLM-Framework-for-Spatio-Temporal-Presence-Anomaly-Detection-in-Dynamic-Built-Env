from pathlib import Path

from app.policy.engine import after_hours, evaluate_policy, load_policies
from app.spatial.graph import graph_from_config, load_yaml, snapshot

ROOT = Path(__file__).resolve().parents[2]
POLICIES = load_policies(ROOT / "configs" / "policies.yaml")
ZONES = load_yaml(ROOT / "configs" / "zones.yaml")
NODES = snapshot(graph_from_config(ZONES))["nodes"]


def test_after_hours_computed_in_code():
    window = {"start": "08:00", "end": "18:00"}
    assert after_hours("21:20", window, "staff_lab", []) is True
    assert after_hours("10:15", window, "staff_lab", []) is False
    assert after_hours("21:05", window, "supervisor", ["supervisor"]) is False


def test_hard_hit_after_hours_lab():
    result = evaluate_policy(
        POLICIES,
        zone="LAB_A",
        role="staff_lab",
        clock="21:20",
        occupancy_supported=True,
        clearance_active=False,
        graph_nodes=NODES,
    )
    assert result["policy_result"] == "prohibited"
    assert result["conflict_type"] == "C2_schedule_presence"
    assert result["after_hours"] is True


def test_hard_hit_cleared_occupied():
    result = evaluate_policy(
        POLICIES,
        zone="LAB_A",
        role="unknown",
        clock="20:50",
        occupancy_supported=True,
        clearance_active=True,
        graph_nodes=NODES,
    )
    assert result["policy_result"] == "prohibited"
    assert result["conflict_type"] == "C4_residual_presence"


def test_hard_hit_contractor_server_room():
    result = evaluate_policy(
        POLICIES,
        zone="SERVER_ROOM",
        role="contractor",
        clock="11:30",
        occupancy_supported=True,
        clearance_active=False,
        graph_nodes=NODES,
    )
    assert result["policy_result"] == "prohibited"
    assert result["conflict_type"] == "C1_role_zone"


def test_hard_hit_visitor_lab():
    result = evaluate_policy(
        POLICIES,
        zone="LAB_A",
        role="visitor",
        clock="13:00",
        occupancy_supported=True,
        clearance_active=False,
        graph_nodes=NODES,
    )
    assert result["policy_result"] == "prohibited"
    assert result["conflict_type"] == "C3_access_policy"


def test_negative_authorized():
    result = evaluate_policy(
        POLICIES,
        zone="LAB_A",
        role="staff_lab",
        clock="10:15",
        occupancy_supported=True,
        clearance_active=False,
        graph_nodes=NODES,
    )
    assert result["policy_result"] == "permitted"
    assert result["conflict_type"] is None


def test_blocked_edge_is_c6():
    result = evaluate_policy(
        POLICIES,
        zone="LOBBY",
        role="visitor",
        clock="14:00",
        occupancy_supported=True,
        clearance_active=False,
        graph_nodes=NODES,
        from_zone="CORRIDOR_1",
        to_zone="LOBBY",
        blocked_transition=True,
        layout_change=True,
    )
    assert result["policy_result"] == "prohibited"
    assert result["conflict_type"] == "C6_dynamic_layout"


def test_missing_edge_is_c7():
    result = evaluate_policy(
        POLICIES,
        zone="LAB_B",
        role="staff_lab",
        clock="10:00",
        occupancy_supported=True,
        clearance_active=False,
        graph_nodes=NODES,
        from_zone="LAB_A",
        to_zone="LAB_B",
        blocked_transition=True,
        layout_change=False,
    )
    assert result["policy_result"] == "prohibited"
    assert result["conflict_type"] == "C7_path_conflict"
