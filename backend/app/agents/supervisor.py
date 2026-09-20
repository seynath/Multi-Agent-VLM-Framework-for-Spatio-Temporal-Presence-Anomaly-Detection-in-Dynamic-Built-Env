from __future__ import annotations

import re
import time
import uuid
from pathlib import Path
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents import explanation as explanation_agent
from app.agents import jev as jev_agent
from app.agents import perception as perception_agent
from app.agents import residual as residual_agent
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
    residual_events: list
    base_graph: dict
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


def _mock_perception(sc: dict) -> dict:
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
    return {
        "camera_id": sc.get("camera_id") or "cam_mock",
        "timestamp": sc.get("time", "12:00"),
        "people": people,
        "scene_summary": scene,
        "confidence": 1.0,
        "limitations": ["mocked_stage1"],
        "perception_mode": "mock",
        "box_count": len(people),
        "track_ids": [],
        "frame_count": None,
    }


def ingest(state: TickState) -> TickState:
    started = time.perf_counter()
    sc = state["scenario"]
    if sc.get("cameras") or sc.get("tracks_fixture") or sc.get("clip_dir") or sc.get("perception_fixture") or sc.get("image_path"):
        perception = perception_agent.perceive(sc)
        if sc.get("cameras"):
            source = "sequence"
        elif sc.get("tracks_fixture"):
            source = "tracks_fixture"
        elif sc.get("clip_dir"):
            source = "clip"
        elif sc.get("perception_fixture"):
            source = "fixture"
        else:
            source = perception.get("perception_mode") or "vlm"
    else:
        perception = _mock_perception(sc)
        source = "mock"
    traces = list(state.get("traces") or [])
    traces.append(
        _trace(
            "ingest",
            started,
            {
                "people": len(perception.get("people") or []),
                "source": source,
                "camera_id": perception.get("camera_id"),
                "perception_mode": perception.get("perception_mode"),
                "box_count": perception.get("box_count"),
                "track_ids": perception.get("track_ids") or [],
                "frame_count": perception.get("frame_count"),
                "camera_ids": perception.get("camera_ids") or [],
            },
        )
    )
    return {**state, "perception": perception, "traces": traces}


def spatial_node(state: TickState) -> TickState:
    started = time.perf_counter()
    base = state.get("base_graph")
    if base:
        g = from_snapshot(base)
    else:
        cfg = load_yaml(settings.config_dir / "zones.yaml")
        g = graph_from_config(cfg)
    patch = state["scenario"].get("graph_patch") or {}
    g, changelog = apply_patch(g, patch)
    snap = snapshot(g)
    traces = list(state.get("traces") or [])
    traces.append(
        _trace(
            "spatial",
            started,
            {
                "changelog": changelog,
                "nodes": list(g.nodes),
                "from_live_graph": bool(base),
            },
        )
    )
    return {**state, "graph_snapshot": snap, "spatial_changelog": changelog, "traces": traces}


def residual_node(state: TickState) -> TickState:
    started = time.perf_counter()
    sc = state["scenario"]
    events = residual_agent.normalize(sc.get("residual") or [])
    snap = state.get("graph_snapshot") or {"nodes": {}, "edges": []}
    changelog = dict(state.get("spatial_changelog") or {"applied": []})
    applied = list(changelog.get("applied") or [])
    clearance = residual_agent.apply_clearance(events)
    if clearance:
        g = from_snapshot(snap)
        g, extra = apply_patch(g, {"clearance": clearance})
        snap = snapshot(g)
        applied.extend(extra.get("applied") or [])
        changelog = {**changelog, "applied": applied}

    perception = dict(state.get("perception") or {})
    badge_hyp = residual_agent.badge_role_hypothesis(events)
    if badge_hyp:
        people = []
        for person in perception.get("people") or []:
            row = dict(person)
            attrs = dict(row.get("attributes") or {})
            attrs["role_hypothesis"] = badge_hyp
            row["attributes"] = attrs
            people.append(row)
        perception["people"] = people

    traces = list(state.get("traces") or [])
    traces.append(
        _trace(
            "residual",
            started,
            {
                "events": events,
                "clearance": clearance,
                "occupancy_like": [e["type"] for e in residual_agent.occupancy_events(events, None)],
            },
        )
    )
    return {
        **state,
        "residual_events": events,
        "graph_snapshot": snap,
        "spatial_changelog": changelog,
        "perception": perception,
        "traces": traces,
    }


