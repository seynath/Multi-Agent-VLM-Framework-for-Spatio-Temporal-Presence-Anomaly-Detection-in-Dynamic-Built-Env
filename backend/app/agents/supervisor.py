from __future__ import annotations

import re
import time
import uuid
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents import explanation as explanation_agent
from app.agents import jev as jev_agent
from app.config import settings
from app.logging import log
from app.policy.engine import evaluate_policy, load_policies
from app.spatial.graph import apply_patch, from_snapshot, graph_from_config, legal_transition, load_yaml, snapshot


class TickState(TypedDict, total=False):
    episode_id: str
    scenario: dict
    adjudicator: str
    graph_snapshot: dict
    perception: dict
    policy: dict
    occupancy_supported: bool
    clearance_active: bool
    zone: str
    layout_change: bool
    spatial_changelog: dict
    jev: dict
    decision: dict
    traces: list


ZONE_RE = re.compile(r"\b(LAB_A|LAB_B|SERVER_ROOM|CORRIDOR_1|LOBBY|OFFICE|STORAGE|STAIRWELL|EVENT_HOLD)\b")


def _trace(node: str, started: float, output: dict, jev_called: bool = False, inp: dict | None = None) -> dict:
    return {
        "node": node,
        "latency_ms": round((time.perf_counter() - started) * 1000, 2),
        "jev_called": jev_called,
        "input": inp or {},
        "output": output,
    }


def _guess_zone(scenario: dict, scene: str) -> str:
    if scenario.get("to_zone"):
        return scenario["to_zone"]
    m = ZONE_RE.findall(scene.upper().replace(" ", "_") if False else scene)
    # search original scene
    found = ZONE_RE.findall(scene)
    if found:
        return found[-1]
    return "LAB_A"


def ingest_mock(state: TickState) -> TickState:
    started = time.perf_counter()
    sc = state["scenario"]
    scene = sc.get("scene_text", "")
    people = []
    empty = "empty" in scene.lower() or "no people" in scene.lower()
    if not empty:
        people = [
            {
                "local_id": "p1",
                "attributes": {"clothing": "unspecified"},
                "activity": "present",
                "zone_guess": _guess_zone(sc, scene),
            }
        ]
    perception = {
        "camera_id": "cam_mock",
        "timestamp": sc.get("time", "12:00"),
        "people": people,
        "scene_summary": scene,
        "confidence": 1.0,
        "limitations": ["mocked_stage1"],
    }
    traces = list(state.get("traces") or [])
    traces.append(_trace("ingest_mock", started, {"people": len(people)}))
    return {**state, "perception": perception, "traces": traces}


def spatial_node(state: TickState) -> TickState:
    started = time.perf_counter()
    cfg = load_yaml(settings.config_dir / "zones.yaml")
    g = graph_from_config(cfg)
    patch = state["scenario"].get("graph_patch") or {}
    g, changelog = apply_patch(g, patch)
    snap = snapshot(g)
    traces = list(state.get("traces") or [])
    traces.append(_trace("spatial", started, {"changelog": changelog, "nodes": list(g.nodes)}))
    return {**state, "graph_snapshot": snap, "spatial_changelog": changelog, "traces": traces}


def policy_node(state: TickState) -> TickState:
    started = time.perf_counter()
    sc = state["scenario"]
    perception = state["perception"]
    snap = state["graph_snapshot"]
    g = from_snapshot(snap)
    zone = _guess_zone(sc, perception["scene_summary"])
    occupancy_supported = bool(perception.get("people"))
    clearance_active = bool(g.nodes.get(zone, {}).get("status") == "cleared")
    residual = sc.get("residual") or []
    from_zone = sc.get("from_zone")
    to_zone = sc.get("to_zone")
    blocked = False
    if from_zone and to_zone:
        blocked = not legal_transition(g, from_zone, to_zone)
        zone = to_zone
    applied = (state.get("spatial_changelog") or {}).get("applied") or []
    layout_change = any(item.get("op") == "close_edge" for item in applied)
    policies = load_policies(settings.config_dir / "policies.yaml")
    policy = evaluate_policy(
        policies,
        zone=zone,
        role=sc.get("role", "unknown"),
        clock=sc.get("time", "12:00"),
        occupancy_supported=occupancy_supported,
        clearance_active=clearance_active,
        graph_nodes=snap.get("nodes", {}),
        from_zone=from_zone,
        to_zone=to_zone,
        blocked_transition=blocked,
        layout_change=layout_change,
    )
    traces = list(state.get("traces") or [])
    traces.append(_trace("policy", started, policy, inp={"zone": zone, "role": sc.get("role")}))
    return {
        **state,
        "policy": policy,
        "zone": zone,
        "occupancy_supported": occupancy_supported,
        "clearance_active": clearance_active,
        "layout_change": layout_change,
        "traces": traces,
    }


def anomaly_rules(state: TickState) -> TickState:
    started = time.perf_counter()
    sc = state["scenario"]
    residual = sc.get("residual") or []
    occupancy_supported = state["occupancy_supported"]
    policy = state["policy"]
    zone = state["zone"]
    evidence = [{"source": "scene", "id": f"mock:{sc['id']}"}]
    if residual:
        evidence.append({"source": "residual", "id": f"{residual[0]['type']}:{zone}"})
    if state["clearance_active"]:
        evidence.append({"source": "policy", "id": f"clearance_{zone}"})

    conflict = policy.get("conflict_type")
    result = policy["policy_result"]
    action = "no_alert"
    if residual and not occupancy_supported:
        conflict = "C5_vision_residual_disagreement"
        result = "unknown"
        action = "needs_review"
    elif result == "prohibited":
        action = "alert"
    elif result == "permitted":
        action = "no_alert"
    else:
        action = "needs_review"

    decision = {
        "action": action,
        "conflict_type": conflict,
        "policy_result": result,
        "zone": zone,
        "evidence": evidence,
        "hard_hit": result in ("prohibited", "permitted") and not (residual and not occupancy_supported),
    }
    traces = list(state.get("traces") or [])
    traces.append(_trace("anomaly_rules", started, decision))
    return {**state, "decision": decision, "traces": traces}


