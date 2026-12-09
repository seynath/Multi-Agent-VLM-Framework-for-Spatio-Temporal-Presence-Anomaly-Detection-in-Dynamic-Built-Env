"""Stage 5A multi-camera sequences. Same stack, injected presence labels. Not F1. Not public VAD."""
from __future__ import annotations

from pathlib import Path

from app.agents.supervisor import run_tick
from app.config import ROOT
from app.scenarios import get_scenario
from app.spatial.graph import apply_patch, graph_from_config, load_yaml, snapshot

OUT = ROOT / "docs" / "eval" / "stage5-sequences.md"
ZONES = ROOT / "configs" / "zones.yaml"


def _row(scenario_id: str, graph: str, result: dict) -> dict:
    decision = result["decision"]
    return {
        "id": scenario_id,
        "graph": graph,
        "conflict": decision.get("conflict_type") or "none",
        "action": decision.get("action"),
        "cameras": len(result["scenario"].get("cameras") or []),
        "source": next(t["output"]["source"] for t in result["traces"] if t["node"] == "ingest"),
    }


def build_rows() -> list[dict]:
    rows = []
    for sid in (
        "V01_sequence_after_hours_lab",
        "V02_sequence_empty_residual",
        "V03_sequence_corridor_to_lobby",
    ):
        result = run_tick(get_scenario(sid), adjudicator="jev")
        rows.append(_row(sid, "seed", result))
    g = graph_from_config(load_yaml(ZONES))
    g, _ = apply_patch(g, {"close_edge": {"from": "CORRIDOR_1", "to": "LOBBY"}})
    closed = run_tick(
        get_scenario("V03_sequence_corridor_to_lobby"),
        adjudicator="jev",
        graph_snapshot=snapshot(g),
    )
    rows.append(_row("V03_sequence_corridor_to_lobby", "close_edge CORRIDOR_1→LOBBY (not this tick)", closed))
    return rows


def render_markdown(rows: list[dict]) -> str:
    lines = [
        "# Stage 5A multi-camera sequences",
        "",
        "**Current simulation.** Known zone map, no Isaac/Omniverse. Same stack as [path.md](../path.md): YOLO/VLM JSON occupancy, then policy names C1–C7; Jev only on unknown/C5. Isaac is Stage 5B after Appendix B (ingest only).",
        "",
        "Same agent stack, last-frame occupancy per camera, zones from `cameras.yaml`. This table is **not** an F1 result. Public VAD datasets are not used as a metric source. C5 is verification, not a hidden person.",
        "",
        "Gold labels assume the **seed** graph. A live `close_edge` (pytest `apply_patch`, not an announced `graph_patch`) turns V03 into C7.",
        "",
        "| Scenario | Graph | Cameras | Ingest | Conflict | Action |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['id']} | {row['graph']} | {row['cameras']} | {row['source']} | {row['conflict']} | {row['action']} |"
        )
    lines += [
        "",
        "V01 is a hard policy hit (C2). V02 is Jev-eligible C5. V03 on seed is a legal hop; the same occupancy after a blocked edge is C7, not announced C6.",
        "",
    ]
    return "\n".join(lines)


def write_markdown(path: Path | None = None) -> Path:
    out = path or OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_markdown(build_rows()))
    return out


if __name__ == "__main__":
    dest = write_markdown()
    print(f"wrote {dest}")