def policy_node(state: TickState) -> TickState:
    started = time.perf_counter()
    sc = state["scenario"]
    perception = state["perception"]
    snap = state["graph_snapshot"]
    g = from_snapshot(snap)
    cam_zone = perception_agent.zone_for_camera(perception.get("camera_id"))
    zone = cam_zone or _guess_zone(sc, perception.get("scene_summary") or "")
    occupancy_supported = bool(perception.get("people"))
    clearance_active = bool(g.nodes.get(zone, {}).get("status") == "cleared")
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
    events = list(state.get("residual_events") or [])
    occupancy_supported = state["occupancy_supported"]
    policy = state["policy"]
    zone = state["zone"]
    occupancy_like = residual_agent.occupancy_signal(events, zone)
    evidence = [{"source": "scene", "id": f"mock:{sc['id']}"}]
    for event in residual_agent.occupancy_events(events, zone):
        evidence.append({"source": "residual", "id": f"{event['type']}:{event.get('zone') or zone}"})
    if sc.get("cameras"):
        evidence.append({"source": "vision", "id": f"sequence:{sc['id']}"})
        for cam in sc["cameras"]:
            evidence.append({"source": "vision", "id": f"camera:{cam.get('id')}"})
    elif sc.get("clip_dir") or sc.get("tracks_fixture"):
        clip_name = Path(sc.get("clip_dir") or sc["id"]).name
        evidence.append({"source": "vision", "id": f"clip:{clip_name}"})
    elif sc.get("image_path"):
        evidence.append({"source": "vision", "id": f"still:{Path(sc['image_path']).name}"})
    if state["clearance_active"]:
        evidence.append({"source": "policy", "id": f"clearance_{zone}"})

    conflict = policy.get("conflict_type")
    result = policy["policy_result"]
    action = "no_alert"
    if occupancy_like and not occupancy_supported:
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
        "hard_hit": result in ("prohibited", "permitted") and not (occupancy_like and not occupancy_supported),
    }
    traces = list(state.get("traces") or [])
    traces.append(_trace("anomaly_rules", started, decision))
    return {**state, "decision": decision, "traces": traces}


def _filtered_state(state: TickState) -> dict:
    sc = state["scenario"]
    events = list(state.get("residual_events") or [])
    primary = residual_agent.primary_event(events, state.get("zone"))
    residual_event = primary["type"] if primary else "none"
    decision = state["decision"]
    policy = state["policy"]
    occupancy_supported = state["occupancy_supported"]
    people = state["perception"].get("people") or []
    role_hypothesis = residual_agent.badge_role_hypothesis(events) or sc.get("role", "unknown")
    if people:
        role_hypothesis = (people[0].get("attributes") or {}).get("role_hypothesis") or role_hypothesis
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
        "visual_people_count": len(people),
        "residual_event": residual_event,
        "residual_sensor_healthy": bool(primary["healthy"]) if primary else True,
        "role_hypothesis": role_hypothesis,
        "track_count": len(state["perception"].get("track_ids") or []),
        "exception_notes": "; ".join(policy.get("exceptions") or []) or "none",
        "candidate_conflict": decision.get("conflict_type") or "none",
        "evidence_ids": [e["id"] for e in decision["evidence"]],
    }


def jev_node(state: TickState) -> TickState:
    started = time.perf_counter()
    events = list(state.get("residual_events") or [])
    occupancy_like = residual_agent.occupancy_events(events, state.get("zone"))
    decision = dict(state["decision"])
    policy = state["policy"]
    adjudicator = state.get("adjudicator", "jev")
    occupancy_supported = state["occupancy_supported"]

    call = jev_agent.should_call_jev(
        policy["policy_result"] if decision.get("conflict_type") != "C5_vision_residual_disagreement" else "unknown",
        policy.get("exceptions") or [],
        occupancy_like,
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
    g.add_node("ingest", ingest)
    g.add_node("spatial", spatial_node)
    g.add_node("policy", policy_node)
    g.add_node("anomaly_rules", anomaly_rules)
    g.add_node("jev", jev_node)
    g.add_node("explanation", explanation_node)
    g.add_node("residual", residual_node)
    g.add_edge(START, "ingest")
    g.add_edge("ingest", "spatial")
    g.add_edge("spatial", "residual")
    g.add_edge("residual", "policy")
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


def run_tick(scenario: dict, adjudicator: str = "jev", graph_snapshot: dict | None = None) -> TickState:
    log.info("tick_start", scenario=scenario.get("id"), adjudicator=adjudicator)
    payload: TickState = {
        "episode_id": str(uuid.uuid4()),
        "scenario": scenario,
        "adjudicator": adjudicator,
        "traces": [],
    }
    if graph_snapshot:
        payload["base_graph"] = graph_snapshot
    result = pipeline().invoke(payload)
    log.info(
        "tick_done",
        scenario=scenario.get("id"),
        action=result["decision"]["action"],
        jev_called=result.get("jev", {}).get("called"),
        conflict=result["decision"].get("conflict_type"),
    )
    return result