def _filtered_state(state: TickState) -> dict:
    sc = state["scenario"]
    residual = sc.get("residual") or []
    residual_event = residual[0]["type"] if residual else "none"
    decision = state["decision"]
    policy = state["policy"]
    occupancy_supported = state["occupancy_supported"]
    return {
        "zone": state["zone"],
        "after_hours": policy.get("after_hours"),
        "clearance_active": state["clearance_active"],
        "policy_result": (
            "unknown"
            if decision.get("conflict_type") == "C5_vision_residual_disagreement"
            else policy["policy_result"]
        ),
        "occupancy_belief": "supported" if occupancy_supported else "unsupported",
        "visual_people_count": len(state["perception"].get("people") or []),
        "residual_event": residual_event,
        "residual_sensor_healthy": bool(residual[0]["healthy"]) if residual else True,
        "role_hypothesis": sc.get("role", "unknown"),
        "exception_notes": "; ".join(policy.get("exceptions") or []) or "none",
        "candidate_conflict": decision.get("conflict_type") or "none",
        "evidence_ids": [e["id"] for e in decision["evidence"]],
    }


def jev_node(state: TickState) -> TickState:
    started = time.perf_counter()
    sc = state["scenario"]
    residual = sc.get("residual") or []
    decision = dict(state["decision"])
    policy = state["policy"]
    adjudicator = state.get("adjudicator", "jev")
    occupancy_supported = state["occupancy_supported"]

    call = jev_agent.should_call_jev(
        policy["policy_result"] if decision.get("conflict_type") != "C5_vision_residual_disagreement" else "unknown",
        policy.get("exceptions") or [],
        residual,
        occupancy_supported,
    )
    if decision.get("conflict_type") == "C5_vision_residual_disagreement":
        call = True
    if decision.get("hard_hit") and decision.get("conflict_type") != "C5_vision_residual_disagreement":
        call = False

    if adjudicator == "rules":
        jev_out = {"called": False, "llm_called": False, "skipped_reason": "adjudicator_rules", "next_action": decision["action"]}
    elif adjudicator == "llm":
        if not call:
            jev_out = {
                "called": False,
                "llm_called": False,
                "skipped_reason": "hard_hit",
                "next_action": decision["action"],
            }
        else:
            llm_out = explanation_agent.adjudicate_llm(_filtered_state(state))
            jev_out = {
                "called": False,
                "llm_called": bool(llm_out.get("called")),
                "skipped_reason": "adjudicator_llm",
                "next_action": llm_out.get("next_action") or "needs_review",
                "llm": llm_out,
            }
            decision["action"] = jev_out["next_action"]
    elif not call:
        jev_out = {"called": False, "llm_called": False, "skipped_reason": "hard_hit", "next_action": decision["action"]}
    else:
        jev_out = jev_agent.adjudicate(_filtered_state(state))
        jev_out["llm_called"] = False
        decision["action"] = jev_out.get("next_action") or decision["action"]
        decision["jev_confidence"] = jev_out.get("confidence")

    traces = list(state.get("traces") or [])
    traces.append(_trace("jev", started, jev_out, jev_called=bool(jev_out.get("called"))))
    return {**state, "jev": jev_out, "decision": decision, "traces": traces}


def explanation_node(state: TickState) -> TickState:
    started = time.perf_counter()
    decision = dict(state["decision"])
    world = {
        "after_hours": state["policy"].get("after_hours"),
        "clearance_active": state["clearance_active"],
        "scene_summary": state["perception"]["scene_summary"],
    }
    text = explanation_agent.explain(decision, world)
    decision["explanation"] = text
    cite = jev_agent.citation_check(text, decision.get("evidence") or [], state["zone"])
    decision["citation"] = cite
    traces = list(state.get("traces") or [])
    traces.append(_trace("explanation", started, {"explanation": text, "citation": cite}))
    return {**state, "decision": decision, "traces": traces}


def build_graph():
    g = StateGraph(TickState)
    g.add_node("ingest_mock", ingest_mock)
    g.add_node("spatial", spatial_node)
    g.add_node("policy", policy_node)
    g.add_node("anomaly_rules", anomaly_rules)
    g.add_node("jev", jev_node)
    g.add_node("explanation", explanation_node)
    g.add_edge(START, "ingest_mock")
    g.add_edge("ingest_mock", "spatial")
    g.add_edge("spatial", "policy")
    g.add_edge("policy", "anomaly_rules")
    g.add_edge("anomaly_rules", "jev")
    g.add_edge("jev", "explanation")
    g.add_edge("explanation", END)
    return g.compile()


PIPELINE = None


def pipeline():
    global PIPELINE
    if PIPELINE is None:
        PIPELINE = build_graph()
    return PIPELINE


def run_tick(scenario: dict, adjudicator: str = "jev") -> TickState:
    log.info("tick_start", scenario=scenario.get("id"), adjudicator=adjudicator)
    result = pipeline().invoke(
        {
            "episode_id": str(uuid.uuid4()),
            "scenario": scenario,
            "adjudicator": adjudicator,
            "traces": [],
        }
    )
    log.info(
        "tick_done",
        scenario=scenario.get("id"),
        action=result["decision"]["action"],
        jev_called=result.get("jev", {}).get("called"),
        conflict=result["decision"].get("conflict_type"),
    )
    return result
