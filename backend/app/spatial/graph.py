from __future__ import annotations

from copy import deepcopy
from pathlib import Path
from typing import Any

import networkx as nx
import yaml


def load_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text()) or {}


def graph_from_config(zones_cfg: dict) -> nx.DiGraph:
    g = nx.DiGraph()
    for zone_id, attrs in zones_cfg["zones"].items():
        g.add_node(
            zone_id,
            type=attrs.get("type", "room"),
            access_roles=list(attrs.get("access_roles", [])),
            neighbors=list(attrs.get("neighbors", [])),
            cameras=list(attrs.get("cameras", [])),
            sensors=list(attrs.get("sensors", [])),
            status="occupied",
            temporary=False,
        )
    for edge in zones_cfg.get("edges", []):
        g.add_edge(
            edge["from"],
            edge["to"],
            blocked=False,
            requires_badge=bool(edge.get("requires_badge", False)),
            one_way=bool(edge.get("one_way", False)),
        )
        if not edge.get("one_way"):
            g.add_edge(
                edge["to"],
                edge["from"],
                blocked=False,
                requires_badge=bool(edge.get("requires_badge", False)),
                one_way=False,
            )
    return g


def snapshot(g: nx.DiGraph) -> dict[str, Any]:
    return {
        "nodes": {n: dict(g.nodes[n]) for n in g.nodes},
        "edges": [
            {"from": u, "to": v, **dict(data)} for u, v, data in g.edges(data=True)
        ],
    }


def from_snapshot(data: dict[str, Any]) -> nx.DiGraph:
    g = nx.DiGraph()
    for n, attrs in data.get("nodes", {}).items():
        g.add_node(n, **attrs)
    for e in data.get("edges", []):
        u, v = e["from"], e["to"]
        attrs = {k: val for k, val in e.items() if k not in ("from", "to")}
        g.add_edge(u, v, **attrs)
    return g


def apply_patch(g: nx.DiGraph, patch: dict[str, Any]) -> tuple[nx.DiGraph, dict]:
    g = deepcopy(g)
    log: dict[str, Any] = {"applied": []}
    if not patch:
        return g, log

    for key, value in list(patch.items()):
        if isinstance(key, str) and key.endswith(".status"):
            zone = key.split(".", 1)[0]
            if zone in g:
                g.nodes[zone]["status"] = value
                log["applied"].append({"op": "clearance", "zone": zone, "status": value})

    add_zone = patch.get("add_zone")
    if add_zone:
        zid = add_zone["id"]
        g.add_node(
            zid,
            type=add_zone.get("type", "temporary"),
            access_roles=list(add_zone.get("access_roles", [])),
            neighbors=[],
            cameras=[],
            sensors=[],
            status="occupied",
            temporary=bool(add_zone.get("temporary", True)),
        )
        log["applied"].append({"op": "add_zone", "zone": zid})

    close = patch.get("close_edge")
    if close:
        u, v = close["from"], close["to"]
        if g.has_edge(u, v):
            g.edges[u, v]["blocked"] = True
            log["applied"].append({"op": "close_edge", "from": u, "to": v})
        if g.has_edge(v, u):
            g.edges[v, u]["blocked"] = True
            log["applied"].append({"op": "close_edge", "from": v, "to": u})

    clearance = patch.get("clearance")
    if clearance:
        for zone, status in clearance.items():
            if zone in g:
                g.nodes[zone]["status"] = status
                log["applied"].append({"op": "clearance", "zone": zone, "status": status})

    open_edge = patch.get("open_edge")
    if open_edge:
        u, v = open_edge["from"], open_edge["to"]
        if g.has_edge(u, v):
            g.edges[u, v]["blocked"] = False
            log["applied"].append({"op": "open_edge", "from": u, "to": v})
        if g.has_edge(v, u):
            g.edges[v, u]["blocked"] = False
            log["applied"].append({"op": "open_edge", "from": v, "to": u})

    remove = patch.get("remove_zone")
    if remove:
        zid = remove["id"] if isinstance(remove, dict) else str(remove)
        if zid in g and g.nodes[zid].get("temporary"):
            g.remove_node(zid)
            log["applied"].append({"op": "remove_zone", "zone": zid})

    return g, log


def legal_transition(g: nx.DiGraph, src: str, dst: str) -> bool:
    if not g.has_edge(src, dst):
        return False
    return not g.edges[src, dst].get("blocked", False)
